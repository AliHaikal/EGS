from django.db import models

from apps.tournaments.models import Tournament, TournamentRegistration


class PrizePoolRule(models.Model):
    """Share of the prize pool for one placement. References: SRS-106, SRS-107."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="prize_rules")
    placement = models.PositiveSmallIntegerField()
    percentage = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        ordering = ["placement"]
        constraints = [
            models.UniqueConstraint(fields=["tournament", "placement"], name="uniq_prize_rule_placement")
        ]


class PrizeAward(models.Model):
    """Prize actually won, written when the tournament completes. References: SRS-108, SRS-110, SRS-112."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="prize_awards")
    placement = models.PositiveSmallIntegerField()
    registration = models.ForeignKey(
        TournamentRegistration, on_delete=models.CASCADE, related_name="prize_awards"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["tournament", "placement"]
        constraints = [
            models.UniqueConstraint(fields=["tournament", "placement"], name="uniq_prize_award_placement")
        ]
