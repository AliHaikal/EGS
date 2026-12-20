"""Tournament business rules (SRS-36..SRS-51)."""
from django.shortcuts import get_object_or_404
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.notifications.realtime import broadcast_tournament
from apps.notifications.services import notify, notify_many
from apps.players.models import PlayerProfile
from apps.teams.models import Team

from .models import Tournament, TournamentRegistration, WaitlistEntry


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


# ------------------------------------------------------------------ waitlist, withdraw, check-in, duplicate
def _entry_for(tournament, user, team_id, model):
    """The registration / waitlist row that belongs to this user (captain for a team, the player when solo)."""
    profile = getattr(user, "player_profile", None)
    if profile is None:
        raise PermissionDenied("Only players can do this.")
    if tournament.participant_type == Tournament.ParticipantType.SOLO:
        return model.objects.filter(tournament=tournament, player=profile).first(), profile, None
    team = Team.objects.filter(pk=team_id).first() if team_id else None
    if team is None:
        raise ValidationError({"team_id": ["Choose the team."]})
    if team.captain_id != profile.pk:
        raise PermissionDenied("Only the team captain can do this for the team.")
    return model.objects.filter(tournament=tournament, team=team).first(), profile, team


def _validate_team(tournament, team):
    if team.status != Team.Status.ACTIVE:
        raise ValidationError({"team_id": ["This team does not exist or was disbanded."]})
    if team.game.lower() != tournament.game.lower():
        raise ValidationError({"team_id": [f"This tournament is for {tournament.game}."]})
    if team.memberships.count() > tournament.max_team_size:
        raise ValidationError({"team_id": [f"This tournament allows at most {tournament.max_team_size} players per team."]})


@transaction.atomic
def join_waitlist(tournament_id, user, team_id=None):
    t = get_object_or_404(Tournament.objects.select_for_update(), pk=tournament_id)
    if t.status != Tournament.Status.UPCOMING:
        raise ValidationError({"detail": "The waitlist is only open for upcoming tournaments."})
    if timezone.now() > t.registration_deadline:
        raise ValidationError({"detail": "The registration deadline has passed."})
    if t.registrations.count() < t.max_participants:
        raise ValidationError({"detail": "There are free slots. Register directly."})
    reg, profile, team = _entry_for(t, user, team_id, TournamentRegistration)
    if reg is not None:
        raise ValidationError({"detail": "You are already registered for this tournament."})
    if team is not None:
        _validate_team(t, team)
    try:
        entry = WaitlistEntry.objects.create(tournament=t, team=team, player=None if team else profile)
    except IntegrityError:
        raise ValidationError({"detail": "You are already on the waitlist."})
    position = t.waitlist.filter(created_at__lt=entry.created_at).count() + 1
    notify(user, "REGISTRATION", "On the waitlist", f"You are number {position} on the waitlist for {t.name}.")
    return entry


@transaction.atomic
def leave_waitlist(tournament_id, user, team_id=None):
    t = get_object_or_404(Tournament, pk=tournament_id)
    entry, _, _ = _entry_for(t, user, team_id, WaitlistEntry)
    if entry is None:
        raise ValidationError({"detail": "You are not on the waitlist."})
    entry.delete()


def _promote(tournament):
    """Fill free slots from the waitlist, first come first served. Skips entries that are no longer valid."""
    promoted = []
    while tournament.registrations.count() < tournament.max_participants:
        entry = tournament.waitlist.select_related("team", "player__user", "team__captain__user").first()
        if entry is None:
            break
        team = entry.team
        entry.delete()
        if team is not None:
            try:
                _validate_team(tournament, team)
            except ValidationError:
                continue
            reg = TournamentRegistration.objects.create(tournament=tournament, team=team)
            user = team.captain.user
        else:
            reg = TournamentRegistration.objects.create(tournament=tournament, player=entry.player)
            user = entry.player.user
        if tournament.checkin_required:
            reg.checked_in_at = timezone.now()  # accepting the slot counts as confirming
            reg.save(update_fields=["checked_in_at"])
        notify(user, "REGISTRATION", "You got a slot", f"A slot opened in {tournament.name}. You are now registered.")
        promoted.append(reg)
    return promoted


@transaction.atomic
def withdraw(tournament_id, user, team_id=None):
    """A team captain (or solo player) leaves before the event starts. The next waitlisted entry takes the slot."""
    t = get_object_or_404(Tournament.objects.select_for_update(), pk=tournament_id)
    if t.status != Tournament.Status.UPCOMING:
        raise ValidationError({"detail": "You can only withdraw before the tournament starts."})
    reg, _, _ = _entry_for(t, user, team_id, TournamentRegistration)
    if reg is None:
        raise ValidationError({"detail": "You are not registered for this tournament."})
    reg.delete()
    notify(t.organizer, "REGISTRATION", "Entry withdrawn", f"An entry withdrew from {t.name}.")
    _promote(t)
    broadcast_tournament(t.pk, ["tournament"])


@transaction.atomic
def check_in(tournament_id, user, team_id=None):
    t = get_object_or_404(Tournament.objects.select_for_update(), pk=tournament_id)
    if not t.checkin_required:
        raise ValidationError({"detail": "This tournament does not use check-in."})
    if t.status != Tournament.Status.UPCOMING:
        raise ValidationError({"detail": "Check-in is only open before the tournament starts."})
    reg, _, _ = _entry_for(t, user, team_id, TournamentRegistration)
    if reg is None:
        raise ValidationError({"detail": "You are not registered for this tournament."})
    if reg.checked_in_at is None:
        reg.checked_in_at = timezone.now()
        reg.save(update_fields=["checked_in_at"])
    return reg


@transaction.atomic
def close_checkin(tournament_id, user):
    """Organizer: remove everyone who did not check in and give their slots to the waitlist."""
    t = get_object_or_404(Tournament.objects.select_for_update(), pk=tournament_id)
    require_owner_or_admin(t, user)
    if not t.checkin_required:
        raise ValidationError({"detail": "This tournament does not use check-in."})
    if t.status != Tournament.Status.UPCOMING:
        raise ValidationError({"detail": "Check-in can only be closed before the tournament starts."})
    no_shows = list(t.registrations.filter(checked_in_at__isnull=True).select_related("team__captain__user", "player__user"))
    for reg in no_shows:
        who = reg.team.captain.user if reg.team_id else reg.player.user
        notify(who, "REGISTRATION", "Slot released", f"You did not check in for {t.name}, so your slot was given to the waitlist.")
        reg.delete()
    promoted = _promote(t)
    broadcast_tournament(t.pk, ["tournament"])
    return len(no_shows), len(promoted)


def require_checkin_done(tournament):
    """Starting is blocked while someone has not checked in (the organizer closes check-in first)."""
    if tournament.checkin_required and tournament.registrations.filter(checked_in_at__isnull=True).exists():
        raise ValidationError({"detail": "Some entries have not checked in. Close check-in first: it removes them and fills their slots from the waitlist."})


@transaction.atomic
def duplicate_tournament(tournament, user):
    """A fresh copy (new name, dates one week later, nobody registered) so a second event takes seconds to set up."""
    require_owner_or_admin(tournament, user)
    from datetime import timedelta
    base, n = tournament.name, 2
    while Tournament.objects.filter(name=f"{base} ({n})").exists():
        n += 1
    shift = timedelta(days=7)
    copy = Tournament.objects.create(
        name=f"{base} ({n})"[:120], game=tournament.game, format=tournament.format, event_type=tournament.event_type,
        placement_points=tournament.placement_points, kill_points=tournament.kill_points,
        participant_type=tournament.participant_type, seeding_mode=tournament.seeding_mode,
        max_participants=tournament.max_participants, max_team_size=tournament.max_team_size, prize_pool=tournament.prize_pool,
        start_date=tournament.start_date + shift, end_date=(tournament.end_date + shift) if tournament.end_date else None,
        registration_deadline=tournament.registration_deadline + shift, description=tournament.description,
        checkin_required=tournament.checkin_required, organizer=tournament.organizer if user.role == "ADMIN" else user,
    )
    return copy
