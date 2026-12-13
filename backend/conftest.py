import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _clear_cache_between_tests():
    """Throttle counters live in the cache; reset so tests never affect each other."""
    cache.clear()
    yield
    cache.clear()


from rest_framework.test import APIClient  # noqa: E402
from django.urls import reverse  # noqa: E402


@pytest.fixture
def make_user(db):
    """Create a user quickly: make_user("anna", role="PLAYER")."""
    from apps.accounts.models import User

    def _make(username, role="PLAYER", password="Password123", **extra):
        user = User(
            username=username, email=f"{username}@egs.local", full_name=username.title(),
            contact_number="03001234567", role=role, is_staff=(role == "ADMIN"), **extra,
        )
        user.set_password(password)
        user.save()
        return user

    return _make


@pytest.fixture
def client_for():
    """Return an APIClient logged in as the given user."""

    def _client(user, password="Password123"):
        c = APIClient()
        res = c.post(reverse("auth-login"), {"identifier": user.username, "password": password}, format="json")
        assert res.status_code == 200, res.data
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return c

    return _client


@pytest.fixture
def make_tournament(db):
    """Build a tournament straight in the database (fast; no HTTP)."""
    from datetime import timedelta
    from django.utils import timezone
    from apps.tournaments.models import Tournament

    def _make(organizer, name="Cup", fmt="SINGLE_ELIMINATION", participant_type="SOLO", **extra):
        start = timezone.now() + timedelta(days=5)
        return Tournament.objects.create(
            name=name, game="PUBG Mobile", format=fmt, participant_type=participant_type,
            max_participants=64, max_team_size=5, prize_pool=10000, start_date=start,
            registration_deadline=start - timedelta(days=1), organizer=organizer, **extra,
        )

    return _make


@pytest.fixture
def add_players(db):
    """Register n fast solo players (no password hashing) in a tournament."""
    from apps.accounts.models import User
    from apps.tournaments.models import TournamentRegistration

    def _add(tournament, n, prefix="p"):
        regs = []
        for i in range(1, n + 1):
            u = User.objects.create(username=f"{prefix}{tournament.pk}_{i}", email=f"{prefix}{tournament.pk}_{i}@x.pk",
                                    full_name=f"P {i}", role="PLAYER", password="!")
            regs.append(TournamentRegistration.objects.create(tournament=tournament, player=u.player_profile))
        return regs

    return _add
