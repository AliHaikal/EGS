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
