"""Past events archive: real results from tournaments that were not run inside EGS.

Kept in its own tables so demo data (seed_demo --reset) can never touch it.
"""
from django.conf import settings
from django.db import models


class PastEvent(models.Model):
    TYPES = [("TOURNAMENT", "Tournament"), ("SCRIM", "Scrim")]

    name = models.CharField(max_length=150)
    game = models.CharField(max_length=60)
    event_type = models.CharField(max_length=12, choices=TYPES, default="TOURNAMENT")
    organizer_name = models.CharField(max_length=120, blank=True)
    event_date = models.DateField(null=True, blank=True)
    prize_pool = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    summary = models.TextField(blank=True, max_length=600)
    image = models.ImageField(upload_to="archive/events/", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="past_events")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-event_date", "-id"]

    def __str__(self):
        return self.name


class Placing(models.Model):
    event = models.ForeignKey(PastEvent, on_delete=models.CASCADE, related_name="placings")
    rank = models.PositiveSmallIntegerField()
    team_name = models.CharField(max_length=120)
    prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    image = models.ImageField(upload_to="archive/placings/", blank=True)
    # Optional points-table columns (battle royale posters): total = placement + kills
    matches = models.PositiveSmallIntegerField(null=True, blank=True)
    wwcd = models.PositiveSmallIntegerField(null=True, blank=True)
    placement_points = models.PositiveSmallIntegerField(null=True, blank=True)
    kill_points = models.PositiveSmallIntegerField(null=True, blank=True)
    total_points = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["event_id", "rank"]
        constraints = [models.UniqueConstraint(fields=["event", "rank"], name="uniq_placing_rank_per_event")]

    def __str__(self):
        return f"{self.event_id} #{self.rank} {self.team_name}"


class Award(models.Model):
    event = models.ForeignKey(PastEvent, on_delete=models.CASCADE, related_name="awards")
    title = models.CharField(max_length=80)  # MVP, Top fragger, ...
    player_name = models.CharField(max_length=120)
    team_name = models.CharField(max_length=120, blank=True)
    prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    image = models.ImageField(upload_to="archive/awards/", blank=True)

    class Meta:
        ordering = ["event_id", "id"]

    def __str__(self):
        return f"{self.title}: {self.player_name}"
