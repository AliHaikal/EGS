"""
Bracket generation, scheduling and result handling (SRS-74..SRS-86).
The pure bracket maths lives in bracketing.py; this module moves real
participants along those links inside database transactions.
"""
import logging
import random
from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.leaderboard import services as leaderboard
from apps.notifications.realtime import broadcast_tournament
from apps.notifications.services import notify_many
from apps.prizes import services as prizes
from apps.tournaments.models import Tournament, TournamentRegistration
from apps.tournaments.services import require_owner_or_admin

from . import bracketing
from .models import Match

logger = logging.getLogger("egs.matches")


# --------------------------------------------------------------- helpers
def registration_users(reg):
    """Users who must hear about a registration: the player, or every team member."""
    if reg is None:
        return []
    if reg.player_id:
        return [reg.player.user]
    return [m.player.user for m in reg.team.memberships.select_related("player__user")]


def _users_of(*regs):
    return [u for r in regs for u in registration_users(r)]


def _seed_key(reg):
    """Strength used for RANKED seeding: more global points first (team = sum of members)."""
    if reg.player_id:
        return reg.player.global_points
    return sum(m.player.global_points for m in reg.team.memberships.select_related("player"))


def order_registrations(tournament, rng=None):
    regs = list(tournament.registrations.select_related("team", "player__user").order_by("registered_at", "id"))
    if tournament.seeding_mode == Tournament.Seeding.RANKED:
        regs.sort(key=lambda r: (-_seed_key(r), r.registered_at, r.id))
    else:
        (rng or random.Random()).shuffle(regs)
    return regs


# ------------------------------------------------------------ generation
@transaction.atomic
def generate_bracket(tournament_id, user, force=False, rng=None):
    """UC-15: seed the entries and build every match of the chosen format."""
    tournament = get_object_or_404(Tournament.objects.select_for_update(), pk=tournament_id)
    require_owner_or_admin(tournament, user)
    if tournament.format == Tournament.Format.BATTLE_ROYALE:
        raise ValidationError({"detail": "Battle royale events have no bracket. Start the event and enter game results instead."})
    if tournament.status != Tournament.Status.UPCOMING or tournament.matches.exists():
        raise ValidationError({"detail": "A bracket has already been generated or the tournament is not upcoming."})
    if timezone.now() < tournament.registration_deadline and not force:
        raise ValidationError({
            "detail": "Registration is still open. Wait for the deadline or confirm closing registration now.",
            "code": "registration_open",
        })

    from apps.tournaments.services import require_checkin_done
    require_checkin_done(tournament)
    regs = order_registrations(tournament, rng)
    minimum = bracketing.MIN_PARTICIPANTS[tournament.format]
    if len(regs) < minimum:
        raise ValidationError({"detail": f"At least {minimum} registered entries are needed for this format."})

    for seed, reg in enumerate(regs, start=1):
        reg.seed_number = seed
        reg.save(update_fields=["seed_number"])
    by_seed = {r.seed_number: r for r in regs}

    specs = bracketing.build_bracket(tournament.format, len(regs))
    rows = {}
    for s in specs:
        bracket_type, rnd, num = s.key
        rows[s.key] = Match.objects.create(
            tournament=tournament, bracket_type=bracket_type, round_number=rnd, match_number=num,
            participant_a=by_seed.get(s.seed_a), participant_b=by_seed.get(s.seed_b),
            slot_a_dead=s.a_dead, slot_b_dead=s.b_dead,
        )
    for s in specs:  # second pass: links
        m = rows[s.key]
        if s.next_key:
            m.next_match, m.next_slot = rows[s.next_key], s.next_slot
        if s.loser_next_key:
            m.loser_next_match, m.loser_next_slot = rows[s.loser_next_key], s.loser_next_slot
        m.save(update_fields=["next_match", "next_slot", "loser_next_match", "loser_next_slot"])

    for s in specs:  # first-round byes move their lone participant on
        if s.is_bye:
            _settle(rows[s.key])

    tournament.status = Tournament.Status.ONGOING
    tournament.save(update_fields=["status"])
    leaderboard.recalculate_tournament(tournament)
    notify_many(_users_of(*regs), "MATCH", "Bracket ready", f"The bracket for {tournament.name} has been generated.",
                {"tournament_id": tournament.pk})
    broadcast_tournament(tournament.pk, ["tournament", "bracket", "standings", "prizes"])
    return tournament


# --------------------------------------------------- moving participants
def _place(match, slot, reg):
    field = "participant_a" if slot == "A" else "participant_b"
    setattr(match, field, reg)
    match.save(update_fields=[field])
    _settle(match)


def _settle(match):
    """A bye completes by itself as soon as its one live slot is filled."""
    match.refresh_from_db()
    if match.status != Match.Status.UPCOMING or match.slot_a_dead == match.slot_b_dead:
        return
    lone = match.participant_b if match.slot_a_dead else match.participant_a
    if lone is None:
        return
    match.winner, match.is_bye, match.status = lone, True, Match.Status.COMPLETED
    match.save(update_fields=["winner", "is_bye", "status"])
    _advance(match, lone, None)


def _advance(match, winner, loser):
    if match.next_match_id and winner:
        _place(match.next_match, match.next_slot, winner)
    if match.loser_next_match_id and loser:
        _place(match.loser_next_match, match.loser_next_slot, loser)


# ------------------------------------------------------------ scheduling
def _conflicts(match, start, minutes):
    """SRS-80: the same team/player may not be in two overlapping matches."""
    end = start + timedelta(minutes=minutes)
    regs = [r for r in (match.participant_a, match.participant_b) if r]
    if not regs:
        return None
    q = Q()
    for r in regs:
        look = _lookup(r)
        q |= Q(**{f"participant_a__{k}": v for k, v in look.items()})
        q |= Q(**{f"participant_b__{k}": v for k, v in look.items()})
    others = (
        Match.objects.filter(q, scheduled_at__isnull=False, status__in=[Match.Status.UPCOMING, Match.Status.LIVE])
        .exclude(pk=match.pk)
    )
    for o in others:
        o_end = o.scheduled_at + timedelta(minutes=o.duration_minutes)
        if o.scheduled_at < end and o_end > start:
            return o
    return None


def _lookup(reg):
    return {"team_id": reg.team_id} if reg.team_id else {"player_id": reg.player_id}


@transaction.atomic
def schedule_match(match, user, scheduled_at, duration_minutes=None):
    """SRS-78..SRS-80: set date/time, reject overlaps, notify participants."""
    require_owner_or_admin(match.tournament, user)
    live_status = Tournament.objects.values_list("status", flat=True).get(pk=match.tournament_id)
    if live_status != Tournament.Status.ONGOING:  # read fresh: the cached tournament may be stale
        raise ValidationError({"detail": "Matches can only be scheduled while the tournament is ongoing."})
    if match.status != Match.Status.UPCOMING:
        raise ValidationError({"detail": "Only upcoming matches can be scheduled."})
    if scheduled_at is None:
        raise ValidationError({"scheduled_at": ["Choose a date and time."]})
    minutes = duration_minutes or match.duration_minutes
    clash = _conflicts(match, scheduled_at, minutes)
    if clash:
        raise ValidationError({
            "scheduled_at": [f"A participant already plays another match at this time ({clash.tournament.name}, round {clash.round_number})."]
        })
    match.scheduled_at, match.duration_minutes = scheduled_at, minutes
    match.save(update_fields=["scheduled_at", "duration_minutes"])
    notify_many(_users_of(match.participant_a, match.participant_b), "MATCH", "Match scheduled",
                f"Your {match.tournament.name} match is scheduled for {scheduled_at:%d %b %Y %H:%M}.",
                {"tournament_id": match.tournament_id, "match_id": match.pk})
    broadcast_tournament(match.tournament_id, ["bracket"])
    return match


def start_match(match, user):
    require_owner_or_admin(match.tournament, user)
    if match.status != Match.Status.UPCOMING or not (match.participant_a_id and match.participant_b_id):
        raise ValidationError({"detail": "Only an upcoming match with both participants can go live."})
    match.status = Match.Status.LIVE
    match.save(update_fields=["status"])
    broadcast_tournament(match.tournament_id, ["bracket"])
    return match


# --------------------------------------------------------------- results
@transaction.atomic
def submit_result(match_id, user, winner_id, score_a=None, score_b=None):
    """UC-16: record the winner, advance the bracket, refresh standings (SRS-81..SRS-84)."""
    match = get_object_or_404(Match.objects.select_for_update().select_related("tournament"), pk=match_id)
    tournament = match.tournament
    require_owner_or_admin(tournament, user)
    if tournament.status != Tournament.Status.ONGOING:
        raise ValidationError({"detail": "Results can only be submitted while the tournament is ongoing."})
    if match.status == Match.Status.COMPLETED:
        raise ValidationError({"detail": "A result has already been submitted for this match."})
    if match.status == Match.Status.CANCELLED:
        raise ValidationError({"detail": "This match was cancelled."})
    if not (match.participant_a_id and match.participant_b_id):
        raise ValidationError({"detail": "This match is still waiting for its participants."})
    if winner_id not in (match.participant_a_id, match.participant_b_id):
        raise ValidationError({"winner": ["Select the winning team or player."]})  # UC-16 extension
    for name, val in (("score_a", score_a), ("score_b", score_b)):
        if val is not None and (not isinstance(val, int) or isinstance(val, bool) or val < 0 or val > 999):
            raise ValidationError({name: ["Scores must be whole numbers from 0 to 999."]})
    if (score_a is None) != (score_b is None):
        raise ValidationError({"score_a": ["Enter both scores or leave both empty."]})
    if score_a is not None:
        if score_a == score_b:
            raise ValidationError({"score_a": ["A match cannot end in a draw."]})
        if (winner_id == match.participant_a_id) != (score_a > score_b):
            raise ValidationError({"winner": ["The selected winner does not match the scores."]})

    winner = match.participant_a if winner_id == match.participant_a_id else match.participant_b
    loser = match.participant_b if winner_id == match.participant_a_id else match.participant_a

    match.winner, match.score_a, match.score_b = winner, score_a, score_b
    match.status = Match.Status.COMPLETED
    match.submitted_by, match.result_submitted_at = user, timezone.now()
    match.save(update_fields=["winner", "score_a", "score_b", "status", "submitted_by", "result_submitted_at"])

    _advance(match, winner, loser)
    leaderboard.recalculate_tournament(tournament)
    notify_many(_users_of(winner, loser), "MATCH", "Result submitted",
                f"A result was recorded in {tournament.name}.",
                {"tournament_id": tournament.pk, "match_id": match.pk})

    if not tournament.matches.filter(status__in=[Match.Status.UPCOMING, Match.Status.LIVE]).exists():
        _complete_tournament(tournament)
    broadcast_tournament(tournament.pk, ["tournament", "bracket", "standings", "prizes"])
    return match


# ------------------------------------------------------------ completion
def final_placements(tournament):
    """Registrations ordered from 1st place down (used for prizes and global ranking)."""
    if tournament.format == Tournament.Format.ROUND_ROBIN:
        entries = tournament.leaderboard_entries.select_related("registration").order_by("rank")
        return [e.registration for e in entries]

    matches = list(tournament.matches.select_related("winner").filter(status=Match.Status.COMPLETED, is_bye=False))
    # The final is the only played match that sends neither winner nor loser anywhere.
    final = next(m for m in matches if m.next_match_id is None and m.loser_next_match_id is None)
    stage = {Match.BracketType.WINNERS: 0, Match.BracketType.LOSERS: 1000, Match.BracketType.GRAND_FINAL: 10000}
    out = []  # (stage, seed, registration): a player is out when they lose a match with no loser link
    for m in matches:
        if m.loser_next_match_id is None:
            loser_id = m.participant_b_id if m.winner_id == m.participant_a_id else m.participant_a_id
            reg = TournamentRegistration.objects.get(pk=loser_id)
            out.append((stage[m.bracket_type] + m.round_number, reg.seed_number or 10**6, reg))
    out.sort(key=lambda t: (-t[0], t[1]))
    return [final.winner] + [reg for _, _, reg in out]


def _complete_tournament(tournament):
    placements = final_placements(tournament)
    tournament.status = Tournament.Status.COMPLETED
    if tournament.end_date is None:
        tournament.end_date = timezone.now()
    tournament.save(update_fields=["status", "end_date"])
    leaderboard.finalize_tournament(tournament, placements)
    prizes.award_prizes(tournament, placements)
    notify_many(_users_of(*placements), "TOURNAMENT", "Tournament completed",
                f"{tournament.name} has finished. Check the final standings.")


# ---------------------------------------------------------- match history
def player_match_history(profile, limit=20):
    """Completed matches a player took part in, newest first (SRS-56, SRS-83)."""
    team_ids = list(profile.team_memberships.values_list("team_id", flat=True))
    mine = Q(player_id=profile.pk) | Q(team_id__in=team_ids)
    reg_ids = list(TournamentRegistration.objects.filter(mine).values_list("pk", flat=True))
    qs = (
        Match.objects.filter(status=Match.Status.COMPLETED, is_bye=False)
        .filter(Q(participant_a_id__in=reg_ids) | Q(participant_b_id__in=reg_ids))
        .select_related("tournament", "participant_a__team", "participant_a__player__user",
                        "participant_b__team", "participant_b__player__user")
        .order_by("-result_submitted_at")[:limit]
    )
    history = []
    for m in qs:
        mine_is_a = m.participant_a_id in reg_ids
        me, opp = (m.participant_a, m.participant_b) if mine_is_a else (m.participant_b, m.participant_a)
        sa, sb = (m.score_a, m.score_b) if mine_is_a else (m.score_b, m.score_a)
        history.append({
            "match_id": m.pk, "tournament_id": m.tournament_id, "tournament": m.tournament.name,
            "opponent": display_name(opp), "result": "W" if m.winner_id == me.pk else "L",
            "score": f"{sa}-{sb}" if sa is not None else None, "date": m.result_submitted_at,
        })
    return history


def display_name(reg):
    if reg is None:
        return None
    return reg.team.name if reg.team_id else reg.player.user.username
