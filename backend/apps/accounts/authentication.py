from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed


class ActiveUserJWTAuthentication(JWTAuthentication):
    """
    Custom JWT authentication that rejects blocked or inactive users on every
    request, even if they still hold an unexpired access token.
    References: SRS-15, SRS-22.
    """

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if getattr(user, "is_blocked", False):
            raise AuthenticationFailed(
                "This account has been blocked or deactivated.",
                code="user_blocked",
            )
        return user
