"""Team business rules (SRS-62..SRS-73). Views stay thin; rules live here."""
from django.conf import settings
from django.db import IntegrityError, transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.notifications.services import notify, notify_many
from apps.players.models import PlayerProfile

from .models import Team, TeamInvitation, TeamMembership

# SRS-69: the real limit for a competition is Tournament.max_team_size, checked at
# tournament registration. At invitation time no tournament is known, so we cap
# rosters at the largest size any tournament may use.
MAX_ROSTER_SIZE = getattr(settings, "MAX_ROSTER_SIZE", 10)


def _active_size(team: Team) -> int:
    return team.memberships.count()


@transaction.atomic
def create_team(player: PlayerProfile, name: str, game: str, logo=None) -> Team:
    """Create a team; the creator becomes captain (SRS-62..SRS-64)."""
    try:
        team = Team.objects.create(name=name.strip(), game=game.strip(), logo=logo, captain=player)
    except IntegrityError:
        raise ValidationError({"name": ["A team with this name already exists for this game."]})
    TeamMembership.objects.create(team=team, player=player, member_role=TeamMembership.Role.CAPTAIN)
    return team


def _require_captain(team: Team, user):
    if team.status != Team.Status.ACTIVE:
        raise ValidationError({"detail": "This team has been disbanded."})
    if user.role == "ADMIN":
        return
    profile = getattr(user, "player_profile", None)
    if profile is None or team.captain_id != profile.pk:
        raise PermissionDenied("Only the team captain can do this.")


@transaction.atomic
def invite_player(team: Team, user, username: str) -> TeamInvitation:
    """Captain invites a player by username (SRS-66, SRS-69)."""
    _require_captain(team, user)
    target = (
        PlayerProfile.objects.select_related("user")
        .filter(user__username__iexact=username.strip())
        .first()
    )
    if target is None:
        raise ValidationError({"username": ["No player with this username exists."]})
    if team.memberships.filter(player=target).exists():
        raise ValidationError({"username": ["This player is already on the team."]})
    if team.invitations.filter(invited_player=target, status=TeamInvitation.Status.PENDING).exists():
        raise ValidationError({"username": ["This player already has a pending invitation."]})
    if _active_size(team) >= MAX_ROSTER_SIZE:
        raise ValidationError({"detail": f"A team cannot have more than {MAX_ROSTER_SIZE} members."})

    inviter = getattr(user, "player_profile", None) or team.captain
    invite = TeamInvitation.objects.create(team=team, invited_player=target, invited_by=inviter)
    notify(target.user, "TEAM", "Team invitation", f"You were invited to join {team.name}.",
           {"invitation_id": invite.pk})
    return invite


@transaction.atomic
def respond_to_invitation(invitation: TeamInvitation, user, accept: bool) -> TeamInvitation:
    """Invited player accepts or declines (SRS-67)."""
    if invitation.invited_player.user_id != user.pk:
        raise PermissionDenied("This invitation is not addressed to you.")
    if invitation.status != TeamInvitation.Status.PENDING:
        raise ValidationError({"detail": "This invitation has already been answered."})
    team = invitation.team
    if team.status != Team.Status.ACTIVE:
        raise ValidationError({"detail": "This team has been disbanded."})

    if accept:
        if _active_size(team) >= MAX_ROSTER_SIZE:
            raise ValidationError({"detail": "This team is already full."})
        TeamMembership.objects.get_or_create(team=team, player=invitation.invited_player)
        invitation.status = TeamInvitation.Status.ACCEPTED
    else:
        invitation.status = TeamInvitation.Status.DECLINED
    invitation.save(update_fields=["status"])
    notify(team.captain.user, "TEAM", "Invitation answered",
           f"{user.username} {'accepted' if accept else 'declined'} your invitation to {team.name}.")
    return invitation


@transaction.atomic
def remove_member(team: Team, user, player_id: int) -> None:
    """Captain removes a member, or a member leaves on their own (SRS-68)."""
    membership = team.memberships.select_related("player__user").filter(player_id=player_id).first()
    if membership is None:
        raise ValidationError({"detail": "This player is not on the team."})
    own = getattr(user, "player_profile", None)
    leaving_self = own is not None and own.pk == membership.player_id
    if not leaving_self:
        _require_captain(team, user)
    if membership.member_role == TeamMembership.Role.CAPTAIN:
        raise ValidationError({"detail": "The captain cannot be removed. Disband the team instead."})
    target_user = membership.player.user
    membership.delete()
    notify(target_user, "TEAM", "Removed from team", f"You are no longer a member of {team.name}.")


@transaction.atomic
def disband_team(team: Team, user) -> Team:
    """Captain or Admin disbands the team and members are notified (SRS-72, SRS-73)."""
    _require_captain(team, user)
    members = [m.player.user for m in team.memberships.select_related("player__user")]
    team.status = Team.Status.DISBANDED
    team.save(update_fields=["status"])
    team.invitations.filter(status=TeamInvitation.Status.PENDING).update(
        status=TeamInvitation.Status.DECLINED
    )
    notify_many(members, "TEAM", "Team disbanded", f"{team.name} has been disbanded.")
    return team
