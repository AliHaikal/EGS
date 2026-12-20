from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.players.models import PlayerProfile
from apps.teams.models import Team

from .rules import DEFAULT_KILL_POINTS, default_placement_points


class Tournament(models.Model):
    """Core competition record. References: SRS-36..SRS-51, UC-10, UC-11."""

    class Format(models.TextChoices):
        SINGLE = "SINGLE_ELIMINATION", "Single Elimination"
        DOUBLE = "DOUBLE_ELIMINATION", "Double Elimination"
        ROUND_ROBIN = "ROUND_ROBIN", "Round Robin"
        BATTLE_ROYALE = "BATTLE_ROYALE", "Battle royale (points table)"

    class EventType(models.TextChoices):
        TOURNAMENT = "TOURNAMENT", "Tournament"
        SCRIM = "SCRIM", "Scrim (practice)"

    class ParticipantType(models.TextChoices):
        TEAM = "TEAM", "Team"
        SOLO = "SOLO", "Solo"

    class Seeding(models.TextChoices):
        RANDOM = "RANDOM", "Random"
        RANKED = "RANKED", "Ranked"

    class Status(models.TextChoices):
        UPCOMING = "UPCOMING", "Upcoming"
        ONGOING = "ONGOING", "Ongoing"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    name = models.CharField(max_length=120, unique=True)  # SRS-38
    game = models.CharField(max_length=60, db_index=True)
    format = models.CharField(max_length=20, choices=Format.choices, db_index=True)
    event_type = models.CharField(max_length=12, choices=EventType.choices, default=EventType.TOURNAMENT, db_index=True)
    # Battle royale scoring: points for each finishing place, plus points per kill, in EVERY game.
    placement_points = models.JSONField(default=default_placement_points, blank=True)
    kill_points = models.PositiveSmallIntegerField(default=DEFAULT_KILL_POINTS)
    participant_type = models.CharField(
        max_length=10, choices=ParticipantType.choices, default=ParticipantType.TEAM
    )
    seeding_mode = models.CharField(max_length=10, choices=Seeding.choices, default=Seeding.RANDOM)
    max_participants = models.PositiveIntegerField()
    max_team_size = models.PositiveSmallIntegerField(default=5)
    prize_pool = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    start_date = models.DateTimeField(db_index=True)
    end_date = models.DateTimeField(null=True, blank=True)
    registration_deadline = models.DateTimeField()
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.UPCOMING, db_index=True
    )
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organized_tournaments"
    )
    description = models.TextField(blank=True, default="")
    # When on, entries must confirm they are coming; no-shows lose their slot to the waitlist.
    checkin_required = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class TournamentRegistration(models.Model):
    """One team OR one solo player entered into a tournament (SRS-36, Phase 1 ER)."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="registrations")
    team = models.ForeignKey(Team, null=True, blank=True, on_delete=models.CASCADE, related_name="registrations")
    player = models.ForeignKey(
        PlayerProfile, null=True, blank=True, on_delete=models.CASCADE, related_name="registrations"
    )
    seed_number = models.PositiveIntegerField(null=True, blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["registered_at"]
        constraints = [
            models.UniqueConstraint(fields=["tournament", "team"], name="uniq_tournament_team"),
            models.UniqueConstraint(fields=["tournament", "player"], name="uniq_tournament_player"),
            models.CheckConstraint(
                condition=(Q(team__isnull=False, player__isnull=True) | Q(team__isnull=True, player__isnull=False)),
                name="registration_team_xor_player",
            ),
        ]


class WaitlistEntry(models.Model):
    """Someone waiting for a free slot in a full tournament. First come, first served."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="waitlist")
    team = models.ForeignKey(Team, null=True, blank=True, on_delete=models.CASCADE, related_name="waitlist_entries")
    player = models.ForeignKey(PlayerProfile, null=True, blank=True, on_delete=models.CASCADE, related_name="waitlist_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["tournament", "team"], name="uniq_waitlist_team"),
            models.UniqueConstraint(fields=["tournament", "player"], name="uniq_waitlist_player"),
            models.CheckConstraint(
                condition=(Q(team__isnull=False, player__isnull=True) | Q(team__isnull=True, player__isnull=False)),
                name="waitlist_team_xor_player",
            ),
        ]
