from django.conf import settings
from django_filters import rest_framework as filters
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrOrganizer
from apps.notifications.realtime import broadcast_tournament
from apps.tournaments.services import require_owner_or_admin

from . import providers, services
from .models import StreamLink
from .serializers import StreamLinkSerializer


class StreamFilter(filters.FilterSet):
    live = filters.BooleanFilter(field_name="is_live")

    class Meta:
        model = StreamLink
        fields = ["tournament", "match", "platform", "live"]


class StreamViewSet(viewsets.ModelViewSet):
    """Public list/detail (SRS-101, SRS-102); organizer/admin manage links (SRS-94, SRS-104)."""

    queryset = StreamLink.objects.select_related("tournament", "match")
    serializer_class = StreamLinkSerializer
    filterset_class = StreamFilter
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        return [AllowAny()] if self.action in ("list", "retrieve") else [IsAdminOrOrganizer()]

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        require_owner_or_admin(s.validated_data["tournament"], request.user)
        link = s.save(created_by=request.user)
        services.refresh(link)
        broadcast_tournament(link.tournament_id, ["streams"])
        return Response({"message": "Stream linked.", "stream": self.get_serializer(link).data},
                        status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        link = self.get_object()
        require_owner_or_admin(link.tournament, request.user)
        s = self.get_serializer(link, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        link = s.save()
        services.refresh(link)
        broadcast_tournament(link.tournament_id, ["streams"])
        return Response({"message": "Stream updated.", "stream": self.get_serializer(link).data})

    def destroy(self, request, *args, **kwargs):
        link = self.get_object()
        require_owner_or_admin(link.tournament, request.user)
        tid = link.tournament_id
        link.delete()
        broadcast_tournament(tid, ["streams"])
        return Response({"message": "Stream removed."})

    @action(detail=True, methods=["post"])
    def refresh(self, request, pk=None):
        link = self.get_object()
        require_owner_or_admin(link.tournament, request.user)
        if not providers.api_configured(link.platform):
            raise ValidationError({"detail": "No API key is set for this platform; use the manual LIVE switch."})
        link = services.refresh(link)
        return Response({"message": "Live status checked.", "stream": self.get_serializer(link).data})

    @action(detail=True, methods=["post"], url_path="toggle-mock-live")
    def toggle_mock_live(self, request, pk=None):
        """Demo helper while no YouTube/Twitch keys are configured."""
        link = self.get_object()
        require_owner_or_admin(link.tournament, request.user)
        if not settings.STREAMING_ALLOW_MOCK or providers.api_configured(link.platform):
            raise ValidationError({"detail": "Manual LIVE switching is disabled for this stream."})
        live = (not link.is_live) if "is_live" not in request.data else bool(request.data.get("is_live"))
        viewers = int(request.data.get("viewer_count", 120 if live else 0) or 0)
        link = services.set_live(link, live, max(viewers, 0))
        return Response({"message": "Stream is now LIVE." if live else "Stream is offline.",
                         "stream": self.get_serializer(link).data})
