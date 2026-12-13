import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import PasswordResetOTP, User

MAX_OTP_ATTEMPTS = 5

ROLE_DASHBOARD_MAP = {
    User.Role.ADMIN: "/admin/dashboard",
    User.Role.ORGANIZER: "/organizer/dashboard",
    User.Role.PLAYER: "/player/dashboard",
    User.Role.VIEWER: "/",
}


def get_dashboard_redirect(role: str) -> str:
    """Return the role-specific frontend route after login (SRS-23)."""
    return ROLE_DASHBOARD_MAP.get(role, "/")


def validate_password_complexity(password: str, user=None, field: str | None = "new_password") -> None:
    """
    Validate password strength using Django's configured validators plus a
    character-diversity check (SRS-26, SRS-31).
    """
    errors = []
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        errors.extend(exc.messages)

    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        errors.append("Password must contain both letters and numbers.")

    if errors:
        # Field-level validators (field=None) must raise a plain list; otherwise DRF
        # nests the dict under the field name and the UI shows "[object Object]".
        raise ValidationError({field: errors} if field else errors)


def authenticate_user(identifier: str, password: str) -> dict:
    """
    Authenticate a user by username or email and return JWT tokens + metadata.
    References: SRS-20..SRS-24, UC-06.
    """
    user = User.objects.filter(
        Q(username__iexact=identifier.strip()) | Q(email__iexact=identifier.strip())
    ).first()

    if user is None or not user.check_password(password):
        # SRS-21: clear error for invalid username/email or password
        raise AuthenticationFailed("Invalid username/email or password.")

    if user.is_blocked:
        # SRS-15, SRS-22: blocked/inactive accounts cannot log in
        raise PermissionDenied("Your account is blocked or deactivated. Contact an administrator.")

    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "redirect_to": get_dashboard_redirect(user.role),
        "user": user,
    }


def change_user_password(user: User, current_password: str, new_password: str) -> None:
    """
    Verify current password, enforce complexity and difference, and save.
    References: SRS-25..SRS-28, UC-07.
    """
    if not user.check_password(current_password):
        raise ValidationError({"current_password": ["Current password is incorrect."]})

    if current_password == new_password:
        # SRS-27: new password must differ from current
        raise ValidationError(
            {"new_password": ["New password must be different from your current password."]}
        )

    validate_password_complexity(new_password, user=user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])


def create_password_reset_otp(email: str) -> PasswordResetOTP:
    """
    Generate a 15-minute 6-digit OTP and send it to the user's email.
    References: SRS-29, SRS-30, UC-08.
    """
    user = User.objects.filter(email__iexact=email.strip()).first()
    if user is None:
        raise ValidationError({"email": ["No registered account found with this email address."]})

    if user.is_blocked:
        raise PermissionDenied("This account is blocked and cannot reset its password.")

    # Invalidate any older unused OTPs for cleanliness
    PasswordResetOTP.objects.filter(user=user, is_used=False).update(is_used=True)

    otp_code = f"{secrets.randbelow(1000000):06d}"
    otp_record = PasswordResetOTP.objects.create(
        user=user,
        otp_code=otp_code,
        expires_at=timezone.now() + timedelta(minutes=15),
    )

    send_mail(
        subject="EGS Password Reset OTP",
        message=(
            f"Hello {user.full_name or user.username},\n\n"
            f"Your Esport Gaming System (EGS) password reset OTP is: {otp_code}\n"
            f"This code expires in 15 minutes.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
    return otp_record


def reset_password_with_otp(email: str, otp_code: str, new_password: str) -> None:
    """
    Verify email + OTP and set a new validated password.
    References: SRS-31, SRS-32, UC-08.
    """
    user = User.objects.filter(email__iexact=email.strip()).first()
    if user is None:
        raise ValidationError({"email": ["No registered account found with this email address."]})

    # Always check against the newest unused OTP so wrong guesses can be counted.
    otp_record = (
        PasswordResetOTP.objects.filter(user=user, is_used=False)
        .order_by("-created_at")
        .first()
    )

    if otp_record is None or otp_record.expires_at < timezone.now():
        raise ValidationError({"otp_code": ["Invalid or expired OTP code."]})

    if not secrets.compare_digest(otp_record.otp_code, otp_code.strip()):
        # Brute-force protection: burn the OTP after too many wrong guesses.
        otp_record.attempts += 1
        if otp_record.attempts >= MAX_OTP_ATTEMPTS:
            otp_record.is_used = True
        otp_record.save(update_fields=["attempts", "is_used"])
        raise ValidationError({"otp_code": ["Invalid or expired OTP code."]})

    validate_password_complexity(new_password, user=user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])

    otp_record.is_used = True
    otp_record.save(update_fields=["is_used"])


def blacklist_refresh_token(refresh_token: str) -> None:
    """Blacklist a refresh token on logout (SRS-34, UC-09)."""
    try:
        token = RefreshToken(refresh_token)
        token.blacklist()
    except Exception as exc:
        raise ValidationError({"refresh": ["Invalid or expired refresh token."]}) from exc


def block_or_unblock_user(target_user: User, action: str = "block") -> User:
    """
    Block or unblock a user account and revoke active refresh tokens when blocking.
    References: SRS-12..SRS-15, UC-04.
    """
    if action == "unblock":
        target_user.status = User.Status.ACTIVE
        target_user.is_active = True
    else:
        target_user.status = User.Status.BLOCKED
        target_user.is_active = False
        # Revoke any outstanding refresh tokens immediately
        for outstanding in OutstandingToken.objects.filter(user=target_user):
            BlacklistedToken.objects.get_or_create(token=outstanding)

    target_user.save(update_fields=["status", "is_active", "updated_at"])
    return target_user
