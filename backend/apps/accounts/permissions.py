from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminRole(BasePermission):
    """Allow access only to authenticated Admins (SRS-01, SRS-12, NFR 3.1)."""

    message = "Admin privileges are required for this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.is_blocked
            and request.user.role == "ADMIN"
        )


class IsOrganizerRole(BasePermission):
    """Allow access only to authenticated Organizers (SRS-36, SRS-74, NFR 3.1)."""

    message = "Organizer privileges are required for this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.is_blocked
            and request.user.role == "ORGANIZER"
        )


class IsPlayerRole(BasePermission):
    """Allow access only to authenticated Players (SRS-52, SRS-62, NFR 3.1)."""

    message = "Player privileges are required for this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.is_blocked
            and request.user.role == "PLAYER"
        )


class IsViewerRole(BasePermission):
    """Allow access only to authenticated Viewers."""

    message = "Viewer role is required for this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.is_blocked
            and request.user.role == "VIEWER"
        )


class IsAdminOrOrganizer(BasePermission):
    """Allow access to Admins or Organizers (SRS-60, UC-02, UC-11)."""

    message = "Admin or Organizer privileges are required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.is_blocked
            and request.user.role in ("ADMIN", "ORGANIZER")
        )


class IsPublicReadOrOrganizerAdmin(BasePermission):
    """
    Allow unauthenticated read-only (GET/HEAD/OPTIONS) access for public pages
    and streams; require Admin or Organizer for writes (UC-21, SRS-101).
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.is_blocked
            and request.user.role in ("ADMIN", "ORGANIZER")
        )
