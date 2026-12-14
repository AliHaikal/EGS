from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def _user_for(token: str):
    from apps.accounts.models import User

    try:
        uid = AccessToken(token)["user_id"]
    except (TokenError, KeyError):
        return AnonymousUser()
    return User.objects.filter(pk=uid, is_active=True).first() or AnonymousUser()


class JWTQueryAuthMiddleware:
    """Reads `?token=<access JWT>` from the WebSocket URL (browsers cannot set headers)."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        token = (parse_qs(scope.get("query_string", b"").decode()).get("token") or [""])[0]
        scope["user"] = await _user_for(token) if token else AnonymousUser()
        return await self.inner(scope, receive, send)
