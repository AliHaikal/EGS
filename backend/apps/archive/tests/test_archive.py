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

    def test_any_organizer_can_edit_but_only_owner_or_admin_can_delete(self, make_user, client_for):
        a, b, adm = make_user("a", role="ORGANIZER"), make_user("b", role="ORGANIZER"), make_user("adm", role="ADMIN")
        ev = make_event(client_for(a)).data
        url = reverse("archive-event-detail", args=[ev["id"]])
        player = make_user("pl", role="PLAYER")
        assert client_for(player).patch(url, {"name": "Hijack"}, format="json").status_code == 403
        assert client_for(b).patch(url, {"name": "Corrected"}, format="json").status_code == 200   # another organizer may fix it
        pr = client_for(b).post(reverse("archive-placing-list"), {"event": ev["id"], "rank": 2, "team_name": "X"}, format="multipart")
        assert pr.status_code == 201
        assert client_for(b).patch(reverse("archive-placing-detail", args=[pr.data["id"]]), {"total_points": 77}, format="json").status_code == 200
        assert client_for(b).delete(url).status_code == 403                                         # deleting stays with owner/admin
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


# ---- reading poster pictures ----
GOOD = """```json
{"event": {"name": "Instant Showdown", "game": "PUBG Mobile", "event_type": "SCRIM", "organizer_name": "Star Rising",
           "event_date": "2025-04-10", "prize_pool": 20000},
 "placings": [
  {"rank": 1, "team_name": "SI X MINI", "matches": 8, "wwcd": 3, "placement_points": 70, "kill_points": 50, "total_points": 120},
  {"rank": 2, "team_name": "7SHORE", "matches": 8, "wwcd": 1, "placement_points": 60, "kill_points": 40, "total_points": 99},
  {"rank": 2, "team_name": "DUPLICATE RANK", "total_points": 5},
  {"rank": 3, "team_name": "", "total_points": 5}],
 "awards": [{"title": "MVP", "player_name": "Ace", "team_name": "SI X MINI"}, {"title": "", "player_name": "x"}],
 "notes": []}
```"""


def test_parse_cleans_the_model_reply():
    from apps.archive import reader
    d = reader.parse(GOOD)
    assert d["event"]["event_type"] == "SCRIM" and d["event"]["prize_pool"] is None  # scrims have no prizes
    assert [p["rank"] for p in d["placings"]] == [1, 2]  # duplicate and nameless rows dropped
    assert d["placings"][0]["total_points"] == 120 and d["placings"][0]["wwcd"] == 3
    assert len(d["awards"]) == 1
    assert any("add up" in n for n in d["notes"])  # 60 + 40 != 99
    assert any("Skipped" in n for n in d["notes"])


def test_parse_rejects_garbage():
    from apps.archive import reader
    with pytest.raises(reader.ReaderError):
        reader.parse("sorry, I cannot read that")


def test_read_poster_endpoint(settings, monkeypatch, make_user, client_for):
    from apps.archive import reader
    org = make_user("rpo", role="ORGANIZER")
    settings.GEMINI_API_KEY = "x"
    monkeypatch.setattr(reader, "_call_gemini", lambda images: GOOD)
    r = client_for(org).post(reverse("archive-read-poster"), {"images": [png((200, 100))]}, format="multipart")
    assert r.status_code == 200 and r.data["engine"] == "gemini" and len(r.data["placings"]) == 2
    # no key -> clear message, not a crash
    settings.GEMINI_API_KEY = ""
    r = client_for(org).post(reverse("archive-read-poster"), {"images": [png((200, 100))]}, format="multipart")
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.data["detail"]


def test_read_poster_needs_organizer_and_valid_pictures(make_user, client_for):
    player = make_user("rpp", role="PLAYER")
    assert client_for(player).post(reverse("archive-read-poster"), {"images": [png((50, 50))]}, format="multipart").status_code == 403
    org = make_user("rpo2", role="ORGANIZER")
    assert client_for(org).post(reverse("archive-read-poster"), {}, format="multipart").status_code == 400


def test_save_draft_creates_everything_or_nothing(make_user, client_for):
    import json
    org = make_user("rpo3", role="ORGANIZER"); c = client_for(org)
    draft = {"event": {"name": "Cup", "game": "PUBG Mobile", "event_type": "TOURNAMENT"},
             "placings": [{"rank": 1, "team_name": "A", "total_points": 10, "wwcd": 1}, {"rank": 2, "team_name": "B"}],
             "awards": [{"title": "MVP", "player_name": "Z", "team_name": "A"}]}
    r = c.post(reverse("archive-save-draft"), {"data": json.dumps(draft), "image": png((100, 80))}, format="multipart")
    assert r.status_code == 201 and len(r.data["placings"]) == 2 and r.data["placings"][0]["total_points"] == 10
    assert r.data["created_by_name"] == "rpo3" and r.data["image"]
    bad = {**draft, "placings": [{"rank": 1, "team_name": "A"}, {"rank": 1, "team_name": "Dup"}], "event": {**draft["event"], "name": "Broken"}}
    r = c.post(reverse("archive-save-draft"), {"data": json.dumps(bad)}, format="multipart")
    assert r.status_code == 400 and not PastEvent.objects.filter(name="Broken").exists()


# ---- order by points, and scrims without prizes ----
def test_past_event_table_is_always_in_points_order(make_user, client_for):
    import json
    org = make_user("ordr", role="ORGANIZER"); c = client_for(org)
    draft = {"event": {"name": "Order Cup", "game": "PUBG Mobile", "event_type": "TOURNAMENT"},
             "placings": [{"rank": 1, "team_name": "LOW", "total_points": 40},
                          {"rank": 2, "team_name": "HIGH", "total_points": 90},
                          {"rank": 3, "team_name": "MID", "total_points": 60}]}
    r = c.post(reverse("archive-save-draft"), {"data": json.dumps(draft)}, format="multipart")
    assert [(p["rank"], p["team_name"]) for p in r.data["placings"]] == [(1, "HIGH"), (2, "MID"), (3, "LOW")]
    lst = c.get(reverse("archive-event-list")).data
    assert (lst["results"] if isinstance(lst, dict) else lst)[0]["champion"] == "HIGH"


def test_draft_from_poster_is_reranked_by_points():
    from apps.archive import reader
    d = reader.parse('{"event":{"name":"X","game":"PUBG Mobile"},"placings":['
                     '{"rank":1,"team_name":"A","total_points":50},{"rank":2,"team_name":"B","total_points":80}]}')
    assert [p["team_name"] for p in d["placings"]] == ["B", "A"] and d["placings"][0]["rank"] == 1
    assert any("re-ordered" in n for n in d["notes"])


def test_scrims_have_no_prize_pool(make_user, client_for):
    import json
    org = make_user("scr", role="ORGANIZER"); c = client_for(org)
    from apps.archive import reader
    d = reader.parse('{"event":{"name":"S","game":"PUBG Mobile","event_type":"SCRIM","prize_pool":5000},'
                     '"placings":[{"rank":1,"team_name":"A","prize_amount":1000}]}')
    assert d["event"]["prize_pool"] is None and d["placings"][0]["prize_amount"] is None
    r = c.post(reverse("archive-save-draft"), {"data": json.dumps({"event": {"name": "S2", "game": "PUBG Mobile", "event_type": "SCRIM", "prize_pool": 5000}, "placings": []})}, format="multipart")
    assert r.status_code == 201 and r.data["prize_pool"] is None
