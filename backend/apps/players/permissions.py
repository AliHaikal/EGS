from rest_framework.permissions import BasePermission


class HasPlayerProfile(BasePermission):
    """Authenticated PLAYER accounts only (they own a profile)."""

    message = "A player account is required for this action."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.role == "PLAYER")
