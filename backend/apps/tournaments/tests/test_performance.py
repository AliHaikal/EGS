"""Guards against N+1 queries on the busiest read endpoints (NFR 3.4)."""
import random

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.matches import services as ms
from apps.matches.tests.test_matches import play_out


@pytest.fixture
def busy(make_user, make_tournament, add_players):
    org = make_user("org", role="ORGANIZER")
    done = make_tournament(org, name="Done")
    add_players(done, 16, prefix="d")
    ms.generate_bracket(done.pk, org, force=True, rng=random.Random(1))
    play_out(done, org)
    for i in range(15):
        make_tournament(org, name=f"T{i}")
    live = make_tournament(org, name="Live")
    add_players(live, 32, prefix="l")
    ms.generate_bracket(live.pk, org, force=True, rng=random.Random(2))
    return org, done, live


@pytest.mark.django_db
class TestQueryCounts:
    def test_tournament_list(self, busy, django_assert_max_num_queries):
        with django_assert_max_num_queries(8):
            res = APIClient().get(reverse("tournament-list"), {"page_size": 20})
        assert res.status_code == 200 and res.data["count"] == 17

    def test_bracket_of_32_entries(self, busy, django_assert_max_num_queries):
        _, _, live = busy
        with django_assert_max_num_queries(8):
            res = APIClient().get(reverse("bracket", args=[live.pk]))
        assert res.status_code == 200 and res.data["generated"]

    def test_match_list(self, busy, django_assert_max_num_queries):
        with django_assert_max_num_queries(8):
            assert APIClient().get(reverse("match-list")).status_code == 200

    def test_standings_and_global_board(self, busy, django_assert_max_num_queries):
        _, done, _ = busy
        api = APIClient()
        with django_assert_max_num_queries(8):
            assert api.get(reverse("leaderboard"), {"tournament": done.pk, "type": "player"}).status_code == 200
        with django_assert_max_num_queries(10):
            assert api.get(reverse("leaderboard"), {"type": "player"}).status_code == 200
        with django_assert_max_num_queries(12):
            assert api.get(reverse("leaderboard"), {"type": "player", "period": "7d"}).status_code == 200

    def test_players_list_for_admin(self, busy, make_user, client_for, django_assert_max_num_queries):
        admin = make_user("boss", role="ADMIN")
        api = client_for(admin)
        with django_assert_max_num_queries(10):
            res = api.get(reverse("player-list"))
        assert res.status_code == 200

    def test_streams_prizes(self, busy, django_assert_max_num_queries):
        _, done, _ = busy
        with django_assert_max_num_queries(8):
            assert APIClient().get(reverse("tournament-prizes", args=[done.pk])).status_code == 200
