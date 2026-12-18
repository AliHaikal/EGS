"""Past events archive: permissions, validation, image handling, and isolation from demo data."""
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from apps.archive.models import Award, PastEvent, Placing


def png(size=(3000, 2000), fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", size, (20, 40, 90)).save(buf, fmt)
    return SimpleUploadedFile("poster.png", buf.getvalue(), content_type="image/png")


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def make_event(client, **extra):
    data = {"name": "FUUAST Open", "game": "PUBG Mobile", "organizer_name": "Gamerz Hub",
            "event_date": "2026-03-14", "prize_pool": "50000", **extra}
    return client.post(reverse("archive-event-list"), data, format="multipart")


@pytest.mark.django_db
class TestArchive:
    def test_public_can_read_but_not_write(self, make_user, client_for):
        org = make_user("org", role="ORGANIZER")
        make_event(client_for(org))
        anon = APIClient()
        assert anon.get(reverse("archive-event-list")).status_code == 200
        assert make_event(anon).status_code in (401, 403)

    @pytest.mark.parametrize("role", ["PLAYER", "VIEWER"])
    def test_players_and_viewers_cannot_write(self, make_user, client_for, role):
        assert make_event(client_for(make_user("p", role=role))).status_code == 403

    def test_organizer_creates_event_with_placings_awards(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        ev = make_event(c).data
        assert c.post(reverse("archive-placing-list"), {"event": ev["id"], "rank": 1, "team_name": "Alpha", "prize_amount": "25000"}, format="multipart").status_code == 201
        assert c.post(reverse("archive-award-list"), {"event": ev["id"], "title": "MVP", "player_name": "Zed", "team_name": "Alpha"}, format="multipart").status_code == 201
        detail = APIClient().get(reverse("archive-event-detail", args=[ev["id"]])).data
        assert detail["placings"][0]["team_name"] == "Alpha" and detail["awards"][0]["title"] == "MVP"
        row = APIClient().get(reverse("archive-event-list")).data["results"][0]
        assert row["champion"] == "Alpha" and row["mvp"] == "Zed"

    def test_filter_by_event_type(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        make_event(c, name="Cup")
        make_event(c, name="Practice", event_type="SCRIM")
        names = lambda q: sorted(r["name"] for r in APIClient().get(reverse("archive-event-list"), q).data["results"])
        assert names({}) == ["Cup", "Practice"] and names({"type": "SCRIM"}) == ["Practice"] and names({"type": "TOURNAMENT"}) == ["Cup"]
        assert make_event(c, name="Bad", event_type="NOPE").status_code == 400

    def test_duplicate_rank_rejected(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        ev = make_event(c).data
        body = {"event": ev["id"], "rank": 1, "team_name": "A"}
        assert c.post(reverse("archive-placing-list"), body, format="multipart").status_code == 201
        res = c.post(reverse("archive-placing-list"), {**body, "team_name": "B"}, format="multipart")
        assert res.status_code == 400 and "already filled" in str(res.data)

    def test_only_owner_or_admin_can_change(self, make_user, client_for):
        a, b, adm = make_user("a", role="ORGANIZER"), make_user("b", role="ORGANIZER"), make_user("adm", role="ADMIN")
        ev = make_event(client_for(a)).data
        url = reverse("archive-event-detail", args=[ev["id"]])
        assert client_for(b).patch(url, {"name": "Hijack"}, format="json").status_code == 403
        assert client_for(b).post(reverse("archive-placing-list"), {"event": ev["id"], "rank": 2, "team_name": "X"}, format="multipart").status_code == 403
        assert client_for(a).patch(url, {"name": "Renamed"}, format="json").status_code == 200
        assert client_for(adm).delete(url).status_code == 204

    def test_image_is_shrunk_and_saved_as_webp(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        res = make_event(c, image=png())
        assert res.status_code == 201
        ev = PastEvent.objects.get()
        assert ev.image.name.endswith(".webp")
        with Image.open(ev.image.path) as im:
            assert im.format == "WEBP" and max(im.size) <= 1600

    def test_fake_image_and_oversize_rejected(self, make_user, client_for):
        c = client_for(make_user("org", role="ORGANIZER"))
        fake = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
        assert make_event(c, image=fake).status_code == 400
        big = SimpleUploadedFile("b.png", b"0" * (5 * 1024 * 1024 + 1), content_type="image/png")
        assert make_event(c, image=big).status_code == 400
        assert PastEvent.objects.count() == 0

    def test_seed_demo_reset_never_touches_archive(self, make_user, client_for, settings):
        settings.DEBUG = True
        c = client_for(make_user("org", role="ORGANIZER"))
        ev = make_event(c).data
        c.post(reverse("archive-placing-list"), {"event": ev["id"], "rank": 1, "team_name": "Alpha"}, format="multipart")
        call_command("seed_demo", "--reset", "--yes-i-know")
        call_command("seed_demo", "--reset", "--yes-i-know")
        assert PastEvent.objects.filter(name="FUUAST Open").exists()
        assert Placing.objects.count() == 1 and Award.objects.count() == 0
