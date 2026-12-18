"""Standings and global ranking (SRS-87..SRS-93)."""
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.players.models import PlayerProfile

from .models import LeaderboardEntry

logger = logging.getLogger("egs.leaderboard")

WIN_POINTS = 3
# Extra global points for the top three of every finished tournament.
PLACEMENT_BONUS = {1: 20, 2: 12, 3: 6}
PERIODS = {"7d": 7, "30d": 30, "all": None}


def _display(reg):
    return reg.team.name if reg.team_id else reg.player.user.username


def recalculate_tournament(tournament):
    """
    Rebuild standings from completed matches after every result (SRS-87, UC-17).
    If anything goes wrong the previous leaderboard is kept and the error is logged.
    """
    try:
        with transaction.atomic():
            regs = list(tournament.registrations.all())
            stats = {r.pk: {"w": 0, "l": 0, "d": 0} for r in regs}
            done = tournament.matches.filter(status="COMPLETED", is_bye=False).exclude(winner=None)
            for m in done:
                loser_id = m.participant_b_id if m.winner_id == m.participant_a_id else m.participant_a_id
                stats[m.winner_id]["w"] += 1
                stats[loser_id]["l"] += 1
                if m.score_a is not None and m.score_b is not None:
                    margin = abs(m.score_a - m.score_b)
                    stats[m.winner_id]["d"] += margin
                    stats[loser_id]["d"] -= margin
            ordered = sorted(
                regs,
                key=lambda r: (-stats[r.pk]["w"], -stats[r.pk]["d"], r.seed_number or 10**6, r.pk),
            )
            existing = {e.registration_id: e for e in tournament.leaderboard_entries.all()}
            for rank, reg in enumerate(ordered, start=1):
                s = stats[reg.pk]
                values = {"wins": s["w"], "losses": s["l"], "score_diff": s["d"],
                          "points": s["w"] * WIN_POINTS, "rank": rank}
                entry = existing.get(reg.pk)
                if entry is None:
                    LeaderboardEntry.objects.create(tournament=tournament, registration=reg, **values)
                elif any(getattr(entry, k) != v for k, v in values.items()):
                    for k, v in values.items():
                        setattr(entry, k, v)
                    entry.save()
    except Exception:  # UC-17 extension: keep the previous leaderboard
        logger.exception("Leaderboard recalculation failed for tournament %s", tournament.pk)


def recalculate_royale(tournament):
    """Battle royale standings: one row per team from the points table (wins = games won, score_diff = kills)."""
    from apps.royale.services import standings  # local import: royale imports this module

    with transaction.atomic():
        existing = {e.registration_id: e for e in tournament.leaderboard_entries.all()}
        for row in standings(tournament):
            values = {"wins": row["wwcd"], "losses": row["games"] - row["wwcd"], "score_diff": row["kills"],
                      "points": row["total"], "rank": row["rank"]}
            entry = existing.get(row["registration"])
            if entry is None:
                LeaderboardEntry.objects.create(tournament=tournament, registration_id=row["registration"], **values)
            else:
                for k, v in values.items():
                    setattr(entry, k, v)
                entry.save()


def _members(reg):
    if reg.player_id:
        return [reg.player]
    return [m.player for m in reg.team.memberships.select_related("player__user")]


@transaction.atomic
def finalize_tournament(tournament, placements):
    """Lock in final ranks and update every player's global ranking (SRS-92)."""
    entries = {e.registration_id: e for e in tournament.leaderboard_entries.all()}
    for place, reg in enumerate(placements, start=1):
        entry = entries.get(reg.pk)
        if entry and entry.rank != place:
            entry.rank = place
            entry.save(update_fields=["rank", "updated_at"])

    for place, reg in enumerate(placements, start=1):
        entry = entries.get(reg.pk)
        if entry is None:
            continue
        royale = tournament.format == "BATTLE_ROYALE"
        for player in _members(reg):
            player.total_wins += entry.wins
            # A battle royale game is not a loss for the 15 teams that did not win it, so only brackets count losses.
            player.total_losses += 0 if royale else entry.losses
            # Points tables run in the tens or hundreds, so global points use the same scale as a bracket: wins x 3.
            player.global_points += (entry.wins * WIN_POINTS if royale else entry.points) + PLACEMENT_BONUS.get(place, 0)
            player.save(update_fields=["total_wins", "total_losses", "global_points"])
    refresh_global_ranks()


@transaction.atomic
def refresh_global_ranks():
    """Order every player with points by points, then wins (SRS-92, SRS-93)."""
    ranked = list(PlayerProfile.objects.filter(global_points__gt=0).order_by("-global_points", "-total_wins", "id"))
    for rank, p in enumerate(ranked, start=1):
        if p.global_rank != rank:
            p.global_rank = rank
            p.save(update_fields=["global_rank"])
    PlayerProfile.objects.filter(global_points=0).exclude(global_rank=None).update(global_rank=None)


# ------------------------------------------------------------ read side
def _rows(raw):
    """Sort aggregated rows and add a rank."""
    raw.sort(key=lambda r: (-r["points"], -r["wins"], r["name"].lower()))
    for i, row in enumerate(raw, start=1):
        row["rank"] = i
    return raw


def _entry_players(entry):
    """(player_id, name, team name) for everyone a leaderboard entry stands for."""
    reg = entry.registration
    if reg.player_id:
        return [(reg.player_id, reg.player.user.username, None)]
    return [(m.player_id, m.player.user.username, reg.team.name)
            for m in reg.team.memberships.select_related("player__user")]


def leaderboard_rows(kind, tournament=None, game=None, period="all"):
    """
    kind: "team" or "player". Returns (scope, rows).
      scope "tournament": the standings of one tournament
      scope "global":     stored global player ranking (no filters)
      scope "aggregate":  sums over all matching tournaments (SRS-91 filters)
    """
    base = LeaderboardEntry.objects.select_related(
        "registration__team", "registration__player__user", "tournament"
    ).exclude(tournament__status="CANCELLED")

    if tournament is not None:
        entries = base.filter(tournament=tournament).order_by("rank")
        rows = []
        for e in entries:
            if kind == "team" and e.registration.team_id:
                rows.append({"rank": e.rank, "id": e.registration.team_id, "name": _display(e.registration),
                             "wins": e.wins, "losses": e.losses, "points": e.points})
            elif kind == "player":
                for pid, name, team in _entry_players(e):
                    rows.append({"rank": e.rank, "id": pid, "name": name, "team": team,
                                 "wins": e.wins, "losses": e.losses, "points": e.points})
        return "tournament", rows

    base = base.exclude(tournament__event_type="SCRIM")  # practice sessions never count toward rankings
    days = PERIODS.get(period)
    if kind == "player" and not game and days is None:
        profiles = PlayerProfile.objects.filter(global_rank__isnull=False).select_related("user").order_by("global_rank")[:100]
        return "global", [{"rank": p.global_rank, "id": p.pk, "name": p.user.username, "wins": p.total_wins,
                           "losses": p.total_losses, "points": p.global_points} for p in profiles]

    if game:
        base = base.filter(tournament__game__iexact=game)
    if days is not None:
        base = base.filter(updated_at__gte=timezone.now() - timedelta(days=days))
    base = base.filter(wins__gt=0) | base.filter(losses__gt=0)

    agg = {}
    for e in base.distinct():
        if kind == "team":
            if not e.registration.team_id:
                continue
            targets = [(e.registration.team_id, _display(e.registration), None)]
        else:
            targets = _entry_players(e)
        for key, name, team in targets:
            row = agg.setdefault(key, {"id": key, "name": name, "team": team, "wins": 0, "losses": 0, "points": 0})
            row["wins"] += e.wins
            row["losses"] += e.losses
            row["points"] += e.points
    return "aggregate", _rows(list(agg.values()))[:100]
