from django.conf import settings
from django.db import models


class StreamLink(models.Model):
    """A YouTube / Twitch / Streamlabs stream attached to a tournament or one of its matches (SRS-103)."""

    class Platform(models.TextChoices):
        YOUTUBE = "YOUTUBE"
        TWITCH = "TWITCH"
        STREAMLABS = "STREAMLABS"

    tournament = models.ForeignKey("tournaments.Tournament", on_delete=models.CASCADE, related_name="streams")
    match = models.ForeignKey("matches.Match", null=True, blank=True, on_delete=models.CASCADE, related_name="streams")
    platform = models.CharField(max_length=12, choices=Platform.choices)
    url = models.URLField(max_length=300)
    channel_identifier = models.CharField(max_length=120)
    streamer_name = models.CharField(max_length=80, blank=True)
    is_live = models.BooleanField(default=False)
    viewer_count = models.PositiveIntegerField(default=0)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_live", "created_at", "id"]
        indexes = [models.Index(fields=["tournament", "is_live"])]
        constraints = [models.UniqueConstraint(fields=["tournament", "match", "url"], name="uniq_stream_per_target")]
