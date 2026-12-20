"""Battle royale points tables and scrims: scoring, validation, permissions, global rankings."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.leaderboard.models import LeaderboardEntry
from apps.players.models import PlayerProfile
from apps.royale import scoring
from apps.tournaments.rules import DEFAULT_PLACEMENT_POINTS

T = DEFAULT_PLACEMENT_POINTS


# ------------------------------------------------------------- pure scoring
@pytest.mark.parametrize("place,kills,expected", [
    (1, 0, 10), (2, 0, 6), (3, 0, 5), (4, 0, 4), (5, 0, 3), (6, 0, 2), (7, 0, 1), (8, 0, 1),
    (9, 0, 0), (12, 0, 0), (16, 0, 0), (25, 0, 0), (1, 7, 17), (9, 5, 5), (16, 12, 12),
])
def test_game_points_follow_the_table(place, kills, expected):
    assert scoring.game_points(T, 1, place, kills)["total"] == expected


def test_kill_points_can_be_changed():
    g = scoring.game_points(T, 2, 3, 4)
    assert g == {"placement_points": 5, "kill_points": 8, "total": 13}


def row(reg, total, wwcd=0, pp=0, kp=0, last=5, seed=1):
    return {"registration": reg, "total": total, "wwcd": wwcd, "placement_points": pp, "kill_points": kp,
            "last_placement": last, "seed": seed}


def test_tie_break_order():
    rows = [row(1, 50, wwcd=1, pp=30, kp=20), row(2, 50, wwcd=2, pp=25, kp=25),   # same total: more WWCDs wins
            row(3, 40, wwcd=0, pp=20, kp=20), row(4, 40, wwcd=0, pp=22, kp=18),   # then placement points
            row(5, 30, pp=10, kp=20, last=3), row(6, 30, pp=10, kp=20, last=1),    # then last game placement
            row(7, 20, pp=10, kp=10), row(8, 20, pp=10, kp=10)]                     # nothing separates: seed, then id
    assert [r["registration"] for r in scoring.rank_rows(rows)] == [2, 1, 4, 3, 6, 5, 7, 8]
    assert [r["rank"] for r in rows] == list(range(1, 9))


# ---------------------------------------------------------------- the API
def make_br(make_user, client_for, make_tournament, add_players, n=4, kind="TOURNAMENT", game=None):
    org = make_user("org", role="ORGANIZER")
    t = make_tournament(org, fmt="BATTLE_ROYALE", event_type=kind)
    regs = add_players(t, n)
    c = client_for(org)
    return org, t, regs, c


def start(c, t):
    return c.post(reverse("royale-start", args=[t.pk]), {"force": True}, format="json")


def game(c, t, rows, day=1, **kw):
    body = {"day": day, "results": [{"registration": r, "placement": p, "kills": k} for r, p, k in rows], **kw}
    return c.post(reverse("royale-games", args=[t.pk]), body, format="json")


@pytest.mark.django_db
class TestRoyale:
    def test_game_and_format_must_match(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        start_at = (timezone.now() + timedelta(days=5)).isoformat()
        body = {"name": "X", "game": "PUBG Mobile", "format": "SINGLE_ELIMINATION", "participant_type": "TEAM",
                "max_participants": 16, "prize_pool": 0, "start_date": start_at}
        res = c.post(reverse("tournament-list"), body, format="json")
        assert res.status_code == 400 and "points table" in str(res.data["format"])
        res = c.post(reverse("tournament-list"), {**body, "game": "Valorant", "format": "BATTLE_ROYALE"}, format="json")
        assert res.status_code == 400 and "bracket" in str(res.data["format"])
        ok = c.post(reverse("tournament-list"), {**body, "format": "BATTLE_ROYALE"}, format="json")
        assert ok.status_code == 201
        assert ok.data["tournament"]["placement_points"]["1"] == 10 and ok.data["tournament"]["kill_points"] == 1 and ok.data["tournament"]["event_type"] == "TOURNAMENT"
        scrim = c.post(reverse("tournament-list"), {**body, "name": "Scrim", "format": "BATTLE_ROYALE", "event_type": "SCRIM"}, format="json")
        assert scrim.status_code == 201 and scrim.data["tournament"]["event_type"] == "SCRIM"

    def test_custom_points_table_is_validated(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        body = {"name": "X", "game": "Free Fire", "format": "BATTLE_ROYALE", "participant_type": "TEAM", "max_participants": 12,
                "prize_pool": 0, "start_date": (timezone.now() + timedelta(days=5)).isoformat()}
        assert c.post(reverse("tournament-list"), {**body, "placement_points": {"2": 5}}, format="json").status_code == 400
        assert c.post(reverse("tournament-list"), {**body, "placement_points": {"1": 500}}, format="json").status_code == 400
        assert c.post(reverse("tournament-list"), {**body, "kill_points": 11}, format="json").status_code == 400
        ok = c.post(reverse("tournament-list"), {**body, "placement_points": {"1": 12, "2": 9}, "kill_points": 2}, format="json")
        assert ok.status_code == 201 and ok.data["tournament"]["placement_points"] == {"1": 12, "2": 9}

    def test_full_flow_points_and_ranking(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        assert start(c, t).status_code == 201
        assert game(c, t, [(a.pk, 1, 5), (b.pk, 2, 3), (cc.pk, 3, 0), (d.pk, 4, 2)]).status_code == 201
        res = game(c, t, [(a.pk, 2, 6), (b.pk, 1, 4), (cc.pk, 4, 0), (d.pk, 3, 1)], map_name="Miramar")
        assert res.status_code == 201
        table = {r["registration"]: r for r in res.data["standings"]}
        assert [table[x.pk]["total"] for x in (a, b, cc, d)] == [27, 23, 9, 12]
        assert [r["registration"] for r in res.data["standings"]] == [a.pk, b.pk, d.pk, cc.pk]
        assert table[a.pk]["wwcd"] == 1 and table[a.pk]["kills"] == 11 and table[a.pk]["games"] == 2
        assert table[a.pk]["per_game"][1] == {"game": 2, "day": 1, "placement": 2, "kills": 6, "points": 12}
        assert res.data["games"][1]["map_name"] == "Miramar"
        # public can read
        assert APIClient().get(reverse("royale", args=[t.pk])).data["standings"][0]["registration"] == a.pk

    def test_per_day_standings(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        start(c, t)
        game(c, t, [(a.pk, 1, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)], day=1)
        game(c, t, [(a.pk, 4, 0), (b.pk, 3, 0), (cc.pk, 2, 0), (d.pk, 1, 0)], day=2)
        day2 = APIClient().get(reverse("royale", args=[t.pk]), {"day": 2}).data
        assert day2["days"] == [1, 2] and day2["standings"][0]["registration"] == d.pk and day2["standings"][0]["total"] == 10
        overall = APIClient().get(reverse("royale", args=[t.pk])).data["standings"]
        assert [overall[0]["registration"], overall[1]["registration"]] == [d.pk, a.pk] and overall[0]["total"] == overall[1]["total"] == 14  # tie: D won the last game

    def test_row_validation(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        start(c, t)
        ok = [(a.pk, 1, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]
        assert "missing" in str(game(c, t, ok[:3]).data)
        assert "two teams" in str(game(c, t, [(a.pk, 1, 0), (b.pk, 1, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).data)
        assert "twice" in str(game(c, t, [(a.pk, 1, 0), (a.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).data)
        assert game(c, t, [(a.pk, 5, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).status_code == 400  # place > teams
        assert game(c, t, [(a.pk, 0, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).status_code == 400
        assert game(c, t, [(a.pk, 1, -1), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).status_code == 400
        assert game(c, t, [(a.pk, 1, 100), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).status_code == 400
        assert game(c, t, [(9999, 1, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).status_code == 400
        assert game(c, t, ok, day=0).status_code == 400
        assert t.royale_games.count() == 0  # nothing half-saved
        assert game(c, t, ok, day=2).status_code == 201
        assert "earlier day" in str(game(c, t, ok, day=1).data)

    def test_edit_and_delete_game(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        start(c, t)
        game(c, t, [(a.pk, 1, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)])
        game(c, t, [(a.pk, 4, 0), (b.pk, 3, 0), (cc.pk, 2, 0), (d.pk, 1, 0)])
        fix = {"day": 1, "results": [{"registration": a.pk, "placement": 2, "kills": 3}, {"registration": b.pk, "placement": 1, "kills": 0},
                                     {"registration": cc.pk, "placement": 3, "kills": 0}, {"registration": d.pk, "placement": 4, "kills": 0}]}
        res = c.put(reverse("royale-game", args=[t.pk, 1]), fix, format="json")
        assert res.status_code == 200 and {r["registration"]: r["total"] for r in res.data["standings"]}[a.pk] == 6 + 3 + 4
        assert t.royale_games.count() == 2
        assert c.delete(reverse("royale-game", args=[t.pk, 1])).status_code == 204
        assert list(t.royale_games.values_list("number", flat=True)) == [1]  # renumbered
        assert c.delete(reverse("royale-game", args=[t.pk, 7])).status_code == 404

    def test_permissions(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        start(c, t)
        rows = [(a.pk, 1, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]
        for user in (make_user("p", role="PLAYER"), make_user("v", role="VIEWER")):
            assert game(client_for(user), t, rows).status_code == 403
        assert game(APIClient(), t, rows).status_code in (401, 403)
        assert game(client_for(make_user("org2", role="ORGANIZER")), t, rows).status_code == 403  # not the owner
        assert game(client_for(make_user("boss", role="ADMIN")), t, rows).status_code == 201

    def test_results_need_an_ongoing_event(self, make_user, client_for, make_tournament, add_players):
        org, t, regs, c = make_br(make_user, client_for, make_tournament, add_players)
        rows = [(r.pk, i, 0) for i, r in enumerate(regs, 1)]
        assert game(c, t, rows).status_code == 400  # not started
        assert "bracket" in str(c.post(reverse("generate-bracket", args=[t.pk]), {"force": True}, format="json").data).lower()

    def test_start_rules(self, make_user, client_for, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org, fmt="BATTLE_ROYALE")
        c = client_for(org)
        add_players(t, 1)
        assert start(c, t).status_code == 400  # needs 2 entries
        assert c.post(reverse("royale-start", args=[t.pk]), {}, format="json").status_code == 400  # registration still open
        add_players(t, 3, prefix="q")
        assert start(c, t).status_code == 201 and start(c, t).status_code == 400  # only once

    def test_scrim_is_single_day_and_not_ranked_globally(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players, kind="SCRIM")
        start(c, t)
        rows = [(a.pk, 1, 4), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]
        assert game(c, t, rows, day=2).status_code == 400
        assert game(c, t, rows, day=1).status_code == 201
        fin = c.post(reverse("royale-finish", args=[t.pk]), {"confirm": True}, format="json")
        assert fin.status_code == 200 and fin.data["status"] == "COMPLETED"
        assert PlayerProfile.objects.filter(global_points__gt=0).count() == 0  # practice earns nothing
        assert LeaderboardEntry.objects.filter(tournament=t).count() == 4  # but its own table is kept
        res = APIClient().get(reverse("leaderboard"), {"type": "team", "period": "30d"})
        assert res.status_code == 200 and res.data["results"] == []

    def test_finish_awards_global_points_and_ranks(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        start(c, t)
        assert c.post(reverse("royale-finish", args=[t.pk]), {"confirm": True}, format="json").status_code == 400  # no games yet
        game(c, t, [(a.pk, 1, 5), (b.pk, 2, 3), (cc.pk, 3, 0), (d.pk, 4, 2)])
        game(c, t, [(a.pk, 1, 1), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)])
        assert c.post(reverse("royale-finish", args=[t.pk]), {}, format="json").status_code == 400  # needs confirm
        assert c.post(reverse("royale-finish", args=[t.pk]), {"confirm": True}, format="json").status_code == 200
        pa = a.player
        pa.refresh_from_db()
        assert pa.total_wins == 2 and pa.global_points == 2 * 3 + 20  # 2 game wins x 3, plus 1st place bonus
        pd = d.player
        pd.refresh_from_db()
        assert pd.total_losses == 0 and pd.global_points == 0  # 4th place: nothing
        assert [e.rank for e in LeaderboardEntry.objects.filter(tournament=t).order_by("rank")] == [1, 2, 3, 4]
        assert LeaderboardEntry.objects.get(tournament=t, registration=a).points == 15 + 11
        # a finished event is locked
        assert game(c, t, [(a.pk, 1, 0), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).status_code == 400


@pytest.mark.django_db
def test_old_bracket_event_for_a_br_game_can_still_change_dates(make_user, client_for, make_tournament):
    org = make_user("org", role="ORGANIZER")
    t = make_tournament(org)  # PUBG Mobile + single elimination, as created before points tables existed
    new_start = (t.start_date + timedelta(days=1)).isoformat()
    assert client_for(org).patch(reverse("tournament-detail", args=[t.pk]), {"start_date": new_start}, format="json").status_code == 200
    bad = client_for(org).patch(reverse("tournament-detail", args=[t.pk]), {"name": "Renamed", "game": "Free Fire"}, format="json")
    assert bad.status_code == 400  # but changing the game re-checks the pairing


# ------------------------------------------------------------- offline: typed-in final table
def final(c, t, rows, finish=False):
    body = {"results": [{"registration": r, **kw} for r, kw in rows], "finish": finish}
    return c.post(reverse("royale-final-table", args=[t.pk]), body, format="json")


@pytest.mark.django_db
class TestFinalTable:
    def test_organizer_types_totals_after_the_event_and_finishes(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        rows = [(a.pk, dict(games=8, wwcd=1, placement_points=40, kill_points=30)),
                (b.pk, dict(games=8, wwcd=3, placement_points=70, kill_points=50)),   # total 120 -> first
                (cc.pk, dict(games=8, wwcd=0, placement_points=20, kill_points=22, total=45)),  # typed total wins over the sum
                (d.pk, dict(games=8, wwcd=0, placement_points=10, kill_points=5))]
        r = final(c, t, rows, finish=True)   # event is still UPCOMING: it is started and finished in one go
        assert r.status_code == 201, r.data
        assert r.data["status"] == "COMPLETED" and r.data["final_table"] is True
        table = r.data["standings"]
        assert [x["total"] for x in table] == [120, 70, 45, 15]
        assert table[0]["wwcd"] == 3 and table[0]["games"] == 8 and table[0]["rank"] == 1
        # a finished event cannot be changed again
        assert final(c, t, rows).status_code == 400

    def test_totals_only_do_not_finish_and_can_be_replaced_or_removed(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        rows = [(x.pk, dict(placement_points=10 * i, kill_points=i)) for i, x in enumerate((a, b, cc, d), start=1)]
        assert final(c, t, rows).data["status"] == "ONGOING"
        assert final(c, t, rows).status_code == 201  # re-saving replaces the table
        assert c.delete(reverse("royale-final-table", args=[t.pk])).status_code == 204
        assert c.get(reverse("royale", args=[t.pk])).data["final_table"] is False

    def test_rules(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        ok = [(x.pk, dict(games=4, wwcd=0, placement_points=1, kill_points=1)) for x in (a, b, cc, d)]
        assert final(c, t, ok[:3]).status_code == 400                                    # a team is missing
        assert final(c, t, [(a.pk, dict(games=2, wwcd=3))] + ok[1:]).status_code == 400  # more dinners than games
        assert final(c, t, [(a.pk, dict(placement_points=-1))] + ok[1:]).status_code == 400
        assert final(c, t, ok + [(a.pk, {})]).status_code == 400                         # repeated team
        other = make_user("stranger", role="ORGANIZER")
        assert final(client_for(other), t, ok).status_code == 403

    def test_cannot_mix_with_games_entered_one_by_one(self, make_user, client_for, make_tournament, add_players):
        org, t, (a, b, cc, d), c = make_br(make_user, client_for, make_tournament, add_players)
        start(c, t)
        game(c, t, [(a.pk, 1, 2), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)])
        ok = [(x.pk, {}) for x in (a, b, cc, d)]
        assert final(c, t, ok).status_code == 400
        c.delete(reverse("royale-game", args=[t.pk, 1]))
        assert final(c, t, ok).status_code == 201
        assert game(c, t, [(a.pk, 1, 2), (b.pk, 2, 0), (cc.pk, 3, 0), (d.pk, 4, 0)]).status_code == 400


def test_more_points_always_rank_higher_whatever_the_input():
    """Random tables: the ranking is never out of order by total points."""
    import random
    from apps.royale import scoring
    rng = random.Random(7)
    for _ in range(300):
        rows = [{"registration": i, "seed": rng.choice([None, 1, 2, 3]), "total": rng.randint(0, 30), "wwcd": rng.randint(0, 3),
                 "placement_points": rng.randint(0, 20), "kill_points": rng.randint(0, 20),
                 "last_placement": rng.choice([None, 1, 2, 3, 4])} for i in range(rng.randint(2, 16))]
        ranked = scoring.rank_rows(rows)
        totals = [r["total"] for r in ranked]
        assert totals == sorted(totals, reverse=True)
        assert [r["rank"] for r in ranked] == list(range(1, len(ranked) + 1))
