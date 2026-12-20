"""Load past-event results from the Markdown archive files.

  python manage.py import_archive data/archive/*.md                 # dry run, saves nothing
  python manage.py import_archive data/archive/*.md --commit        # save
  python manage.py import_archive FILE --commit --images-dir PATH   # also attach cover pictures
"""
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.archive.images import clean_image
from apps.archive.importer import parse
from apps.archive.models import Award, PastEvent, Placing


class Command(BaseCommand):
    help = "Import past events (placings, awards, cover pictures) from Markdown files. Dry run unless --commit."

    def add_arguments(self, p):
        p.add_argument("files", nargs="+")
        p.add_argument("--commit", action="store_true", help="really save (default is a dry run)")
        p.add_argument("--prefer", choices=["table", "poster"], default="table",
                       help="which spelling to use where a team has two (default: table)")
        p.add_argument("--images-dir", help="folder holding the screenshots named in 'Display images'")
        p.add_argument("--user", help="username that owns the imported events (default: first admin)")
        p.add_argument("--replace", action="store_true", help="delete and re-import events that already exist")

    def handle(self, *a, **o):
        owner = None
        if o["user"]:
            owner = User.objects.filter(username=o["user"]).first()
            if not owner:
                raise CommandError(f"No user named {o['user']}.")
        else:
            owner = User.objects.filter(role="ADMIN").order_by("id").first()
        events, warnings = [], []
        for f in o["files"]:
            path = Path(f)
            if not path.is_file():
                raise CommandError(f"File not found: {f}")
            ev, w = parse(path.read_text(encoding="utf-8"), prefer=o["prefer"])
            events += ev
            warnings += w
        if not events:
            raise CommandError("No '## Event:' blocks found.")
        if any("appears twice, the importer will refuse" in w for w in warnings):
            for w in warnings:
                self.stderr.write("! " + w)
            raise CommandError("Fix the duplicate place numbers first.")

        images = Path(o["images_dir"]) if o["images_dir"] else None
        mode = "SAVING" if o["commit"] else "DRY RUN (nothing is saved; add --commit to save)"
        self.stdout.write(self.style.MIGRATE_HEADING(f"{mode}: {len(events)} events, owner: {owner or 'nobody'}"))
        created = skipped = 0
        with transaction.atomic():
            for e in events:
                exists = PastEvent.objects.filter(name=e["name"], organizer_name=e["organizer_name"], game=e["game"])
                tag = f"{e['name']} ({e['event_type'].lower()}) [{e['organizer_name']}] {len(e['placings'])} placings, {len(e['awards'])} awards"
                if exists.exists() and not o["replace"]:
                    filled = self._fill_points(exists.first(), e) if o["commit"] else 0
                    self.stdout.write(f"  skip   {tag} (already imported{f'; filled points for {filled} teams' if filled else ''})")
                    skipped += 1
                    continue
                self.stdout.write(f"  {'create' if o['commit'] else 'would create'} {tag}")
                if o["commit"]:
                    exists.delete()
                    self._save(e, owner, images, warnings)
                created += 1
            if not o["commit"]:
                transaction.set_rollback(True)
        for w in warnings:
            self.stdout.write(self.style.WARNING("  ! " + w))
        self.stdout.write(self.style.SUCCESS(f"{'Imported' if o['commit'] else 'Would import'} {created}, skipped {skipped}."))

    @staticmethod
    def _fill_points(event, e):
        """Existing event: add points the file has and the site does not. Never overwrites what is already there."""
        by_rank = {p.rank: p for p in event.placings.all()}
        fields = ("matches", "wwcd", "placement_points", "kill_points", "total_points")
        n = 0
        for row in e["placings"]:
            cur = by_rank.get(row["rank"])
            if cur is None or cur.team_name.strip().lower() != row["team_name"].strip().lower():
                continue  # a different team at that place: leave it for a person to check
            changed = [f for f in fields if getattr(cur, f) is None and row.get(f) is not None]
            for f in changed:
                setattr(cur, f, row[f])
            if changed:
                cur.save(update_fields=changed)
                n += 1
        return n

    def _picture(self, name, images, warnings, where):
        if not name:
            return None
        if images is None:
            warnings.append(f"{where}: picture '{name}' not attached (no --images-dir given)")
            return None
        f = images / name
        if not f.is_file():
            warnings.append(f"{where}: picture '{name}' not found in {images}")
            return None
        return clean_image(SimpleUploadedFile(f.name, f.read_bytes()))

    def _save(self, e, owner, images, warnings):
        cover = self._picture(e["display_images"][0] if e["display_images"] else "", images, warnings, e["name"])
        ev = PastEvent(name=e["name"], game=e["game"], event_type=e["event_type"], organizer_name=e["organizer_name"], event_date=e["event_date"],
                       prize_pool=e["prize_pool"], created_by=owner)
        if cover:
            ev.image.save(cover.name, cover, save=False)
        ev.save()
        Placing.objects.bulk_create([Placing(event=ev, **p) for p in e["placings"]])
        for a in e["awards"]:
            img = self._picture(a.pop("image_name"), images, warnings, f"{e['name']} {a['title']}")
            aw = Award(event=ev, **a)
            if img:
                aw.image.save(img.name, img, save=False)
            aw.save()
