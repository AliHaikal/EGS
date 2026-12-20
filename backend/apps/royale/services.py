"""Battle royale tournaments and scrims: start, post game results, standings, finish."""
from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.leaderboard import services as leaderboard
from apps.matches.services import display_name, order_registrations, registration_users
from apps.notifications.realtime import broadcast_tournament
from apps.notifications.services import notify_many
from apps.prizes import services as prizes
from apps.tournaments.models import Tournament, TournamentRegistration
from apps.tournaments.rules import MAX_DAYS
from apps.tournaments.services import require_owner_or_admin

from . import scoring
from .models import RoyaleGame, RoyaleResult

SCOPE = ["tournament", "standings", "royale", "prizes"]


def _lock(tournament_id):
    t = get_object_or_404(Tournament.objects.select_for_update(), pk=tournament_id)
    if t.format != Tournament.Format.BATTLE_ROYALE:
        raise ValidationError({"detail": "This tournament uses a bracket, not a points table."})
    return t


def _users(regs):
    return [u for r in regs for u in registration_users(r)]


# ------------------------------------------------------------------ start
@transaction.atomic
def start(tournament_id, user, force=False, rng=None):
    """Close registration, seed the teams and open the event for results."""
    t = _lock(tournament_id)
    require_owner_or_admin(t, user)
    if t.status != Tournament.Status.UPCOMING:
        raise ValidationError({"detail": "This event has already started or is not upcoming."})
    if timezone.now() < t.registration_deadline and not force:
        raise ValidationError({"detail": "Registration is still open. Wait for the deadline or confirm closing registration now.",
                               "code": "registration_open"})
    from apps.tournaments.services import require_checkin_done
    require_checkin_done(t)
    regs = order_registrations(t, rng)
    if len(regs) < 2:
        raise ValidationError({"detail": "At least 2 registered entries are needed."})
    for seed, reg in enumerate(regs, start=1):
        reg.seed_number = seed
        reg.save(update_fields=["seed_number"])
    t.status = Tournament.Status.ONGOING
    t.save(update_fields=["status"])
    leaderboard.recalculate_royale(t)
    notify_many(_users(regs), "TOURNAMENT", "Event started", f"{t.name} has started. Results appear after every game.",
                {"tournament_id": t.pk})
    broadcast_tournament(t.pk, SCOPE)
    return t


# ---------------------------------------------------------- game results
def _validate_rows(tournament, rows):
    """Every registered team exactly once, places 1..N each used once, kills 0..99."""
    ids = list(tournament.registrations.values_list("pk", flat=True))
    n = len(ids)
    seen, places, clean = set(), set(), []
    for i, row in enumerate(rows or [], start=1):
        rid, place, kills = row.get("registration"), row.get("placement"), row.get("kills", 0)
        if rid not in ids:
            raise ValidationError({"results": [f"Row {i}: this team is not registered in the event."]})
        if rid in seen:
            raise ValidationError({"results": [f"Row {i}: this team appears twice."]})
        if not isinstance(place, int) or isinstance(place, bool) or not 1 <= place <= n:
            raise ValidationError({"results": [f"Row {i}: placement must be a whole number from 1 to {n}."]})
        if place in places:
            raise ValidationError({"results": [f"Place {place} is given to two teams."]})
        if not isinstance(kills, int) or isinstance(kills, bool) or not 0 <= kills <= 99:
            raise ValidationError({"results": [f"Row {i}: kills must be a whole number from 0 to 99."]})
        seen.add(rid)
        places.add(place)
        clean.append({"registration": rid, "placement": place, "kills": kills})
    if len(seen) != n:
        raise ValidationError({"results": [f"Enter all {n} teams. {n - len(seen)} missing."]})
    return clean


def _write_results(t, game, rows):
    game.results.all().delete()
    RoyaleResult.objects.bulk_create([
        RoyaleResult(game=game, registration_id=r["registration"], placement=r["placement"], kills=r["kills"],
                     **scoring.game_points(t.placement_points, t.kill_points, r["placement"], r["kills"]))
        for r in rows
    ])


@transaction.atomic
def submit_game(tournament_id, user, rows, day=1, map_name="", number=None):
    """Post a new game (number=None) or correct an existing one. Returns the game."""
    t = _lock(tournament_id)
    require_owner_or_admin(t, user)
    if t.status != Tournament.Status.ONGOING:
        raise ValidationError({"detail": "Results can only be entered while the event is ongoing."})
    if not isinstance(day, int) or isinstance(day, bool) or not 1 <= day <= MAX_DAYS:
        raise ValidationError({"day": [f"Day must be a whole number from 1 to {MAX_DAYS}."]})
    if t.event_type == Tournament.EventType.SCRIM and day != 1:
        raise ValidationError({"day": ["A scrim runs on a single day. Use day 1."]})
    if t.royale_games.filter(is_summary=True).exists():
        raise ValidationError({"detail": "A final table was typed in for this event. Remove it to enter games one by one."})
    clean = _validate_rows(t, rows)

    if number is None:
        last = t.royale_games.order_by("-day", "-number").first()
        if last and day < last.day:
            raise ValidationError({"day": [f"Game {last.number} was on day {last.day}. A new game cannot be on an earlier day."]})
        number = (t.royale_games.aggregate(m=Max("number"))["m"] or 0) + 1
        game = RoyaleGame.objects.create(tournament=t, number=number, day=day, map_name=map_name[:40], submitted_by=user)
        verb = "posted"
    else:
        game = get_object_or_404(RoyaleGame, tournament=t, number=number)
        game.day, game.map_name, game.submitted_by = day, map_name[:40], user
        game.save(update_fields=["day", "map_name", "submitted_by"])
        verb = "corrected"
    _write_results(t, game, clean)
    leaderboard.recalculate_royale(t)
    notify_many(_users(t.registrations.select_related("team", "player__user")), "MATCH", f"Game {game.number} results",
                f"Results for game {game.number} of {t.name} were {verb}.", {"tournament_id": t.pk})
    broadcast_tournament(t.pk, SCOPE)
    return game


@transaction.atomic
def delete_game(tournament_id, user, number):
    t = _lock(tournament_id)
    require_owner_or_admin(t, user)
    if t.status != Tournament.Status.ONGOING:
        raise ValidationError({"detail": "Games can only be removed while the event is ongoing."})
    get_object_or_404(RoyaleGame, tournament=t, number=number).delete()
    for i, g in enumerate(t.royale_games.order_by("day", "number"), start=1):  # keep numbers 1, 2, 3 ...
        if g.number != i:
            RoyaleGame.objects.filter(pk=g.pk).update(number=i)
    leaderboard.recalculate_royale(t)
    broadcast_tournament(t.pk, SCOPE)


# -------------------------------------------------------------- read side
def standings(tournament, day=None):
    """Overall (or one day's) points table, ranked by the tie-break rules."""
    regs = list(tournament.registrations.select_related("team", "player__user"))
    rows = {r.pk: {"registration": r.pk, "name": display_name(r), "seed": r.seed_number, "games": 0, "wwcd": 0,
                   "placement_points": 0, "kill_points": 0, "kills": 0, "total": 0, "last_placement": None, "per_game": []}
            for r in regs}
    qs = RoyaleResult.objects.filter(game__tournament=tournament).select_related("game").order_by("game__day", "game__number")
    if day:
        qs = qs.filter(game__day=day)
    for res in qs:
        row = rows.get(res.registration_id)
        if row is None:
            continue
        if res.game.is_summary:  # a typed-in final table carries its own games and chicken dinners
            row["games"] += res.games_played
            row["wwcd"] += res.wwcd
        else:
            row["games"] += 1
            row["wwcd"] += res.placement == 1
            row["per_game"].append({"game": res.game.number, "day": res.game.day, "placement": res.placement,
                                    "kills": res.kills, "points": res.total})
        row["placement_points"] += res.placement_points
        row["kill_points"] += res.kill_points
        row["kills"] += res.kills
        row["total"] += res.total
        row["last_placement"] = res.placement
    return scoring.rank_rows(list(rows.values()))


def payload(tournament, day=None):
    games = list(tournament.royale_games.prefetch_related("results__registration__team", "results__registration__player__user"))
    return {
        "tournament": tournament.pk, "format": tournament.format, "event_type": tournament.event_type,
        "status": tournament.status, "kill_points": tournament.kill_points, "placement_points": tournament.placement_points,
        "days": sorted({g.day for g in games}), "day": day,
        "final_table": any(g.is_summary for g in games),
        "games": [{"number": g.number, "day": g.day, "map_name": g.map_name, "is_summary": g.is_summary,
                   "results": [{"registration": r.registration_id, "name": display_name(r.registration), "placement": r.placement,
                                "kills": r.kills, "placement_points": r.placement_points, "kill_points": r.kill_points, "total": r.total}
                               for r in g.results.all()]} for g in games],
        "standings": standings(tournament, day),
        "teams": [{"registration": r.pk, "name": display_name(r), "seed": r.seed_number}
                  for r in tournament.registrations.select_related("team", "player__user").order_by("seed_number", "id")],
    }


# ------------------------------------------------------- offline: final table
def _ival(row, key, i, lo, hi, default=None):
    v = row.get(key, default)
    if v is None:
        return None
    if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
        raise ValidationError({"results": [f"Row {i}: {key.replace('_', ' ')} must be a whole number from {lo} to {hi}."]})
    return v


def submit_final_table(tournament_id, user, rows, finish_event=False):
    """Offline events: type each team's totals once instead of posting games. Ranks come from the totals.

    Works on an upcoming event (it is started first) or an ongoing one with no per-game results.
    """
    with transaction.atomic():
        t = _lock(tournament_id)
        require_owner_or_admin(t, user)
        if t.status not in (Tournament.Status.UPCOMING, Tournament.Status.ONGOING):
            raise ValidationError({"detail": "Results can only be entered before the event is finished."})
        if t.royale_games.filter(is_summary=False).exists():
            raise ValidationError({"detail": "This event already has games entered one by one. Remove them first to type a final table."})
        ids = set(t.registrations.values_list("pk", flat=True))
        clean, seen = [], set()
        for i, row in enumerate(rows or [], start=1):
            rid = row.get("registration")
            if rid not in ids or rid in seen:
                raise ValidationError({"results": [f"Row {i}: unknown or repeated team."]})
            seen.add(rid)
            games = _ival(row, "games", i, 1, 99, 1)
            wwcd = _ival(row, "wwcd", i, 0, 99, 0)
            if wwcd > games:
                raise ValidationError({"results": [f"Row {i}: chicken dinners cannot be more than games played."]})
            place_pts = _ival(row, "placement_points", i, 0, 9999, 0)
            kill_pts = _ival(row, "kill_points", i, 0, 9999, 0)
            total = _ival(row, "total", i, 0, 99999)
            clean.append({"registration": rid, "games": games, "wwcd": wwcd, "placement_points": place_pts, "kill_points": kill_pts,
                          "total": place_pts + kill_pts if total is None else total})
        if ids - seen:
            raise ValidationError({"results": [f"Enter all {len(ids)} teams. {len(ids) - len(seen)} missing."]})
        if t.status == Tournament.Status.UPCOMING:
            start(t.pk, user, force=True)
        t.royale_games.filter(is_summary=True).delete()
        game = RoyaleGame.objects.create(tournament=t, number=1, day=1, map_name="Final table", is_summary=True, submitted_by=user)
        order = sorted(clean, key=lambda r: (-r["total"], -r["wwcd"], -r["placement_points"], -r["kill_points"]))
        RoyaleResult.objects.bulk_create([
            RoyaleResult(game=game, registration_id=r["registration"], placement=rank, kills=0, placement_points=r["placement_points"],
                         kill_points=r["kill_points"], total=r["total"], games_played=r["games"], wwcd=r["wwcd"])
            for rank, r in enumerate(order, start=1)])
        leaderboard.recalculate_royale(t)
        broadcast_tournament(t.pk, SCOPE)
    if finish_event:
        finish(t.pk, user, True)
    return t


@transaction.atomic
def delete_final_table(tournament_id, user):
    t = _lock(tournament_id)
    require_owner_or_admin(t, user)
    if t.status != Tournament.Status.ONGOING:
        raise ValidationError({"detail": "The final table can only be removed while the event is ongoing."})
    t.royale_games.filter(is_summary=True).delete()
    leaderboard.recalculate_royale(t)
    broadcast_tournament(t.pk, SCOPE)


# ------------------------------------------------------------------ finish
@transaction.atomic
def finish(tournament_id, user, confirmed):
    t = _lock(tournament_id)
    require_owner_or_admin(t, user)
    if not confirmed:
        raise ValidationError({"confirm": ["Please confirm that you want to finish this event. Results can no longer be changed."]})
    if t.status != Tournament.Status.ONGOING:
        raise ValidationError({"detail": "Only an ongoing event can be finished."})
    if not t.royale_games.exists():
        raise ValidationError({"detail": "Enter at least one game before finishing."})
    table = standings(t)
    placements = [TournamentRegistration.objects.get(pk=r["registration"]) for r in table]
    t.status = Tournament.Status.COMPLETED
    if t.end_date is None:
        t.end_date = timezone.now()
    t.save(update_fields=["status", "end_date"])
    leaderboard.recalculate_royale(t)
    if t.event_type == Tournament.EventType.TOURNAMENT:  # scrims are practice: no global points, no prizes
        leaderboard.finalize_tournament(t, placements)
        prizes.award_prizes(t, placements)
    notify_many(_users(placements), "TOURNAMENT", "Event finished",
                f"{t.name} has finished. Check the final points table.", {"tournament_id": t.pk})
    broadcast_tournament(t.pk, SCOPE)
    return t
