"""Standings and rankings (SRS-87..SRS-93)."""
import random

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.matches import services
from apps.matches.tests.test_matches import play_out


def finished(make_user, make_tournament, add_players, name="Cup", game="PUBG Mobile", n=4, prefix="p"):
    org = make_user(f"org_{name}", role="ORGANIZER")
    t = make_tournament(org, name=name)
    t.game = game
    t.save()
    add_players(t, n, prefix=prefix)
    services.generate_bracket(t.pk, org, force=True, rng=random.Random(5))
    play_out(t, org)
    return t


@pytest.mark.django_db
class TestLeaderboardApi:
    def test_pending_before_any_result(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        res = APIClient().get(reverse("leaderboard"), {"tournament": t.pk, "type": "player"})
        assert res.status_code == 200 and res.data["pending"] is True  # UC-18 "Standings Pending"

    def test_tournament_standings_have_rank_name_wins_losses_points(self, make_user, make_tournament, add_players):
        t = finished(make_user, make_tournament, add_players)
        res = APIClient().get(reverse("leaderboard"), {"tournament": t.pk, "type": "player"})
        rows = res.data["results"]
        assert [r["rank"] for r in rows] == [1, 2, 3, 4]  # SRS-90
        assert set(rows[0]) >= {"rank", "name", "wins", "losses", "points"}
        assert rows[0]["wins"] == 2 and rows[0]["points"] == 6 and rows[0]["losses"] == 0

    def test_team_board_is_empty_for_solo_tournament(self, make_user, make_tournament, add_players):
        t = finished(make_user, make_tournament, add_players)
        res = APIClient().get(reverse("leaderboard"), {"tournament": t.pk, "type": "team"})
        assert res.data["results"] == [] and res.data["pending"] is True

    def test_global_player_ranking_and_filters(self, make_user, make_tournament, add_players):
        finished(make_user, make_tournament, add_players, name="A", game="PUBG Mobile", prefix="a")
        finished(make_user, make_tournament, add_players, name="B", game="Valorant", prefix="b")
        api = APIClient()
        glob = api.get(reverse("leaderboard"), {"type": "player"})
        assert glob.data["scope"] == "global" and len(glob.data["results"]) == 6  # SRS-92 (0-point players stay unranked)
        assert [r["rank"] for r in glob.data["results"]] == list(range(1, 7))
        valorant = api.get(reverse("leaderboard"), {"type": "player", "game": "Valorant"})
        assert valorant.data["scope"] == "aggregate" and len(valorant.data["results"]) == 4  # everyone who played a match
        assert all(r["name"].startswith("b") for r in valorant.data["results"])  # SRS-91
        week = api.get(reverse("leaderboard"), {"type": "player", "period": "7d"})
        assert week.data["scope"] == "aggregate" and week.data["results"]

    def test_bad_params(self):
        api = APIClient()
        assert api.get(reverse("leaderboard"), {"type": "robot"}).status_code == 400
        assert api.get(reverse("leaderboard"), {"period": "1y"}).status_code == 400
        assert api.get(reverse("leaderboard"), {"tournament": "999"}).status_code == 400

    def test_team_aggregate_uses_team_names(self, make_user, make_tournament, client_for):
        org = make_user("orgT", role="ORGANIZER")
        t = make_tournament(org, name="Teams", participant_type="TEAM")
        from apps.teams.models import Team, TeamMembership
        from apps.tournaments.models import TournamentRegistration
        for i in range(1, 5):
            u = make_user(f"cap{i}")
            team = Team.objects.create(name=f"Team{i}", game="PUBG Mobile", captain=u.player_profile)
            TeamMembership.objects.create(team=team, player=u.player_profile, member_role="CAPTAIN")
            TournamentRegistration.objects.create(tournament=t, team=team)
        services.generate_bracket(t.pk, org, force=True, rng=random.Random(2))
        play_out(t, org)
        res = APIClient().get(reverse("leaderboard"), {"type": "team"})
        assert res.status_code == 200 and res.data["results"][0]["name"].startswith("Team")
        assert res.data["results"][0]["wins"] == 2
        players = APIClient().get(reverse("leaderboard"), {"tournament": t.pk, "type": "player"})
        assert len(players.data["results"]) == 4 and players.data["results"][0]["team"].startswith("Team")


@pytest.mark.django_db
class TestGlobalRanking:
    def test_points_are_added_once_and_ranks_are_dense(self, make_user, make_tournament, add_players):
        t = finished(make_user, make_tournament, add_players)
        from apps.players.models import PlayerProfile
        champ = t.leaderboard_entries.get(rank=1).registration.player
        champ.refresh_from_db()
        assert champ.global_points == 6 + 20 and champ.global_rank == 1  # 2 wins x 3 + 1st-place bonus
        ranks = sorted(PlayerProfile.objects.exclude(global_rank=None).values_list("global_rank", flat=True))
        assert ranks == list(range(1, len(ranks) + 1))
