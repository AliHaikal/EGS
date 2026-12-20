from rest_framework import serializers

from .models import User
from .services import validate_password_complexity


class UserSerializer(serializers.ModelSerializer):
    """Read serializer exposing user profile fields (SRS-07, SRS-17)."""

    registration_date = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "username",
            "email",
            "role",
            "contact_number",
            "status",
            "onboarding_completed",
            "registration_date",
        ]
        read_only_fields = ["id", "status", "registration_date"]


class AdminCreateUserSerializer(serializers.ModelSerializer):
    """
    Admin-only serializer for creating users (Organizer, Player or Viewer; the admin is created once from the command line).
    References: SRS-01..SRS-05, UC-01.
    """

    def validate_role(self, value):
        # There is one admin, created with `manage.py create_admin`. It cannot be handed out from the site.
        if value == User.Role.ADMIN and not (self.instance is not None and self.instance.role == User.Role.ADMIN):
            raise serializers.ValidationError("There is only one admin account. It cannot be given to other users.")
        return value

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "username",
            "email",
            "password",
            "role",
            "contact_number",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]
        extra_kwargs = {
            "full_name": {"required": True, "allow_blank": False},
            "username": {"required": True, "allow_blank": False},
            "email": {"required": True, "allow_blank": False},
            "role": {"required": True},
            "contact_number": {"required": True, "allow_blank": False},
        }

    def validate_username(self, value: str) -> str:
        cleaned = value.strip()
        if User.objects.filter(username__iexact=cleaned).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return cleaned

    def validate_email(self, value: str) -> str:
        cleaned = value.strip().lower()
        if User.objects.filter(email__iexact=cleaned).exists():
            raise serializers.ValidationError("A user with this email address already exists.")
        return cleaned

    def validate_password(self, value: str) -> str:
        validate_password_complexity(value, field=None)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        if user.role == User.Role.ADMIN:
            user.is_staff = True
        user.save()
        return user


class AdminUpdateUserSerializer(serializers.ModelSerializer):
    """
    Admin serializer for updating user details with no-change detection.
    References: SRS-08..SRS-11, UC-03.
    """

    class Meta:
        model = User
        fields = ["full_name", "role", "contact_number", "email"]

    def validate_role(self, value):
        # There is one admin, created with `manage.py create_admin`. It cannot be handed out from the site.
        if value == User.Role.ADMIN and not (self.instance is not None and self.instance.role == User.Role.ADMIN):
            raise serializers.ValidationError("There is only one admin account. It cannot be given to other users.")
        return value

    def validate_email(self, value: str) -> str:
        cleaned = value.strip().lower()
        qs = User.objects.filter(email__iexact=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A user with this email address already exists.")
        return cleaned

    def validate(self, attrs):
        if self.instance is not None:
            has_change = any(
                getattr(self.instance, field) != value
                for field, value in attrs.items()
            )
            if not has_change:
                # SRS-10: Reject no-change updates
                raise serializers.ValidationError(
                    {"detail": "No changes detected. Update at least one field before saving."}
                )
        return attrs


class PublicRegisterSerializer(serializers.ModelSerializer):
    """
    Public self-registration for Player, Organizer, and Viewer accounts.
    Blocks self-assigning ADMIN role (NFR 3.1, NFR 3.2).
    """

    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(
        choices=[
            (User.Role.PLAYER, "Player"),
            (User.Role.ORGANIZER, "Organizer"),
            (User.Role.VIEWER, "Viewer"),
        ],
        default=User.Role.PLAYER,
    )

    class Meta:
        model = User
        fields = ["id", "full_name", "username", "email", "password", "role", "contact_number"]
        read_only_fields = ["id"]
        extra_kwargs = {
            "full_name": {"required": True, "allow_blank": False},
            "username": {"required": True, "allow_blank": False},
            "email": {"required": True, "allow_blank": False},
        }

    def validate_username(self, value: str) -> str:
        cleaned = value.strip()
        if User.objects.filter(username__iexact=cleaned).exists():
            raise serializers.ValidationError("This username is already taken.")
        return cleaned

    def validate_email(self, value: str) -> str:
        cleaned = value.strip().lower()
        if User.objects.filter(email__iexact=cleaned).exists():
            raise serializers.ValidationError("This email address is already registered.")
        return cleaned

    def validate_password(self, value: str) -> str:
        validate_password_complexity(value, field=None)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    """Validates login identifier (username or email) and password (SRS-20)."""

    identifier = serializers.CharField(required=True, allow_blank=False)
    password = serializers.CharField(required=True, allow_blank=False, write_only=True)


class ChangePasswordSerializer(serializers.Serializer):
    """Validates current and new passwords (SRS-25..SRS-28)."""

    current_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)
    confirm_password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": ["New password and confirmation do not match."]}
            )
        return attrs


class ForgotPasswordSerializer(serializers.Serializer):
    """Validates email for OTP generation (SRS-29)."""

    email = serializers.EmailField(required=True)


class ResetPasswordSerializer(serializers.Serializer):
    """Validates email, OTP, and new password (SRS-31)."""

    email = serializers.EmailField(required=True)
    otp_code = serializers.CharField(required=True, max_length=6)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)
    confirm_password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": ["New password and confirmation do not match."]}
            )
        return attrs


class LogoutSerializer(serializers.Serializer):
    """Validates refresh token for blacklisting on logout (SRS-34)."""

    refresh = serializers.CharField(required=True)


class BlockUserSerializer(serializers.Serializer):
    """Validates block/unblock action (SRS-12..SRS-14)."""

    action = serializers.ChoiceField(choices=["block", "unblock"], default="block")
