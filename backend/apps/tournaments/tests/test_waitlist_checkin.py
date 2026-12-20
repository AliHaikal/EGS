import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.tournaments.models import Tournament, TournamentRegistration, WaitlistEntry


def url(name, t):
    return reverse(f"tournament-{name}", args=[t.pk])


@pytest.fixture
def full(make_user, client_for, make_tournament):
    org = make_user("org", role="ORGANIZER")
    t = make_tournament(org)
    Tournament.objects.filter(pk=t.pk).update(max_participants=2)
    t.refresh_from_db()
    users = [make_user(f"u{i}") for i in range(4)]
    cs = [client_for(u) for u in users]
    for c in cs[:2]:
        assert c.post(url("register", t)).status_code == 201
    return t, org, users, cs


@pytest.mark.django_db
class TestWaitlist:
    def test_cannot_join_while_free_slots(self, make_user, client_for, make_tournament):
        t = make_tournament(make_user("org", role="ORGANIZER"))
        assert client_for(make_user("a")).post(url("waitlist", t)).status_code == 400

    def test_join_leave_and_order(self, full):
        t, _, users, cs = full
        assert cs[2].post(url("waitlist", t)).status_code == 201
        assert cs[2].post(url("waitlist", t)).status_code == 400  # twice
        assert cs[0].post(url("waitlist", t)).status_code == 400  # already registered
        cs[3].post(url("waitlist", t))
        assert [r["player_username"] for r in APIClient().get(url("waitlist", t)).data] == ["u2", "u3"]
        assert cs[2].delete(url("waitlist", t)).status_code == 200
        assert t.waitlist.count() == 1

    def test_withdraw_promotes_head_of_waitlist(self, full):
        t, _, users, cs = full
        cs[2].post(url("waitlist", t))
        cs[3].post(url("waitlist", t))
        assert cs[0].post(url("withdraw", t)).status_code == 200
        regs = set(t.registrations.values_list("player__user__username", flat=True))
        assert regs == {"u1", "u2"} and t.waitlist.count() == 1
        assert users[2].notifications.filter(title="You got a slot").exists()

    def test_withdraw_requires_registration_and_upcoming(self, full):
        t, _, users, cs = full
        assert cs[2].post(url("withdraw", t)).status_code == 400
        Tournament.objects.filter(pk=t.pk).update(status="ONGOING")
        assert cs[0].post(url("withdraw", t)).status_code == 400

    def test_anonymous_cannot_join_but_can_read(self, full):
        t = full[0]
        assert APIClient().post(url("waitlist", t)).status_code == 401
        assert APIClient().get(url("waitlist", t)).status_code == 200


@pytest.mark.django_db
class TestCheckin:
    def test_checkin_not_enabled(self, full):
        t, _, _, cs = full
        assert cs[0].post(url("check-in", t)).status_code == 400

    def test_no_shows_lose_slot_to_waitlist(self, full):
        t, org, users, cs = full
        Tournament.objects.filter(pk=t.pk).update(checkin_required=True)
        cs[2].post(url("waitlist", t))
        cs[3].post(url("waitlist", t))
        assert cs[0].post(url("check-in", t)).status_code == 200
        res = APIClient()
        oc = res
        from rest_framework_simplejwt.tokens import RefreshToken
        oc.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(org).access_token}")
        out = oc.post(url("close-checkin", t))
        assert out.status_code == 200 and out.data["removed"] == 1 and out.data["promoted"] == 1
        regs = set(t.registrations.values_list("player__user__username", flat=True))
        assert regs == {"u0", "u2"}
        assert not t.registrations.filter(checked_in_at__isnull=True).exists()

    def test_only_organizer_closes(self, full):
        t, _, _, cs = full
        Tournament.objects.filter(pk=t.pk).update(checkin_required=True)
        assert cs[0].post(url("close-checkin", t)).status_code == 403

    def test_start_blocked_until_check_in_closed(self, full):
        from apps.matches.services import generate_bracket
        from rest_framework.exceptions import ValidationError
        t, org, _, cs = full
        Tournament.objects.filter(pk=t.pk).update(checkin_required=True)
        cs[0].post(url("check-in", t))
        with pytest.raises(ValidationError):
            generate_bracket(t.pk, org, force=True)


@pytest.mark.django_db
class TestDuplicate:
    def test_copy(self, full, make_user, client_for):
        t, org, _, _ = full
        c = client_for(org) if False else None
        from rest_framework_simplejwt.tokens import RefreshToken
        oc = APIClient()
        oc.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(org).access_token}")
        r = oc.post(url("duplicate", t))
        assert r.status_code == 201 and r.data["name"] == "Cup (2)"
        r2 = oc.post(url("duplicate", t))
        assert r2.data["name"] == "Cup (3)"
        new = Tournament.objects.get(pk=r.data["id"])
        assert new.registrations.count() == 0 and new.status == "UPCOMING"
        assert (new.start_date - t.start_date).days == 7

    def test_other_organizer_and_players_blocked(self, full, make_user, client_for):
        t, _, _, cs = full
        assert cs[0].post(url("duplicate", t)).status_code == 403
        assert client_for(make_user("org2", role="ORGANIZER")).post(url("duplicate", t)).status_code == 403


@pytest.mark.django_db
class TestPublicProfile:
    def test_public_no_contact_details(self, make_user, make_tournament):
        u = make_user("ali")
        p = u.player_profile
        r = APIClient().get(reverse("player-public", args=[p.pk]))
        assert r.status_code == 200 and r.data["display_name"]
        text = str(r.data)
        assert "@egs.local" not in text and "03001234567" not in text
        assert r.data["tournaments_played"] == 0

    def test_unknown_404(self):
        assert APIClient().get(reverse("player-public", args=[99999])).status_code == 404
