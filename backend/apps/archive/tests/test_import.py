from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from PIL import Image

from apps.archive.importer import parse
from apps.archive.models import Award, PastEvent, Placing

DATA = Path(__file__).resolve().parents[4] / "data" / "archive"

SAMPLE = """# Notes
## Classification
| a | b |
## Event: Cup One
Organizer: Org X
Game: PUBG Mobile
Date: 2025-04-10
Prize pool: Rs. 20,000

Placings:
01 | ALPHA / BETA | shot.jpg
2 | CHRONICLES ESPORTS (table) / CHRONICLES (poster) | Rs. 5,000 | shot.jpg
3 | GAMMA | shot.jpg

Awards:
MVP | Zed | ALPHA | Rs. 1,000 | mvp.png
? | ? | ? |

Display images: cover.png

Why: it is a poster.

---

## Unsure or conflicting
- ignored
"""


def test_parse_sample():
    ev, warn = parse(SAMPLE, prefer="poster")
    assert len(ev) == 1
    e = ev[0]
    assert (e["name"], e["organizer_name"], str(e["event_date"]), int(e["prize_pool"])) == ("Cup One", "Org X", "2025-04-10", 20000)
    assert [(p["rank"], p["team_name"]) for p in e["placings"]] == [(1, "ALPHA / BETA"), (2, "CHRONICLES"), (3, "GAMMA")]
    assert int(e["placings"][1]["prize_amount"]) == 5000 and e["placings"][0]["prize_amount"] is None
    assert [(a["title"], a["player_name"], int(a["prize_amount"])) for a in e["awards"]] == [("MVP", "Zed", 1000)]
    assert e["display_images"] == ["cover.png"]
    assert any("two spellings" in w for w in warn)
    assert parse(SAMPLE, prefer="table")[0][0]["placings"][1]["team_name"] == "CHRONICLES ESPORTS"


def test_event_type_read_from_file():
    ev, warn = parse("## Event: A\nType: Scrim\nGame: G\n## Event: B\nGame: G\n## Event: C\nType: Weird\nGame: G\n")
    assert [e["event_type"] for e in ev] == ["SCRIM", "TOURNAMENT", "TOURNAMENT"]
    assert any("not recognised" in w for w in warn)


def test_real_files_scrims():
    ev, _ = parse("\n".join(p.read_text(encoding="utf-8") for p in sorted(DATA.glob("*.md"))))
    assert sorted(e["name"] for e in ev if e["event_type"] == "SCRIM") == ["ALL PMPS MERGE D3", "PUBGM TIER1", "PUBGM TIER2", "PUBGM TIER3"]


def test_missing_and_duplicate_places_are_flagged():
    ev, warn = parse("## Event: X\nGame: G\nPlacings:\n1 | A |\n3 | B |\n3 | C |\n")
    assert any("missing" in w for w in warn) and any("appears twice" in w for w in warn)


def test_real_files_counts():
    ev, _ = parse("\n".join(p.read_text(encoding="utf-8") for p in sorted(DATA.glob("*.md"))))
    assert len(ev) == 8
    assert sum(len(e["placings"]) for e in ev) == 149
    bfg = next(e for e in ev if e["name"] == "Battle for Glory")
    assert str(bfg["event_date"]) == "2024-12-06" and int(bfg["prize_pool"]) == 20000 and bfg["display_images"] == ["Screenshot_20261217-184344.jpg"]
    assert next(e for e in ev if e["name"] == "PUBGM TIER1")["placings"][0]["team_name"] == "ROYALS ESPORTS"


@pytest.mark.django_db
class TestCommand:
    def run(self, *args):
        call_command("import_archive", *args, verbosity=0)

    def test_dry_run_saves_nothing(self):
        self.run(str(DATA / "star-rising-pro-battle.md"))
        assert PastEvent.objects.count() == 0

    def test_commit_is_idempotent_and_replace_works(self, make_user):
        make_user("boss", role="ADMIN")
        f = str(DATA / "star-rising-pro-battle.md")
        self.run(f, "--commit")
        assert PastEvent.objects.count() == 2 and Placing.objects.count() == 40
        assert PastEvent.objects.get(name="Battle for Glory").created_by.username == "boss"
        self.run(f, "--commit")  # second run must not duplicate
        assert PastEvent.objects.count() == 2 and Placing.objects.count() == 40
        self.run(f, "--commit", "--replace", "--prefer", "poster")
        assert PastEvent.objects.count() == 2
        assert Placing.objects.get(event__name="Battle for Glory", rank=1).team_name == "CRONICLES ESPORTS"

    def test_cover_picture_attached_from_images_dir(self, tmp_path, settings):
        settings.MEDIA_ROOT = tmp_path / "media"
        Image.new("RGB", (2000, 1200), (10, 80, 40)).save(tmp_path / "Screenshot_20261217-184344.jpg")
        self.run(str(DATA / "star-rising-pro-battle.md"), "--commit", "--images-dir", str(tmp_path))
        e = PastEvent.objects.get(name="Battle for Glory")
        assert e.image.name.endswith(".webp") and not PastEvent.objects.get(name="Instant Showdown Season 1").image

    def test_import_does_not_touch_other_events_and_demo_reset_keeps_it(self, settings):
        settings.DEBUG = True
        self.run(str(DATA / "star-rising-pro-battle.md"), "--commit")
        call_command("seed_demo", "--reset", "--yes-i-know")
        assert PastEvent.objects.count() == 2 and Award.objects.count() == 0

    def test_bad_file_errors(self, tmp_path):
        bad = tmp_path / "x.md"
        bad.write_text("nothing here")
        with pytest.raises(CommandError):
            self.run(str(bad))
        with pytest.raises(CommandError):
            self.run(str(tmp_path / "missing.md"))


def test_placing_stats_columns_are_read():
    from apps.archive.importer import _placing
    row = _placing(["1", "Team A", "shot.jpg", "total=120", "wwcd=3", "place=70", "kills=50", "matches=8"], "table", [], "x")
    assert row["total_points"] == 120 and row["wwcd"] == 3 and row["placement_points"] == 70
    assert row["kill_points"] == 50 and row["matches"] == 8 and row["prize_amount"] is None
    plain = _placing(["2", "Team B", "shot.jpg"], "table", [], "x")
    assert "total_points" not in plain


@pytest.mark.django_db
def test_import_fills_points_into_an_existing_event_without_overwriting(tmp_path):
    from django.core.management import call_command
    from apps.archive.models import PastEvent
    f = tmp_path / "a.md"
    f.write_text("## Event: Cup\nOrganizer: Org\nGame: PUBG Mobile\n\nPlacings:\n1 | Alpha | s.jpg\n2 | Beta | s.jpg\n", encoding="utf-8")
    call_command("import_archive", str(f), "--commit")
    ev = PastEvent.objects.get(name="Cup")
    ev.placings.filter(rank=2).update(total_points=5)           # a value a person typed in
    f.write_text("## Event: Cup\nOrganizer: Org\nGame: PUBG Mobile\n\nPlacings:\n1 | Alpha | s.jpg | total=90 wwcd=2 place=40 kills=50\n"
                 "2 | Beta | s.jpg | total=70\n3 | Gamma | s.jpg | total=1\n", encoding="utf-8")
    call_command("import_archive", str(f), "--commit")
    p1, p2 = ev.placings.get(rank=1), ev.placings.get(rank=2)
    assert (p1.total_points, p1.wwcd, p1.placement_points, p1.kill_points) == (90, 2, 40, 50)
    assert p2.total_points == 5                                  # kept, not overwritten
    assert ev.placings.count() == 2 and PastEvent.objects.count() == 1
