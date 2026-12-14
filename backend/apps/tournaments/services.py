"""Tournament business rules (SRS-36..SRS-51)."""
from django.shortcuts import get_object_or_404
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.notifications.realtime import broadcast_tournament
from apps.notifications.services import notify, notify_many
from apps.players.models import PlayerProfile
from apps.teams.models import Team

from .models import Tournament, TournamentRegistration


def require_owner_or_admin(tournament: Tournament, user) -> None:
    if user.role == "ADMIN" or tournament.organizer_id == user.pk:
        return
    raise PermissionDenied("Only the organizer of this tournament or an Admin can do this.")


def participant_users(tournament: Tournament):
    """Every user who must hear about changes to this tournament (SRS-48)."""
    users = []
    for reg in tournament.registrations.select_related("team", "player__user"):
        if reg.player_id:
            users.append(reg.player.user)
        elif reg.team_id:
            users.extend(m.player.user for m in reg.team.memberships.select_related("player__user"))
    return users


@transaction.atomic
def cancel_tournament(tournament: Tournament, user, confirmed: bool) -> Tournament:
    """Cancel with explicit confirmation and notify participants (SRS-46..SRS-48)."""
    require_owner_or_admin(tournament, user)
    if not confirmed:
        raise ValidationError({"confirm": ["Please confirm that you want to cancel this tournament."]})
    if tournament.status in (Tournament.Status.CANCELLED, Tournament.Status.COMPLETED):
        raise ValidationError({"detail": f"A {tournament.status.lower()} tournament cannot be cancelled."})
    tournament.status = Tournament.Status.CANCELLED
    tournament.save(update_fields=["status"])
    # Matches that were not played are cancelled too (SRS-86).
    tournament.matches.exclude(status="COMPLETED").update(status="CANCELLED")
    notify_many(
        participant_users(tournament), "TOURNAMENT", "Tournament cancelled",
        f"{tournament.name} has been cancelled by the organizer.",
        {"tournament_id": tournament.pk},
    )
    broadcast_tournament(tournament.pk, ["tournament", "bracket", "standings"])
    return tournament


def notify_rescheduled(tournament: Tournament, old_start, old_deadline) -> None:
    """Tell participants when the dates change (SRS-117)."""
    if tournament.start_date == old_start and tournament.registration_deadline == old_deadline:
        return
    notify_many(
        participant_users(tournament), "TOURNAMENT", "Tournament rescheduled",
        f"{tournament.name} now starts {tournament.start_date:%d %b %Y %H:%M}.",
        {"tournament_id": tournament.pk},
    )
    broadcast_tournament(tournament.pk, ["tournament"])


def _check_open(tournament: Tournament) -> None:
    if tournament.status != Tournament.Status.UPCOMING:
        raise ValidationError({"detail": "Registration is only open for upcoming tournaments."})
    if timezone.now() > tournament.registration_deadline:
        raise ValidationError({"detail": "The registration deadline has passed."})
    if tournament.registrations.count() >= tournament.max_participants:
        raise ValidationError({"detail": "This tournament is full."})


@transaction.atomic
def register_participant(tournament_id: int, user, team_id=None) -> TournamentRegistration:
    """
    Enter a team (captain only) or a solo player, enforcing max participants
    and Tournament.max_team_size (SRS-69).
    """
    # Lock the row so two people cannot take the last slot at the same time.
    tournament = get_object_or_404(Tournament.objects.select_for_update(), pk=tournament_id)
    _check_open(tournament)
    profile = getattr(user, "player_profile", None)
    if profile is None:
        raise PermissionDenied("Only players can register for tournaments.")

    try:
        if tournament.participant_type == Tournament.ParticipantType.SOLO:
            reg = TournamentRegistration.objects.create(tournament=tournament, player=profile)
        else:
            if not team_id:
                raise ValidationError({"team_id": ["Choose the team you want to register."]})
            team = Team.objects.filter(pk=team_id).first()
            if team is None or team.status != Team.Status.ACTIVE:
                raise ValidationError({"team_id": ["This team does not exist or was disbanded."]})
            if team.captain_id != profile.pk:
                raise PermissionDenied("Only the team captain can register the team.")
            if team.game.lower() != tournament.game.lower():
                raise ValidationError({"team_id": [f"This tournament is for {tournament.game}."]})
            if team.memberships.count() > tournament.max_team_size:
                raise ValidationError(
                    {"team_id": [f"This tournament allows at most {tournament.max_team_size} players per team."]}
                )
            reg = TournamentRegistration.objects.create(tournament=tournament, team=team)
    except IntegrityError:
        raise ValidationError({"detail": "You are already registered for this tournament."})

    notify(tournament.organizer, "REGISTRATION", "New registration",
           f"A new entry joined {tournament.name}.")
    notify(user, "REGISTRATION", "Registration confirmed", f"You are registered for {tournament.name}.")
    return reg
