from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.tournaments.models import Tournament


def payload(**over):
    start = timezone.now() + timedelta(days=10)
    data = {
        "name": "Campus Cup", "game": "Valorant", "format": "SINGLE_ELIMINATION",
        "participant_type": "TEAM", "seeding_mode": "RANDOM", "max_participants": 8,
        "max_team_size": 4, "prize_pool": "50000",
        "start_date": start.isoformat(), "registration_deadline": (start - timedelta(days=1)).isoformat(),
    }
    data.update(over)
    return data


def create(client, **over):
    res = client.post(reverse("tournament-list"), payload(**over), format="json")
    assert res.status_code == 201, res.data
    return res.data["tournament"]


@pytest.mark.django_db
class TestTournamentLifecycle:
    """SRS-36..SRS-51, UC-10, UC-11."""

    def test_organizer_creates_and_public_can_read(self, make_user, client_for):
        t = create(client_for(make_user("org", role="ORGANIZER")))
        assert t["status"] == "UPCOMING" and t["organizer_username"] == "org"
        anon = APIClient()
        assert anon.get(reverse("tournament-list")).data["count"] == 1  # SRS-39/49
        assert anon.get(reverse("tournament-detail", args=[t["id"]])).status_code == 200  # SRS-41

    def test_player_cannot_create(self, make_user, client_for):
        res = client_for(make_user("anna")).post(reverse("tournament-list"), payload(), format="json")
        assert res.status_code == 403

    def test_anonymous_cannot_create(self):
        assert APIClient().post(reverse("tournament-list"), payload(), format="json").status_code == 401

    def test_name_must_be_unique(self, make_user, client_for):
        oc = client_for(make_user("org", role="ORGANIZER"))
        create(oc)
        res = oc.post(reverse("tournament-list"), payload(name="campus cup"), format="json")
        assert res.status_code == 400 and "name" in res.data  # SRS-38

    @pytest.mark.parametrize("bad", [
        {"max_participants": 1}, {"max_team_size": 0}, {"prize_pool": "-5"},
        {"start_date": (timezone.now() - timedelta(days=1)).isoformat()},
        {"format": "LEAGUE"},
    ])
    def test_field_validation(self, make_user, client_for, bad):
        res = client_for(make_user("org", role="ORGANIZER")).post(
            reverse("tournament-list"), payload(**bad), format="json")
        assert res.status_code == 400  # SRS-37

    def test_deadline_must_not_be_after_start(self, make_user, client_for):
        start = timezone.now() + timedelta(days=5)
        res = client_for(make_user("org", role="ORGANIZER")).post(
            reverse("tournament-list"),
            payload(start_date=start.isoformat(), registration_deadline=(start + timedelta(days=1)).isoformat()),
            format="json")
        assert res.status_code == 400

    def test_deadline_defaults_to_start(self, make_user, client_for):
        data = payload()
        del data["registration_deadline"]
        res = client_for(make_user("org", role="ORGANIZER")).post(reverse("tournament-list"), data, format="json")
        assert res.status_code == 201
        assert res.data["tournament"]["registration_deadline"] == res.data["tournament"]["start_date"]

    def test_update_changes_and_rejects_no_change(self, make_user, client_for):
        oc = client_for(make_user("org", role="ORGANIZER"))
        t = create(oc)
        url = reverse("tournament-detail", args=[t["id"]])
        assert oc.patch(url, {"max_participants": 16}, format="json").status_code == 200  # SRS-43
        same = oc.patch(url, {"max_participants": 16}, format="json")
        assert same.status_code == 400  # SRS-44

    def test_only_owner_or_admin_can_update(self, make_user, client_for):
        t = create(client_for(make_user("org", role="ORGANIZER")))
        url = reverse("tournament-detail", args=[t["id"]])
        assert client_for(make_user("org2", role="ORGANIZER")).patch(url, {"max_participants": 4}, format="json").status_code == 403
        assert client_for(make_user("adm", role="ADMIN")).patch(url, {"max_participants": 4}, format="json").status_code == 200

    def test_cannot_edit_after_start(self, make_user, client_for):
        oc = client_for(make_user("org", role="ORGANIZER"))
        t = create(oc)
        Tournament.objects.filter(pk=t["id"]).update(status="ONGOING")
        assert oc.patch(reverse("tournament-detail", args=[t["id"]]), {"max_participants": 4}, format="json").status_code == 400

    def test_cancel_needs_confirmation(self, make_user, client_for):
        oc = client_for(make_user("org", role="ORGANIZER"))
        t = create(oc)
        url = reverse("tournament-cancel", args=[t["id"]])
        assert oc.post(url, {}, format="json").status_code == 400  # SRS-47
        assert oc.post(url, {"confirm": True}, format="json").status_code == 200  # SRS-46
        assert Tournament.objects.get(pk=t["id"]).status == "CANCELLED"
        assert oc.post(url, {"confirm": True}, format="json").status_code == 400  # already cancelled

    def test_cancel_notifies_participants(self, make_user, client_for, monkeypatch):
        sent = []
        from apps.tournaments import services
        monkeypatch.setattr(services, "notify_many", lambda users, *a, **k: sent.extend(u.username for u in users))
        oc = client_for(make_user("org", role="ORGANIZER"))
        t = create(oc, participant_type="SOLO")
        client_for(make_user("anna")).post(reverse("tournament-register", args=[t["id"]]))
        oc.post(reverse("tournament-cancel", args=[t["id"]]), {"confirm": True}, format="json")
        assert sent == ["anna"]  # SRS-48

    def test_list_filters(self, make_user, client_for):
        oc = client_for(make_user("org", role="ORGANIZER"))
        create(oc, name="A", game="COD Mobile")
        create(oc, name="B", game="Valorant", format="ROUND_ROBIN")
        anon = APIClient()
        url = reverse("tournament-list")
        assert anon.get(url, {"game": "valorant"}).data["count"] == 1  # SRS-50
        assert anon.get(url, {"format": "ROUND_ROBIN"}).data["count"] == 1
        assert anon.get(url, {"status": "UPCOMING"}).data["count"] == 2
        assert anon.get(url, {"status": "COMPLETED"}).data["count"] == 0
        far = (timezone.now() + timedelta(days=400)).date().isoformat()
        assert anon.get(url, {"date_from": far}).data["count"] == 0
        assert anon.get(url, {"search": "valor"}).data["count"] == 1


@pytest.mark.django_db
class TestRegistration:
    def _setup_team(self, make_user, client_for, name="cap", game="Valorant"):
        c = client_for(make_user(name))
        res = c.post(reverse("team-list"), {"name": f"Team {name}", "game": game}, format="json")
        return c, res.data["team"]["id"]

    def test_captain_registers_team(self, make_user, client_for):
        t = create(client_for(make_user("org", role="ORGANIZER")))
        cc, team_id = self._setup_team(make_user, client_for)
        res = cc.post(reverse("tournament-register", args=[t["id"]]), {"team_id": team_id}, format="json")
        assert res.status_code == 201 and res.data["tournament"]["registered_count"] == 1
        dup = cc.post(reverse("tournament-register", args=[t["id"]]), {"team_id": team_id}, format="json")
        assert dup.status_code == 400

    def test_non_captain_cannot_register_team(self, make_user, client_for):
        t = create(client_for(make_user("org", role="ORGANIZER")))
        _, team_id = self._setup_team(make_user, client_for)
        other = client_for(make_user("other"))
        assert other.post(reverse("tournament-register", args=[t["id"]]), {"team_id": team_id}, format="json").status_code == 403

    def test_team_game_must_match(self, make_user, client_for):
        t = create(client_for(make_user("org", role="ORGANIZER")))
        cc, team_id = self._setup_team(make_user, client_for, game="COD Mobile")
        assert cc.post(reverse("tournament-register", args=[t["id"]]), {"team_id": team_id}, format="json").status_code == 400

    def test_team_size_limit_from_tournament(self, make_user, client_for):
        t = create(client_for(make_user("org", role="ORGANIZER")), max_team_size=1)
        cc, team_id = self._setup_team(make_user, client_for)
        mate = make_user("mate")
        cc.post(reverse("team-invite", args=[team_id]), {"username": "mate"}, format="json")
        mc = client_for(mate)
        inv = mc.get(reverse("my-invitations")).data[0]
        mc.post(reverse("invitation-respond", args=[inv["id"]]), {"action": "accept"}, format="json")
        res = cc.post(reverse("tournament-register", args=[t["id"]]), {"team_id": team_id}, format="json")
        assert res.status_code == 400  # SRS-69

    def test_max_participants_enforced(self, make_user, client_for):
        t = create(client_for(make_user("org", role="ORGANIZER")), participant_type="SOLO", max_participants=2)
        for n in ("p1", "p2"):
            assert client_for(make_user(n)).post(reverse("tournament-register", args=[t["id"]])).status_code == 201
        full = client_for(make_user("p3")).post(reverse("tournament-register", args=[t["id"]]))
        assert full.status_code == 400 and "full" in str(full.data).lower()

    def test_deadline_and_status_block_registration(self, make_user, client_for):
        oc = client_for(make_user("org", role="ORGANIZER"))
        t = create(oc, participant_type="SOLO")
        Tournament.objects.filter(pk=t["id"]).update(registration_deadline=timezone.now() - timedelta(hours=1))
        assert client_for(make_user("p1")).post(reverse("tournament-register", args=[t["id"]])).status_code == 400
        Tournament.objects.filter(pk=t["id"]).update(
            registration_deadline=timezone.now() + timedelta(days=1), status="CANCELLED")
        assert client_for(make_user("p2")).post(reverse("tournament-register", args=[t["id"]])).status_code == 400

    def test_only_players_register_and_list_is_public(self, make_user, client_for):
        oc = client_for(make_user("org", role="ORGANIZER"))
        t = create(oc, participant_type="SOLO")
        assert oc.post(reverse("tournament-register", args=[t["id"]])).status_code == 403
        client_for(make_user("p1")).post(reverse("tournament-register", args=[t["id"]]))
        res = APIClient().get(reverse("tournament-registrations", args=[t["id"]]))
        assert res.status_code == 200 and res.data[0]["player_username"] == "p1"

    def test_db_constraint_exactly_one_of_team_or_player(self, make_user, client_for):
        from django.db import IntegrityError, transaction
        from apps.tournaments.models import TournamentRegistration
        t = create(client_for(make_user("org", role="ORGANIZER")))
        with pytest.raises(IntegrityError), transaction.atomic():
            TournamentRegistration.objects.create(tournament_id=t["id"])


@pytest.mark.django_db
def test_scrim_prize_pool_is_forced_to_zero(make_user, client_for):
    org = make_user("scrimorg", role="ORGANIZER")
    start = (timezone.now() + timedelta(days=3)).isoformat()
    r = client_for(org).post(reverse("tournament-list"), {
        "name": "Practice", "game": "PUBG Mobile", "format": "BATTLE_ROYALE", "participant_type": "TEAM", "max_participants": 8,
        "max_team_size": 5, "prize_pool": 9000, "start_date": start, "event_type": "SCRIM"}, format="json")
    assert r.status_code == 201, r.data
    assert float(r.data["tournament"]["prize_pool"]) == 0
