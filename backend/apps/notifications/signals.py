"""Admin alerts for new users and new tournaments (SRS-120)."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import User
from apps.tournaments.models import Tournament

from .services import notify_admins


@receiver(post_save, sender=User, dispatch_uid="egs_notify_admin_new_user")
def new_user(sender, instance, created, **kwargs):
    if created and instance.role != "ADMIN":
        notify_admins("ADMIN", "New user registered", f"{instance.username} joined as {instance.role.title()}.",
                      {"user_id": instance.pk}, exclude=instance)


@receiver(post_save, sender=Tournament, dispatch_uid="egs_notify_admin_new_tournament")
def new_tournament(sender, instance, created, **kwargs):
    if created:
        notify_admins("ADMIN", "New tournament", f"{instance.name} was created by {instance.organizer.username}.",
                      {"tournament_id": instance.pk})
