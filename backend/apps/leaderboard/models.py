from django.db import models

from apps.tournaments.models import Tournament, TournamentRegistration


class LeaderboardEntry(models.Model):
    """Standing of one registered entry inside one tournament. References: SRS-87..SRS-91."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="leaderboard_entries")
    registration = models.ForeignKey(
        TournamentRegistration, on_delete=models.CASCADE, related_name="leaderboard_entries"
    )
    wins = models.PositiveIntegerField(default=0)
    losses = models.PositiveIntegerField(default=0)
    score_diff = models.IntegerField(default=0)  # tie-break: total score margin
    points = models.PositiveIntegerField(default=0)
    rank = models.PositiveIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["tournament", "rank"]
        constraints = [
            models.UniqueConstraint(fields=["tournament", "registration"], name="uniq_leaderboard_entry")
        ]
        indexes = [
            models.Index(fields=["tournament", "rank"], name="idx_lb_tournament_rank"),
            models.Index(fields=["tournament", "points"], name="idx_lb_tournament_points"),
        ]
