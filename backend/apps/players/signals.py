from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import User

from .models import PlayerProfile


@receiver(post_save, sender=User)
def ensure_player_profile(sender, instance, **kwargs):
    """Every PLAYER user gets exactly one profile (SRS-52, SRS-53)."""
    if instance.role == User.Role.PLAYER:
        PlayerProfile.objects.get_or_create(
            user=instance,
            defaults={
                "in_game_name": instance.username,
                "contact_details": instance.contact_number,
            },
        )
