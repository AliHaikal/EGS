"""Battle royale results: one game = one lobby where every team plays at the same time."""
from django.conf import settings
from django.db import models

from apps.tournaments.models import Tournament, TournamentRegistration


class RoyaleGame(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="royale_games")
    number = models.PositiveSmallIntegerField()  # 1, 2, 3 ... in the order played across the whole event
    day = models.PositiveSmallIntegerField(default=1)  # which day of the event (scrims have only day 1)
    map_name = models.CharField(max_length=40, blank=True)
    # True = a typed-in final table (offline events): one row per team with totals, not one real game
    is_summary = models.BooleanField(default=False)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["day", "number"]
        constraints = [models.UniqueConstraint(fields=["tournament", "number"], name="uniq_royale_game_number")]


class RoyaleResult(models.Model):
    """One team's finish in one game. Points are stored so old results keep the rules they were played under."""

    game = models.ForeignKey(RoyaleGame, on_delete=models.CASCADE, related_name="results")
    registration = models.ForeignKey(TournamentRegistration, on_delete=models.CASCADE, related_name="royale_results")
    placement = models.PositiveSmallIntegerField()
    kills = models.PositiveSmallIntegerField(default=0)
    placement_points = models.PositiveSmallIntegerField(default=0)
    kill_points = models.PositiveSmallIntegerField(default=0)
    total = models.PositiveSmallIntegerField(default=0)
    # Only used by a final table (is_summary): games played and chicken dinners typed by the organizer
    games_played = models.PositiveSmallIntegerField(default=1)
    wwcd = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["game", "placement"]
        constraints = [
            models.UniqueConstraint(fields=["game", "registration"], name="uniq_royale_result_team"),
            models.UniqueConstraint(fields=["game", "placement"], name="uniq_royale_result_place"),
        ]
