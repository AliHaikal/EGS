from django.conf import settings
from django.db import models

from apps.tournaments.models import Tournament, TournamentRegistration


class Match(models.Model):
    """One game between two registered entries. References: SRS-74..SRS-86."""

    class BracketType(models.TextChoices):
        WINNERS = "WINNERS", "Winners"
        LOSERS = "LOSERS", "Losers"
        GRAND_FINAL = "GRAND_FINAL", "Grand final"
        ROUND_ROBIN = "ROUND_ROBIN", "Round robin"

    class Status(models.TextChoices):
        UPCOMING = "UPCOMING", "Upcoming"
        LIVE = "LIVE", "Live"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="matches")
    bracket_type = models.CharField(max_length=12, choices=BracketType.choices)
    round_number = models.PositiveSmallIntegerField()
    match_number = models.PositiveSmallIntegerField()

    # Both sides are TournamentRegistration rows, so teams and solo players share one code path.
    participant_a = models.ForeignKey(
        TournamentRegistration, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    participant_b = models.ForeignKey(
        TournamentRegistration, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    winner = models.ForeignKey(
        TournamentRegistration, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    score_a = models.PositiveSmallIntegerField(null=True, blank=True)
    score_b = models.PositiveSmallIntegerField(null=True, blank=True)

    # Fixed when the bracket is generated: a dead slot will never get a participant.
    slot_a_dead = models.BooleanField(default=False)
    slot_b_dead = models.BooleanField(default=False)
    is_bye = models.BooleanField(default=False)

    scheduled_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveSmallIntegerField(default=60)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UPCOMING)

    next_match = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="feeders"
    )
    next_slot = models.CharField(max_length=1, blank=True, default="")
    loser_next_match = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="loser_feeders"
    )
    loser_next_slot = models.CharField(max_length=1, blank=True, default="")

    submitted_by = models.ForeignKey(  # SRS-84
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    result_submitted_at = models.DateTimeField(null=True, blank=True)  # SRS-84

    class Meta:
        ordering = ["tournament", "bracket_type", "round_number", "match_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["tournament", "bracket_type", "round_number", "match_number"],
                name="uniq_match_position",
            )
        ]
        indexes = [
            models.Index(fields=["tournament", "round_number"], name="idx_match_round"),
            models.Index(fields=["status"], name="idx_match_status"),
            models.Index(fields=["scheduled_at"], name="idx_match_scheduled"),
        ]

    def __str__(self) -> str:
        return f"{self.tournament_id} {self.bracket_type} R{self.round_number}#{self.match_number}"
