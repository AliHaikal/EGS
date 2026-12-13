"""Database-level tests for brackets, results, scheduling (SRS-74..SRS-86)."""
import random
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.matches import services
from apps.matches.models import Match
from apps.tournaments.models import Tournament, TournamentRegistration


def playable(t):
    return list(t.matches.filter(status="UPCOMING", participant_a__isnull=False, participant_b__isnull=False)
                .order_by("bracket_type", "round_number", "match_number"))


def play_out(t, organizer):
    """Always let the better seed (lower number) win, until nothing is left to play."""
    guard = 0
    while (ms := playable(t)):
        guard += 1
        assert guard < 500, "tournament never finished"
        m = ms[0]
        a, b = m.participant_a, m.participant_b
        winner = a if a.seed_number < b.seed_number else b
        services.submit_result(m.pk, organizer, winner.pk)
    t.refresh_from_db()


@pytest.mark.django_db
class TestFullTournaments:
    @pytest.mark.parametrize("fmt,n", [
        ("SINGLE_ELIMINATION", 2), ("SINGLE_ELIMINATION", 3), ("SINGLE_ELIMINATION", 5),
        ("SINGLE_ELIMINATION", 8), ("SINGLE_ELIMINATION", 11),
        ("DOUBLE_ELIMINATION", 3), ("DOUBLE_ELIMINATION", 4), ("DOUBLE_ELIMINATION", 6),
        ("DOUBLE_ELIMINATION", 8), ("DOUBLE_ELIMINATION", 11),
        ("ROUND_ROBIN", 2), ("ROUND_ROBIN", 5), ("ROUND_ROBIN", 6),
    ])
    def test_plays_to_completion_and_best_seed_wins(self, make_user, make_tournament, add_players, fmt, n):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org, fmt=fmt)
        add_players(t, n)
        services.generate_bracket(t.pk, org, force=True, rng=random.Random(7))
        t.refresh_from_db()
        assert t.status == "ONGOING"
        play_out(t, org)
        assert t.status == "COMPLETED"
        # nothing left unplayed and every real match has exactly one recorded result
        assert not t.matches.filter(status__in=["UPCOMING", "LIVE"]).exists()
        real = t.matches.filter(is_bye=False)
        assert real.count() == {"SINGLE_ELIMINATION": n - 1, "DOUBLE_ELIMINATION": 2 * n - 2,
                                "ROUND_ROBIN": n * (n - 1) // 2}[fmt]
        assert all(m.winner_id and m.submitted_by_id and m.result_submitted_at for m in real)
        # the best seed wins and ranks are 1..n without gaps
        ranks = sorted(t.leaderboard_entries.values_list("rank", flat=True))
        assert ranks == list(range(1, n + 1))
        top = t.leaderboard_entries.get(rank=1).registration
        assert top.seed_number == 1

    def test_seeding_assigns_every_seed_once(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 6)
        services.generate_bracket(t.pk, org, force=True)
        assert sorted(t.registrations.values_list("seed_number", flat=True)) == [1, 2, 3, 4, 5, 6]

    def test_ranked_seeding_uses_global_points(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org, seeding_mode="RANKED")
        regs = add_players(t, 4)
        best = regs[2].player
        best.global_points = 500
        best.save()
        services.generate_bracket(t.pk, org, force=True)
        regs[2].refresh_from_db()
        assert regs[2].seed_number == 1


@pytest.mark.django_db
class TestGenerationRules:
    def test_needs_enough_entries(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 1)
        with pytest.raises(ValidationError):
            services.generate_bracket(t.pk, org, force=True)
        t2 = make_tournament(org, name="DE", fmt="DOUBLE_ELIMINATION")
        add_players(t2, 2)
        with pytest.raises(ValidationError):  # double elimination needs 3
            services.generate_bracket(t2.pk, org, force=True)

    def test_deadline_must_pass_unless_forced(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        with pytest.raises(ValidationError):
            services.generate_bracket(t.pk, org)
        Tournament.objects.filter(pk=t.pk).update(registration_deadline=timezone.now() - timedelta(minutes=1))
        services.generate_bracket(t.pk, org)

    def test_cannot_generate_twice(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        services.generate_bracket(t.pk, org, force=True)
        with pytest.raises(ValidationError):
            services.generate_bracket(t.pk, org, force=True)

    def test_only_owner_or_admin(self, make_user, make_tournament, add_players):
        org, other = make_user("org", role="ORGANIZER"), make_user("other", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        from rest_framework.exceptions import PermissionDenied
        with pytest.raises(PermissionDenied):
            services.generate_bracket(t.pk, other, force=True)


@pytest.mark.django_db
class TestResults:
    def setup_bracket(self, make_user, make_tournament, add_players, n=4):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, n)
        services.generate_bracket(t.pk, org, force=True, rng=random.Random(1))
        return org, t

    def test_winner_advances_and_scores_validated(self, make_user, make_tournament, add_players):
        org, t = self.setup_bracket(make_user, make_tournament, add_players)
        m = playable(t)[0]
        for bad in ({"winner": 999999}, ):
            with pytest.raises(ValidationError):
                services.submit_result(m.pk, org, bad["winner"])
        with pytest.raises(ValidationError):  # draw
            services.submit_result(m.pk, org, m.participant_a_id, 2, 2)
        with pytest.raises(ValidationError):  # scores disagree with winner
            services.submit_result(m.pk, org, m.participant_a_id, 0, 3)
        with pytest.raises(ValidationError):  # only one score
            services.submit_result(m.pk, org, m.participant_a_id, 3, None)
        services.submit_result(m.pk, org, m.participant_a_id, 3, 1)
        m.refresh_from_db()
        nxt = m.next_match
        assert m.status == "COMPLETED" and m.result_submitted_at and m.submitted_by_id == org.pk  # SRS-84
        assert m.participant_a_id in (nxt.participant_a_id, nxt.participant_b_id)  # SRS-82

    def test_cannot_submit_twice_or_before_participants_known(self, make_user, make_tournament, add_players):
        org, t = self.setup_bracket(make_user, make_tournament, add_players)
        m = playable(t)[0]
        services.submit_result(m.pk, org, m.participant_a_id)
        with pytest.raises(ValidationError):
            services.submit_result(m.pk, org, m.participant_a_id)
        final = t.matches.get(round_number=2)
        with pytest.raises(ValidationError):  # still waiting for the other semi-final
            services.submit_result(final.pk, org, m.participant_a_id)

    def test_leaderboard_updates_after_each_result(self, make_user, make_tournament, add_players):
        org, t = self.setup_bracket(make_user, make_tournament, add_players)
        m = playable(t)[0]
        services.submit_result(m.pk, org, m.participant_a_id, 3, 1)
        winner = t.leaderboard_entries.get(registration_id=m.participant_a_id)
        loser = t.leaderboard_entries.get(registration_id=m.participant_b_id)
        assert (winner.wins, winner.points, winner.score_diff) == (1, 3, 2)
        assert (loser.losses, loser.points, loser.score_diff) == (1, 0, -2)
        assert winner.rank < loser.rank

    def test_start_makes_match_live_and_result_still_allowed(self, make_user, make_tournament, add_players):
        org, t = self.setup_bracket(make_user, make_tournament, add_players)
        m = playable(t)[0]
        assert services.start_match(m, org).status == "LIVE"
        services.submit_result(m.pk, org, m.participant_b_id)
        m.refresh_from_db()
        assert m.status == "COMPLETED"

    def test_cancelling_tournament_cancels_open_matches(self, make_user, make_tournament, add_players):
        org, t = self.setup_bracket(make_user, make_tournament, add_players)
        from apps.tournaments.services import cancel_tournament
        cancel_tournament(t, org, True)
        assert not t.matches.exclude(status="CANCELLED").exists()
        with pytest.raises(ValidationError):
            services.submit_result(t.matches.first().pk, org, 1)


@pytest.mark.django_db
class TestScheduling:
    def test_schedule_and_conflict_detection(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org, fmt="ROUND_ROBIN")
        regs = add_players(t, 4)
        services.generate_bracket(t.pk, org, force=True)
        start = timezone.now() + timedelta(days=2)
        first = t.matches.order_by("round_number", "match_number").first()
        services.schedule_match(first, org, start)
        # another match with the same participant, overlapping -> rejected (SRS-80)
        clash = t.matches.exclude(pk=first.pk).filter(
            participant_a_id__in=[first.participant_a_id, first.participant_b_id]).first() or \
            t.matches.exclude(pk=first.pk).filter(
                participant_b_id__in=[first.participant_a_id, first.participant_b_id]).first()
        with pytest.raises(ValidationError):
            services.schedule_match(clash, org, start + timedelta(minutes=30))
        # back-to-back is fine
        services.schedule_match(clash, org, start + timedelta(minutes=60))

    def test_different_participants_can_play_at_the_same_time(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        services.generate_bracket(t.pk, org, force=True)
        a, b = playable(t)[:2]
        start = timezone.now() + timedelta(days=1)
        services.schedule_match(a, org, start)
        services.schedule_match(b, org, start)

    def test_cannot_schedule_completed_match(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        services.generate_bracket(t.pk, org, force=True)
        m = playable(t)[0]
        services.submit_result(m.pk, org, m.participant_a_id)
        m.refresh_from_db()
        with pytest.raises(ValidationError):
            services.schedule_match(m, org, timezone.now() + timedelta(days=1))


@pytest.mark.django_db
class TestApi:
    def test_generate_bracket_endpoint_and_public_view(self, make_user, make_tournament, add_players, client_for):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        oc = client_for(org)
        early = oc.post(reverse("generate-bracket", args=[t.pk]), {}, format="json")
        assert early.status_code == 400 and "registration" in str(early.data).lower()
        res = oc.post(reverse("generate-bracket", args=[t.pk]), {"force": True}, format="json")
        assert res.status_code == 201 and len(res.data["winners"]) == 2
        anon = APIClient().get(reverse("bracket", args=[t.pk]))  # SRS-77: everyone can see it
        assert anon.status_code == 200 and anon.data["generated"] is True
        m = anon.data["winners"][0]["matches"][0]
        assert m["participant_a"]["name"] and m["status"] == "UPCOMING"

    def test_organizer_endpoints_are_protected(self, make_user, make_tournament, add_players, client_for):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        client_for(org).post(reverse("generate-bracket", args=[t.pk]), {"force": True}, format="json")
        m = t.matches.first()
        for who in (make_user("anna"), make_user("viewer1", role="VIEWER")):
            c = client_for(who)
            assert c.post(reverse("match-submit-result", args=[m.pk]), {"winner": 1}, format="json").status_code == 403
            assert c.post(reverse("generate-bracket", args=[t.pk]), {}, format="json").status_code == 403
        other = client_for(make_user("org2", role="ORGANIZER"))
        assert other.post(reverse("match-submit-result", args=[m.pk]), {"winner": m.participant_a_id}, format="json").status_code == 403
        assert APIClient().post(reverse("match-submit-result", args=[m.pk]), {}, format="json").status_code == 401

    def test_submit_result_endpoint_and_match_list_filters(self, make_user, make_tournament, add_players, client_for):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        oc = client_for(org)
        oc.post(reverse("generate-bracket", args=[t.pk]), {"force": True}, format="json")
        m = playable(t)[0]
        res = oc.post(reverse("match-submit-result", args=[m.pk]),
                      {"winner": m.participant_a_id, "score_a": 2, "score_b": 0}, format="json")
        assert res.status_code == 200 and res.data["match"]["status"] == "COMPLETED"
        anon = APIClient()
        done = anon.get(reverse("match-list"), {"tournament": t.pk, "status": "COMPLETED"})
        assert done.data["count"] == 1
        detail = anon.get(reverse("match-detail", args=[m.pk]))
        assert detail.data["score_a"] == 2 and detail.data["winner"]["id"] == m.participant_a_id  # SRS-85
        bad = oc.post(reverse("match-submit-result", args=[m.pk]), {}, format="json")
        assert bad.status_code == 400

    def test_schedule_endpoint(self, make_user, make_tournament, add_players, client_for):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        oc = client_for(org)
        oc.post(reverse("generate-bracket", args=[t.pk]), {"force": True}, format="json")
        m = playable(t)[0]
        when = (timezone.now() + timedelta(days=3)).isoformat()
        res = oc.patch(reverse("match-schedule", args=[m.pk]), {"scheduled_at": when, "duration_minutes": 45}, format="json")
        assert res.status_code == 200 and res.data["match"]["duration_minutes"] == 45
        assert oc.patch(reverse("match-schedule", args=[m.pk]), {}, format="json").status_code == 400
