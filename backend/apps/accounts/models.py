import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model for EGS supporting RBAC and account blocking.
    References: SRS-01..SRS-35, UC-01..UC-09, NFR 3.1, NFR 3.4.
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        ORGANIZER = "ORGANIZER", "Organizer"
        PLAYER = "PLAYER", "Player"
        VIEWER = "VIEWER", "Viewer"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        BLOCKED = "BLOCKED", "Blocked"

    full_name = models.CharField(max_length=150)  # SRS-01
    email = models.EmailField(unique=True)  # SRS-03
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PLAYER,
        db_index=True,  # NFR 3.4
    )
    contact_number = models.CharField(max_length=30, blank=True, default="")  # SRS-01
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,  # SRS-14, NFR 3.4
    )
    onboarding_completed = models.BooleanField(default=False)  # NFR 3.6
    created_at = models.DateTimeField(auto_now_add=True)  # SRS-07
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["role", "status"], name="idx_user_role_status"),
        ]

    @property
    def is_blocked(self) -> bool:
        """Return True if the user is blocked or deactivated (SRS-15, SRS-22)."""
        return self.status == self.Status.BLOCKED or not self.is_active

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"


class PasswordResetOTP(models.Model):
    """
    Stores short-lived 6-digit OTPs for email-based password reset.
    References: SRS-29..SRS-32, UC-08.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="password_reset_otps",
    )
    otp_code = models.CharField(max_length=6)
    reset_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)  # wrong-guess counter
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"OTP for {self.user.username} (used={self.is_used})"
