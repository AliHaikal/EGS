import pytest
from django.core import mail
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import PasswordResetOTP, User


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def create_user(db):
    def make_user(
        username="player1",
        email="player1@egs.local",
        password="Password123",
        role=User.Role.PLAYER,
        full_name="Ali Abdullah",
        contact_number="03001234567",
        status=User.Status.ACTIVE,
    ):
        user = User(
            username=username,
            email=email,
            role=role,
            full_name=full_name,
            contact_number=contact_number,
            status=status,
            is_active=(status == User.Status.ACTIVE),
            is_staff=(role == User.Role.ADMIN),
        )
        user.set_password(password)
        user.save()
        return user

    return make_user


def auth_client(user, password="Password123"):
    client = APIClient()
    res = client.post(
        reverse("auth-login"),
        {"identifier": user.username, "password": password},
        format="json",
    )
    assert res.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    return client, res.data


@pytest.mark.django_db
class TestAdminUserManagement:
    """Covers SRS-01..SRS-19 (UC-01..UC-05)."""

    def test_admin_create_user_and_bcrypt_hash(self, create_user):
        admin = create_user(username="admin1", email="admin1@egs.local", role=User.Role.ADMIN)
        client, _ = auth_client(admin)

        res = client.post(
            reverse("user-list"),
            {
                "full_name": "Tasbeeha Talat",
                "username": "org_tasbeeha",
                "email": "tasbeeha@egs.local",
                "password": "StrongPass99",
                "role": User.Role.ORGANIZER,
                "contact_number": "03111234567",
            },
            format="json",
        )
        assert res.status_code == 201
        assert res.data["user"]["username"] == "org_tasbeeha"
        assert res.data["user"]["role"] == User.Role.ORGANIZER

        created = User.objects.get(username="org_tasbeeha")
        assert created.password.startswith("bcrypt_sha256$")  # NFR 3.1

    def test_admin_create_user_rejects_duplicate_username_and_email(self, create_user):
        admin = create_user(username="admin1", email="admin1@egs.local", role=User.Role.ADMIN)
        create_user(username="dupuser", email="dup@egs.local")
        client, _ = auth_client(admin)

        res = client.post(
            reverse("user-list"),
            {
                "full_name": "Dup Person",
                "username": "DUPUSER",
                "email": "DUP@egs.local",
                "password": "StrongPass99",
                "role": User.Role.PLAYER,
                "contact_number": "03009998888",
            },
            format="json",
        )
        assert res.status_code == 400
        assert "username" in res.data
        assert "email" in res.data

    def test_admin_list_search_filter_and_pagination(self, create_user):
        admin = create_user(username="admin1", email="admin1@egs.local", role=User.Role.ADMIN)
        create_user(username="faze_ali", email="faze@egs.local", role=User.Role.PLAYER, full_name="Faze Ali")
        create_user(username="org_khan", email="khan@egs.local", role=User.Role.ORGANIZER, full_name="Khan Org")
        client, _ = auth_client(admin)

        res = client.get(reverse("user-list"), {"role": "ORGANIZER", "search": "khan"})
        assert res.status_code == 200
        assert res.data["count"] == 1
        assert res.data["results"][0]["username"] == "org_khan"

    def test_admin_update_user_rejects_no_change(self, create_user):
        admin = create_user(username="admin1", email="admin1@egs.local", role=User.Role.ADMIN)
        target = create_user(username="target1", email="target1@egs.local", full_name="Target One")
        client, _ = auth_client(admin)

        no_change = client.patch(
            reverse("user-detail", args=[target.id]),
            {"full_name": "Target One", "email": "target1@egs.local"},
            format="json",
        )
        assert no_change.status_code == 400  # SRS-10

        changed = client.patch(
            reverse("user-detail", args=[target.id]),
            {"full_name": "Target Updated"},
            format="json",
        )
        assert changed.status_code == 200
        assert changed.data["user"]["full_name"] == "Target Updated"

    def test_admin_block_user_rejects_existing_jwt_and_future_logins(self, create_user):
        admin = create_user(username="admin1", email="admin1@egs.local", role=User.Role.ADMIN)
        player = create_user(username="bad_player", email="bad@egs.local", role=User.Role.PLAYER)

        player_client, _ = auth_client(player)
        assert player_client.get(reverse("auth-me")).status_code == 200

        admin_client, _ = auth_client(admin)
        block_res = admin_client.post(
            reverse("user-block", args=[player.id]),
            {"action": "block"},
            format="json",
        )
        assert block_res.status_code == 200
        assert block_res.data["user"]["status"] == User.Status.BLOCKED

        # SRS-15: Active JWT must be rejected on every subsequent request
        blocked_me = player_client.get(reverse("auth-me"))
        assert blocked_me.status_code == 401

        # SRS-22: Blocked user cannot log in
        login_res = APIClient().post(
            reverse("auth-login"),
            {"identifier": "bad_player", "password": "Password123"},
            format="json",
        )
        assert login_res.status_code == 403


@pytest.mark.django_db
class TestSecurityAndRBAC:
    """Covers SRS-20..SRS-35 (UC-06..UC-09) and RBAC permissions."""

    def test_login_by_username_or_email_and_role_redirect(self, create_user):
        org = create_user(username="org1", email="org1@egs.local", role=User.Role.ORGANIZER)
        client = APIClient()

        res_email = client.post(
            reverse("auth-login"),
            {"identifier": "org1@egs.local", "password": "Password123"},
            format="json",
        )
        assert res_email.status_code == 200
        assert res_email.data["redirect_to"] == "/organizer/dashboard"
        assert "access" in res_email.data and "refresh" in res_email.data

        bad_pw = client.post(
            reverse("auth-login"),
            {"identifier": org.username, "password": "WrongPassword1"},
            format="json",
        )
        assert bad_pw.status_code == 401

    def test_public_register_blocks_admin_role(self, api_client):
        res = api_client.post(
            reverse("auth-register"),
            {
                "full_name": "Sneaky User",
                "username": "sneaky",
                "email": "sneaky@egs.local",
                "password": "Password123",
                "role": User.Role.ADMIN,
            },
            format="json",
        )
        assert res.status_code == 400
        assert "role" in res.data

    def test_rbac_blocks_non_admin_from_user_management(self, create_user):
        player = create_user(username="p_rbac", email="p_rbac@egs.local", role=User.Role.PLAYER)
        org = create_user(username="o_rbac", email="o_rbac@egs.local", role=User.Role.ORGANIZER)

        p_client, _ = auth_client(player)
        assert p_client.get(reverse("user-list")).status_code == 403
        assert p_client.post(reverse("user-list"), {}, format="json").status_code == 403

        o_client, _ = auth_client(org)
        assert o_client.get(reverse("user-list")).status_code == 403
        # UC-02 allows Organizer to view a specific user
        assert o_client.get(reverse("user-detail", args=[player.id])).status_code == 200

    def test_change_password_rules(self, create_user):
        player = create_user(username="pw_user", email="pw@egs.local")
        client, _ = auth_client(player)

        same_pw = client.post(
            reverse("auth-change-password"),
            {
                "current_password": "Password123",
                "new_password": "Password123",
                "confirm_password": "Password123",
            },
            format="json",
        )
        assert same_pw.status_code == 400  # SRS-27

        weak_pw = client.post(
            reverse("auth-change-password"),
            {
                "current_password": "Password123",
                "new_password": "onlyletters",
                "confirm_password": "onlyletters",
            },
            format="json",
        )
        assert weak_pw.status_code == 400  # SRS-26

        ok_pw = client.post(
            reverse("auth-change-password"),
            {
                "current_password": "Password123",
                "new_password": "NewPassword456",
                "confirm_password": "NewPassword456",
            },
            format="json",
        )
        assert ok_pw.status_code == 200

    def test_forgot_and_reset_password_otp_flow(self, create_user, api_client):
        user = create_user(username="otp_user", email="otp@egs.local")

        forgot_res = api_client.post(
            reverse("auth-forgot-password"),
            {"email": "otp@egs.local"},
            format="json",
        )
        assert forgot_res.status_code == 200
        assert len(mail.outbox) == 1

        otp = PasswordResetOTP.objects.get(user=user, is_used=False)
        reset_res = api_client.post(
            reverse("auth-reset-password"),
            {
                "email": "otp@egs.local",
                "otp_code": otp.otp_code,
                "new_password": "BrandNewPass99",
                "confirm_password": "BrandNewPass99",
            },
            format="json",
        )
        assert reset_res.status_code == 200

        login_res = api_client.post(
            reverse("auth-login"),
            {"identifier": "otp_user", "password": "BrandNewPass99"},
            format="json",
        )
        assert login_res.status_code == 200

    def test_logout_blacklists_refresh_token(self, create_user):
        user = create_user(username="logout_user", email="logout@egs.local")
        client, tokens = auth_client(user)

        logout_res = client.post(
            reverse("auth-logout"),
            {"refresh": tokens["refresh"]},
            format="json",
        )
        assert logout_res.status_code == 200

        refresh_res = APIClient().post(
            reverse("token-refresh"),
            {"refresh": tokens["refresh"]},
            format="json",
        )
        assert refresh_res.status_code == 401  # SRS-34


@pytest.mark.django_db
class TestPhase2Hardening:
    """Extra security rules added after the Phase 2 review."""

    def test_otp_burns_after_five_wrong_guesses(self, create_user, api_client):
        user = create_user(email="otp@egs.local", username="otpuser")
        api_client.post(reverse("auth-forgot-password"), {"email": user.email}, format="json")
        real = PasswordResetOTP.objects.get(user=user).otp_code
        wrong = "000000" if real != "000000" else "111111"
        payload = {
            "email": user.email, "otp_code": wrong,
            "new_password": "NewPass123", "confirm_password": "NewPass123",
        }
        for _ in range(5):
            assert api_client.post(reverse("auth-reset-password"), payload, format="json").status_code == 400
        # Even the correct code no longer works once burned.
        payload["otp_code"] = real
        res = api_client.post(reverse("auth-reset-password"), payload, format="json")
        assert res.status_code == 400

    def test_login_is_throttled(self, create_user, api_client):
        create_user()
        codes = []
        for _ in range(12):
            r = api_client.post(
                reverse("auth-login"),
                {"identifier": "player1", "password": "wrong-pass-1"}, format="json",
            )
            codes.append(r.status_code)
        assert 429 in codes

    def test_admin_cannot_change_own_role(self, create_user):
        admin = create_user(username="boss", email="boss@egs.local", role=User.Role.ADMIN)
        client, _ = auth_client(admin)
        res = client.patch(
            reverse("user-detail", args=[admin.id]), {"role": "PLAYER"}, format="json"
        )
        assert res.status_code == 400
        admin.refresh_from_db()
        assert admin.role == User.Role.ADMIN


@pytest.mark.django_db
def test_register_is_rate_limited():
    from rest_framework.test import APIClient
    api = APIClient()
    codes = [api.post("/api/auth/register/", {}, format="json").status_code for _ in range(31)]
    assert codes[-1] == 429 and 429 not in codes[:30]


@pytest.mark.django_db
class TestAdminStats:
    def test_only_admin(self, make_user, client_for):
        from rest_framework.test import APIClient
        assert APIClient().get("/api/admin/stats/").status_code == 401
        for role in ("PLAYER", "ORGANIZER", "VIEWER"):
            assert client_for(make_user(role.lower(), role=role)).get("/api/admin/stats/").status_code == 403

    def test_numbers(self, make_user, make_tournament, add_players, client_for):
        admin = make_user("boss", role="ADMIN")
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 3)
        data = client_for(admin).get("/api/admin/stats/").data
        assert data["users"]["total"] == 5 and data["users"]["by_role"]["ADMIN"] == 1
        assert data["users"]["by_role"]["PLAYER"] == 3 and data["players"] == 3
        assert data["tournaments"]["total"] == 1 and data["tournaments"]["by_status"]["UPCOMING"] == 1
        assert data["tournaments"]["registrations"] == 3 and float(data["tournaments"]["prize_pool_total"]) == 10000
        assert len(data["signups_14d"]) == 14 and sum(d["count"] for d in data["signups_14d"]) == 5
        assert data["reports_open"] == 0 and len(data["recent_users"]) == 5

    def test_query_count_is_small(self, make_user, client_for, django_assert_max_num_queries):
        admin = make_user("boss", role="ADMIN")
        api = client_for(admin)
        with django_assert_max_num_queries(25):
            assert api.get("/api/admin/stats/").status_code == 200


@pytest.mark.django_db
class TestOnlyOneAdmin:
    def test_create_admin_command_replaces_every_other_admin(self, create_user, monkeypatch):
        from django.core.management import call_command
        old = create_user(username="demo_admin", email="demo_admin@egs.local", role=User.Role.ADMIN)
        other = create_user(username="second", email="second@egs.local", role=User.Role.ADMIN)
        monkeypatch.setenv("EGS_ADMIN_PASSWORD", "Str0ng-Passw0rd-xyz")
        call_command("create_admin", username="ali", email="Ali@Example.com", full_name="Ali Abdullah")
        admins = list(User.objects.filter(role="ADMIN").values_list("username", flat=True))
        assert admins == ["ali"]
        assert not User.objects.filter(pk=old.pk).exists()          # demo admin deleted
        other.refresh_from_db(); assert other.role == "VIEWER" and not other.is_staff
        ali = User.objects.get(username="ali")
        assert ali.check_password("Str0ng-Passw0rd-xyz") and ali.email == "ali@example.com" and ali.is_staff
        call_command("create_admin", username="ali", email="ali@example.com")  # safe to run again
        assert User.objects.filter(role="ADMIN").count() == 1

    def test_weak_password_is_refused(self, monkeypatch):
        from django.core.management import CommandError, call_command
        monkeypatch.setenv("EGS_ADMIN_PASSWORD", "12345678")
        with pytest.raises(CommandError):
            call_command("create_admin", username="ali", email="ali@example.com")

    def test_admin_role_cannot_be_given_through_the_site(self, create_user):
        admin = create_user(username="boss1", email="boss1@egs.local", role=User.Role.ADMIN)
        client, _ = auth_client(admin)
        res = client.post(reverse("user-list"), {"full_name": "X Y", "username": "xy", "email": "xy@egs.local",
                                                 "password": "Password123", "role": "ADMIN"}, format="json")
        assert res.status_code == 400 and "role" in res.data
        player = create_user(username="pl1", email="pl1@egs.local", role=User.Role.PLAYER)
        res = client.patch(reverse("user-detail", args=[player.pk]), {"role": "ADMIN"}, format="json")
        assert res.status_code == 400
        res = client.patch(reverse("user-detail", args=[player.pk]), {"role": "ORGANIZER"}, format="json")
        assert res.status_code == 200
