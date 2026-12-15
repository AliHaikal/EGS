import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.accounts.models import User
from apps.matches.models import Match
from apps.notifications.models import DisputeReport
from apps.prizes.models import PrizeAward
from apps.streaming.models import StreamLink
from apps.tournaments.models import Tournament

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded(settings):
    settings.DEBUG = True
    call_command("seed_demo", stdout=open("/dev/null", "w"))


def test_seed_creates_every_state(seeded):
    states = set(Tournament.objects.values_list("status", flat=True))
    assert {"COMPLETED", "ONGOING", "CANCELLED"} <= states
    assert Tournament.objects.filter(status="UPCOMING").count() == 2
    assert Match.objects.filter(status="LIVE").exists()
    assert StreamLink.objects.filter(is_live=True).exists()
    assert DisputeReport.objects.exists()
    done = Tournament.objects.get(name__startswith="FUUAST Open")
    assert PrizeAward.objects.filter(tournament=done).count() == 3


def test_seed_accounts_can_log_in(seeded, client):
    assert User.objects.filter(role="ADMIN", username="demo_admin").exists()
    r = client.post("/api/auth/login/", {"identifier": "demo_p01", "password": "Demo@12345"}, content_type="application/json")
    assert r.status_code == 200


def test_seed_refuses_twice_and_reset_works(seeded):
    with pytest.raises(CommandError):
        call_command("seed_demo")
    call_command("seed_demo", "--reset", stdout=open("/dev/null", "w"))
    assert Tournament.objects.count() == 6


def test_seed_refuses_without_debug(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")
