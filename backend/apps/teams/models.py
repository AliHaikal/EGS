from django.db import models
from django.db.models.functions import Lower

from apps.players.models import PlayerProfile


class Team(models.Model):
    """A squad of players for one game. References: SRS-62..SRS-73."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        DISBANDED = "DISBANDED", "Disbanded"

    name = models.CharField(max_length=60)
    game = models.CharField(max_length=60, db_index=True)
    logo = models.ImageField(upload_to="team_logos/", null=True, blank=True)
    captain = models.ForeignKey(
        PlayerProfile, on_delete=models.PROTECT, related_name="captained_teams"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            # SRS-63: team name unique per game (case-insensitive) among active teams
            models.UniqueConstraint(
                Lower("name"), "game",
                condition=models.Q(status="ACTIVE"),
                name="uniq_active_team_name_per_game",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.game})"


class TeamMembership(models.Model):
    class Role(models.TextChoices):
        CAPTAIN = "CAPTAIN", "Captain"
        MEMBER = "MEMBER", "Member"

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="memberships")
    player = models.ForeignKey(
        PlayerProfile, on_delete=models.CASCADE, related_name="team_memberships"
    )
    member_role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["joined_at"]
        constraints = [
            models.UniqueConstraint(fields=["team", "player"], name="uniq_team_player")
        ]


class TeamInvitation(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="invitations")
    invited_player = models.ForeignKey(
        PlayerProfile, on_delete=models.CASCADE, related_name="invitations"
    )
    invited_by = models.ForeignKey(
        PlayerProfile, on_delete=models.CASCADE, related_name="sent_invitations"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["team", "invited_player"],
                condition=models.Q(status="PENDING"),
                name="uniq_pending_invite",
            )
        ]
