from django.conf import settings
from django.db import models


class PlayerProfile(models.Model):
    """
    A player's competitive identity. References: SRS-52..SRS-61, UC-12.
    Created automatically for every user whose role is PLAYER (see signals.py).
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="player_profile"
    )
    player_code = models.CharField(max_length=20, unique=True, blank=True)  # SRS-53
    in_game_name = models.CharField(max_length=60, blank=True, default="")
    preferred_games = models.JSONField(default=list, blank=True)
    contact_details = models.CharField(max_length=150, blank=True, default="")
    total_wins = models.PositiveIntegerField(default=0)
    total_losses = models.PositiveIntegerField(default=0)
    global_points = models.PositiveIntegerField(default=0)
    global_rank = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["global_rank", "-global_points", "id"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.player_code:
            # Built from the primary key, so it is unique by construction (SRS-53).
            self.player_code = f"EGS-P-{self.pk:05d}"
            super().save(update_fields=["player_code"])

    def __str__(self) -> str:
        return f"{self.player_code} ({self.user.username})"
