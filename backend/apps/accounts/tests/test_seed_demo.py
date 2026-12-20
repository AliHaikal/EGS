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
    done = Tournament.objects.get(name="FUUAST Open - Valorant")
    assert PrizeAward.objects.filter(tournament=done).count() == 3


def test_seed_has_points_table_events_and_a_scrim(seeded):
    cup = Tournament.objects.get(name="FUUAST PUBG Cup")
    assert (cup.format, cup.status, cup.royale_games.count()) == ("BATTLE_ROYALE", "COMPLETED", 6)
    assert PrizeAward.objects.filter(tournament=cup).count() == 3
    live = Tournament.objects.get(name="Islamabad Esports Cup")
    assert live.status == "ONGOING" and live.royale_games.count() == 5 and live.streams.filter(is_live=True).exists()
    scrim = Tournament.objects.get(event_type="SCRIM")
    assert scrim.status == "COMPLETED" and not PrizeAward.objects.filter(tournament=scrim).exists()


def test_seed_accounts_can_log_in(seeded, client):
    assert not User.objects.filter(role="ADMIN").exists()  # the real admin is created with create_admin
    r = client.post("/api/auth/login/", {"identifier": "demo_p01", "password": "Demo@12345"}, content_type="application/json")
    assert r.status_code == 200


def test_seed_refuses_twice_and_reset_works(seeded):
    with pytest.raises(CommandError):
        call_command("seed_demo")
    call_command("seed_demo", "--reset", stdout=open("/dev/null", "w"))
    assert Tournament.objects.count() == 8


def test_seed_refuses_without_debug(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")
