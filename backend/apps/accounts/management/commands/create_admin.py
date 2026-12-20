"""Create THE admin account (and make sure there is no other one).

    python manage.py create_admin --username ali --email you@example.com --full-name "Ali Abdullah"

The password is asked for twice (hidden). For scripts, set EGS_ADMIN_PASSWORD instead; it is never
taken from the command line, so it does not end up in the shell history or in git.
An existing account with that username is promoted and gets the new password.
Every other account that was an admin (for example the old demo admin) loses the admin role:
demo accounts are deleted, real ones become Viewers.
"""
import getpass
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

User = get_user_model()


class Command(BaseCommand):
    help = "Create the one and only admin account."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)
        parser.add_argument("--full-name", default="")

    def handle(self, *a, **o):
        pw = os.environ.get("EGS_ADMIN_PASSWORD")
        if not pw:
            pw = getpass.getpass("Admin password: ")
            if pw != getpass.getpass("Repeat password: "):
                raise CommandError("The passwords do not match.")
        username, email = o["username"].strip(), o["email"].strip().lower()
        try:
            validate_password(pw, User(username=username, email=email))
        except ValidationError as e:
            raise CommandError(" ".join(e.messages))
        if User.objects.filter(email__iexact=email).exclude(username=username).exists():
            raise CommandError("Another account already uses that email.")

        with transaction.atomic():
            u, created = User.objects.get_or_create(username=username, defaults={"email": email})
            u.email = email
            u.full_name = o["full_name"] or u.full_name or username
            u.role, u.is_staff, u.is_superuser, u.is_active, u.status = "ADMIN", True, True, True, "ACTIVE"
            u.set_password(pw)
            u.save()
            removed = []
            for other in User.objects.filter(role="ADMIN").exclude(pk=u.pk):
                if other.username.startswith("demo_"):
                    removed.append(f"{other.username} (deleted)")
                    other.delete()
                else:
                    other.role, other.is_staff, other.is_superuser = "VIEWER", False, False
                    other.save(update_fields=["role", "is_staff", "is_superuser"])
                    removed.append(f"{other.username} (now a Viewer)")
            User.objects.filter(is_superuser=True).exclude(pk=u.pk).update(is_superuser=False, is_staff=False)
        self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Updated'} admin '{username}'."))
        for r in removed:
            self.stdout.write(f"  removed admin role: {r}")
