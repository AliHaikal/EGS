"""Prize rules, amounts and awards (SRS-105..SRS-112)."""
import random
from decimal import Decimal

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.matches import services
from apps.prizes.models import PrizeAward
from apps.prizes.services import breakdown


def rules(*pcts):
    return {"rules": [{"placement": i, "percentage": p} for i, p in enumerate(pcts, start=1)]}


@pytest.mark.django_db
class TestPrizeRules:
    def test_set_rules_and_public_breakdown(self, make_user, make_tournament, client_for):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        res = client_for(org).put(reverse("tournament-prize-rules", args=[t.pk]), rules(50, 30, 20), format="json")
        assert res.status_code == 200
        pub = APIClient().get(reverse("tournament-prizes", args=[t.pk]))  # SRS-109, SRS-111
        assert [(r["placement"], Decimal(r["amount"])) for r in pub.data["rules"]] == [
            (1, Decimal("5000.00")), (2, Decimal("3000.00")), (3, Decimal("2000.00"))]

    @pytest.mark.parametrize("bad", [
        rules(50, 30), rules(50, 30, 21), rules(60, 50, -10), rules(100, 0),
        {"rules": []}, {"rules": "x"}, {"rules": [{"placement": 1, "percentage": "abc"}]},
        {"rules": [{"placement": 1, "percentage": 50}, {"placement": 1, "percentage": 50}]},
        {"rules": [{"placement": 1, "percentage": 50}, {"placement": 3, "percentage": 50}]},
    ])
    def test_sum_must_be_exactly_100(self, make_user, make_tournament, client_for, bad):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        res = client_for(org).put(reverse("tournament-prize-rules", args=[t.pk]), bad, format="json")
        assert res.status_code == 400  # SRS-107
        assert not t.prize_rules.exists()

    def test_rounding_leftover_goes_to_first_place(self, make_user, make_tournament):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        t.prize_pool = Decimal("100.00")
        t.save()
        from apps.prizes.services import set_rules
        set_rules(t, org, [{"placement": i, "percentage": "33.33"} for i in (1, 2)]
                  + [{"placement": 3, "percentage": "33.34"}])
        rows = breakdown(t)
        assert sum(r["amount"] for r in rows) == Decimal("100.00")  # nothing lost to rounding

    def test_only_owner_or_admin_can_set(self, make_user, make_tournament, client_for):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        url = reverse("tournament-prize-rules", args=[t.pk])
        assert client_for(make_user("org2", role="ORGANIZER")).put(url, rules(100), format="json").status_code == 403
        assert client_for(make_user("anna")).put(url, rules(100), format="json").status_code == 403
        assert client_for(make_user("adm", role="ADMIN")).put(url, rules(100), format="json").status_code == 200


@pytest.mark.django_db
class TestAwards:
    def finish(self, make_user, make_tournament, add_players, n=4):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        regs = add_players(t, n)
        from apps.prizes.services import set_rules
        set_rules(t, org, [{"placement": 1, "percentage": 50}, {"placement": 2, "percentage": 30},
                           {"placement": 3, "percentage": 20}])
        services.generate_bracket(t.pk, org, force=True, rng=random.Random(3))
        from apps.matches.tests.test_matches import play_out
        play_out(t, org)
        return org, t

    def test_awards_written_when_tournament_completes(self, make_user, make_tournament, add_players):
        org, t = self.finish(make_user, make_tournament, add_players)
        assert t.status == "COMPLETED"
        awards = {a.placement: a for a in PrizeAward.objects.filter(tournament=t)}
        assert awards[1].amount == Decimal("5000.00") and awards[1].registration.seed_number == 1  # SRS-110
        assert awards[2].amount == Decimal("3000.00") and awards[3].amount == Decimal("2000.00")
        assert sum(a.amount for a in awards.values()) == t.prize_pool

    def test_winner_sees_prize_and_history_on_profile(self, make_user, make_tournament, add_players, client_for):
        org, t = self.finish(make_user, make_tournament, add_players)
        champ = t.leaderboard_entries.get(rank=1).registration.player
        res = client_for(org).get(reverse("player-detail", args=[champ.pk]))
        assert res.status_code == 200
        assert Decimal(res.data["prizes"][0]["amount"]) == Decimal("5000.00")  # SRS-112
        assert res.data["prizes"][0]["placement"] == 1
        hist = res.data["match_history"]
        assert len(hist) >= 2 and all(h["result"] == "W" for h in hist)  # SRS-56 / SRS-83
        assert res.data["global_rank"] == 1 and res.data["total_wins"] >= 2  # SRS-93

    def test_fewer_participants_than_rules(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 2)
        from apps.prizes.services import set_rules
        set_rules(t, org, [{"placement": 1, "percentage": 50}, {"placement": 2, "percentage": 30},
                           {"placement": 3, "percentage": 20}])
        services.generate_bracket(t.pk, org, force=True)
        from apps.matches.tests.test_matches import play_out
        play_out(t, org)
        assert t.prize_awards.count() == 2  # no third entry, so no third prize

    def test_no_rules_means_no_awards(self, make_user, make_tournament, add_players):
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 2)
        services.generate_bracket(t.pk, org, force=True)
        from apps.matches.tests.test_matches import play_out
        play_out(t, org)
        assert t.status == "COMPLETED" and not t.prize_awards.exists()

    def test_rules_locked_after_completion(self, make_user, make_tournament, add_players, client_for):
        org, t = self.finish(make_user, make_tournament, add_players)
        res = client_for(org).put(reverse("tournament-prize-rules", args=[t.pk]), rules(100), format="json")
        assert res.status_code == 400
