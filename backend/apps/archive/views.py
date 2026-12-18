from rest_framework import viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import Award, PastEvent, Placing
from .serializers import AwardSerializer, PastEventListSerializer, PastEventSerializer, PlacingSerializer


class PublicReadStaffWrite(BasePermission):
    """Anyone can read. Admins and organizers can add; only the creator or an admin can change or delete."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        u = request.user
        return bool(u and u.is_authenticated and not u.is_blocked and u.role in ("ADMIN", "ORGANIZER"))

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        event = obj if isinstance(obj, PastEvent) else obj.event
        return request.user.role == "ADMIN" or event.created_by_id == request.user.id


class ArchiveBase(viewsets.ModelViewSet):
    permission_classes = [PublicReadStaffWrite]
    parser_classes = [MultiPartParser, FormParser, JSONParser]


class PastEventViewSet(ArchiveBase):
    def get_queryset(self):
        qs = PastEvent.objects.select_related("created_by").prefetch_related("placings", "awards")
        p = self.request.query_params
        if p.get("game"):
            qs = qs.filter(game__iexact=p["game"])
        if p.get("type") in ("TOURNAMENT", "SCRIM"):
            qs = qs.filter(event_type=p["type"])
        if p.get("search"):
            qs = qs.filter(name__icontains=p["search"])
        return qs

    def get_serializer_class(self):
        return PastEventListSerializer if self.action == "list" else PastEventSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class OwnedChildViewSet(ArchiveBase):
    """Placings and awards: you may only add to events you own (admins: any)."""

    def get_queryset(self):
        qs = self.queryset
        if self.request.query_params.get("event"):
            qs = qs.filter(event_id=self.request.query_params["event"])
        return qs

    def perform_create(self, serializer):
        from rest_framework.exceptions import PermissionDenied
        event = serializer.validated_data["event"]
        if self.request.user.role != "ADMIN" and event.created_by_id != self.request.user.id:
            raise PermissionDenied("You can only add to events you created.")
        serializer.save()


class PlacingViewSet(OwnedChildViewSet):
    queryset = Placing.objects.select_related("event")
    serializer_class = PlacingSerializer


class AwardViewSet(OwnedChildViewSet):
    queryset = Award.objects.select_related("event")
    serializer_class = AwardSerializer
