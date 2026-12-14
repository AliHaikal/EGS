import pytest
from django.urls import reverse


@pytest.mark.django_db
class TestPlayers:
    """SRS-52..SRS-61, UC-12."""

    def test_player_account_gets_profile_with_unique_code(self, make_user):
        a, b = make_user("anna"), make_user("bob")
        assert a.player_profile.player_code.startswith("EGS-P-")
        assert a.player_profile.player_code != b.player_profile.player_code  # SRS-53

    def test_non_player_has_no_profile(self, make_user):
        assert not hasattr(make_user("viewer1", role="VIEWER"), "player_profile")

    def test_player_views_and_updates_own_profile(self, make_user, client_for):
        c = client_for(make_user("anna"))
        res = c.patch(reverse("player-me"),
                      {"in_game_name": "AnnaPro", "preferred_games": ["PUBG Mobile", "PUBG Mobile", "Valorant"]},
                      format="json")
        assert res.status_code == 200
        assert res.data["player"]["preferred_games"] == ["PUBG Mobile", "Valorant"]
        assert c.get(reverse("player-me")).data["in_game_name"] == "AnnaPro"

    def test_empty_in_game_name_rejected(self, make_user, client_for):
        res = client_for(make_user("anna")).patch(reverse("player-me"), {"in_game_name": "  "}, format="json")
        assert res.status_code == 400

    def test_admin_and_organizer_can_register_player(self, make_user, client_for):
        payload = {"full_name": "New Guy", "username": "newguy", "email": "newguy@x.pk",
                   "password": "Gx7!kqL92pz", "in_game_name": "NG", "preferred_games": ["Free Fire"]}
        res = client_for(make_user("org", role="ORGANIZER")).post(reverse("player-list"), payload, format="json")
        assert res.status_code == 201
        assert res.data["player"]["player_code"].startswith("EGS-P-")
        dup = client_for(make_user("adm", role="ADMIN")).post(reverse("player-list"), payload, format="json")
        assert dup.status_code == 400 and "username" in dup.data  # SRS-54

    def test_weak_password_error_is_a_plain_list(self, make_user, client_for):
        payload = {"full_name": "N G", "username": "weakling", "email": "w@x.pk",
                   "password": "Password123", "in_game_name": "W"}
        res = client_for(make_user("org", role="ORGANIZER")).post(reverse("player-list"), payload, format="json")
        assert res.status_code == 400
        assert isinstance(res.data["password"], list)  # not nested, so the UI can show it

    def test_plain_player_cannot_list_or_register(self, make_user, client_for):
        c = client_for(make_user("anna"))
        assert c.get(reverse("player-list")).status_code == 403
        assert c.post(reverse("player-list"), {}, format="json").status_code == 403

    def test_list_filters_by_game_and_search(self, make_user, client_for):
        a, b = make_user("anna"), make_user("bob")
        a.player_profile.preferred_games = ["Valorant"]; a.player_profile.save()
        b.player_profile.preferred_games = ["Free Fire"]; b.player_profile.save()
        org = client_for(make_user("org", role="ORGANIZER"))
        res = org.get(reverse("player-list"), {"game": "valorant"})
        assert [p["username"] for p in res.data["results"]] == ["anna"]
        assert res.data["count"] == 1
        assert org.get(reverse("player-list"), {"search": "bob"}).data["count"] == 1

    def test_profile_requires_login(self, make_user):
        from rest_framework.test import APIClient
        u = make_user("anna")
        assert APIClient().get(reverse("player-detail", args=[u.player_profile.pk])).status_code == 401


@pytest.mark.django_db
class TestPrivacy:
    def test_email_and_contact_hidden_from_other_players(self, make_user, client_for):
        a, b = make_user("anna"), make_user("bob", role="ORGANIZER")
        c = make_user("cara")
        pid = a.player_profile.pk
        url = reverse("player-detail", args=[pid])
        other = client_for(c).get(url).data
        assert "email" not in other and "contact_details" not in other
        for who in (a, b, make_user("boss", role="ADMIN")):
            assert "email" in client_for(who).get(url).data

    def test_me_keeps_own_contact_details(self, make_user, client_for):
        a = make_user("anna")
        data = client_for(a).get(reverse("player-me")).data
        assert "email" in data and "contact_details" in data
