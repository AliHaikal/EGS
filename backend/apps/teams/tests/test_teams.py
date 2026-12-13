import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.teams.models import Team, TeamInvitation


def make_team(client, name="Alpha", game="PUBG Mobile"):
    res = client.post(reverse("team-list"), {"name": name, "game": game}, format="json")
    assert res.status_code == 201, res.data
    return res.data["team"]


@pytest.mark.django_db
class TestTeams:
    """SRS-62..SRS-73, UC-13, UC-14."""

    def test_creator_becomes_captain(self, make_user, client_for):
        c = client_for(make_user("cap"))
        team = make_team(c)
        assert team["member_count"] == 1
        assert team["members"][0]["member_role"] == "CAPTAIN"  # SRS-64

    def test_team_name_unique_per_game_case_insensitive(self, make_user, client_for):
        c = client_for(make_user("cap"))
        make_team(c, "Alpha", "PUBG Mobile")
        dup = c.post(reverse("team-list"), {"name": "ALPHA", "game": "PUBG Mobile"}, format="json")
        assert dup.status_code == 400  # SRS-63
        assert c.post(reverse("team-list"), {"name": "Alpha", "game": "Valorant"}, format="json").status_code == 201

    def test_non_player_cannot_create_team(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        assert c.post(reverse("team-list"), {"name": "X", "game": "Y"}, format="json").status_code == 403

    def test_public_can_read_teams(self, make_user, client_for):
        make_team(client_for(make_user("cap")))
        res = APIClient().get(reverse("team-list"), {"game": "PUBG Mobile"})
        assert res.status_code == 200 and res.data["count"] == 1  # SRS-70

    def test_invite_accept_flow(self, make_user, client_for):
        cap, mate = make_user("cap"), make_user("mate")
        cc, mc = client_for(cap), client_for(mate)
        team = make_team(cc)
        inv = cc.post(reverse("team-invite", args=[team["id"]]), {"username": "mate"}, format="json")
        assert inv.status_code == 201
        mine = mc.get(reverse("my-invitations"))
        assert len(mine.data) == 1
        res = mc.post(reverse("invitation-respond", args=[mine.data[0]["id"]]), {"action": "accept"}, format="json")
        assert res.status_code == 200
        assert Team.objects.get(pk=team["id"]).memberships.count() == 2  # SRS-67

    def test_decline_does_not_join(self, make_user, client_for):
        cc, mc = client_for(make_user("cap")), client_for(make_user("mate"))
        team = make_team(cc)
        cc.post(reverse("team-invite", args=[team["id"]]), {"username": "mate"}, format="json")
        inv = mc.get(reverse("my-invitations")).data[0]
        mc.post(reverse("invitation-respond", args=[inv["id"]]), {"action": "decline"}, format="json")
        assert Team.objects.get(pk=team["id"]).memberships.count() == 1

    def test_only_captain_can_invite_and_only_invitee_can_respond(self, make_user, client_for):
        cc, mc, oc = client_for(make_user("cap")), client_for(make_user("mate")), client_for(make_user("other"))
        team = make_team(cc)
        assert mc.post(reverse("team-invite", args=[team["id"]]), {"username": "other"}, format="json").status_code == 403
        cc.post(reverse("team-invite", args=[team["id"]]), {"username": "mate"}, format="json")
        inv_id = TeamInvitation.objects.get().pk
        assert oc.post(reverse("invitation-respond", args=[inv_id]), {"action": "accept"}, format="json").status_code == 403

    def test_duplicate_and_member_invites_rejected(self, make_user, client_for):
        make_user("mate")
        cc = client_for(make_user("cap"))
        team = make_team(cc)
        url = reverse("team-invite", args=[team["id"]])
        assert cc.post(url, {"username": "mate"}, format="json").status_code == 201
        assert cc.post(url, {"username": "mate"}, format="json").status_code == 400
        assert cc.post(url, {"username": "cap"}, format="json").status_code == 400
        assert cc.post(url, {"username": "ghost"}, format="json").status_code == 400

    def test_roster_size_limit(self, make_user, client_for, monkeypatch):
        from apps.teams import services
        monkeypatch.setattr(services, "MAX_ROSTER_SIZE", 2)
        cc = client_for(make_user("cap"))
        member = make_user("a")
        make_user("b")
        team = make_team(cc)
        url = reverse("team-invite", args=[team["id"]])
        assert cc.post(url, {"username": "a"}, format="json").status_code == 201
        mc = client_for(member)
        inv = mc.get(reverse("my-invitations")).data[0]
        mc.post(reverse("invitation-respond", args=[inv["id"]]), {"action": "accept"}, format="json")
        assert cc.post(url, {"username": "b"}, format="json").status_code == 400  # roster full (SRS-69)

    def test_remove_member_and_self_leave(self, make_user, client_for):
        cc, mc = client_for(make_user("cap")), client_for(make_user("mate"))
        team = make_team(cc)
        cc.post(reverse("team-invite", args=[team["id"]]), {"username": "mate"}, format="json")
        inv = mc.get(reverse("my-invitations")).data[0]
        mc.post(reverse("invitation-respond", args=[inv["id"]]), {"action": "accept"}, format="json")
        mate_pid = Team.objects.get(pk=team["id"]).memberships.get(member_role="MEMBER").player_id
        url = reverse("team-remove-member", args=[team["id"], mate_pid])
        cap_pid = Team.objects.get(pk=team["id"]).captain_id
        assert cc.delete(reverse("team-remove-member", args=[team["id"], cap_pid])).status_code == 400  # captain stays
        assert mc.delete(url).status_code == 200  # a member may leave
        assert Team.objects.get(pk=team["id"]).memberships.count() == 1  # SRS-68

    def test_disband_by_captain_or_admin_only(self, make_user, client_for):
        cc, oc = client_for(make_user("cap")), client_for(make_user("other"))
        team = make_team(cc)
        assert oc.post(reverse("team-disband", args=[team["id"]])).status_code == 403
        assert cc.post(reverse("team-disband", args=[team["id"]])).status_code == 200
        assert Team.objects.get(pk=team["id"]).status == "DISBANDED"  # SRS-72
        # the name becomes available again
        assert cc.post(reverse("team-list"), {"name": "Alpha", "game": "PUBG Mobile"}, format="json").status_code == 201

    def test_admin_can_disband(self, make_user, client_for):
        team = make_team(client_for(make_user("cap")))
        res = client_for(make_user("adm", role="ADMIN")).post(reverse("team-disband", args=[team["id"]]))
        assert res.status_code == 200
