from django.db.models import Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrOrganizer
from apps.teams.models import TeamMembership

from .filters import PlayerFilter
from .models import PlayerProfile
from .permissions import HasPlayerProfile
from .serializers import (
    PlayerDetailSerializer, PlayerProfileSerializer, PlayerRegisterSerializer, PlayerUpdateSerializer,
)


class PlayerViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet
):
    """
    /api/players/        GET (Admin/Organizer list+filters) | POST (register a player)
    /api/players/me/     GET / PATCH own profile
    /api/players/{id}/   GET any profile (authenticated)
    References: SRS-52..SRS-61, UC-12.
    """

    queryset = PlayerProfile.objects.select_related("user").prefetch_related(
        Prefetch("team_memberships", queryset=TeamMembership.objects.select_related("team").filter(team__status="ACTIVE"),
                 to_attr="active_memberships"))
    serializer_class = PlayerProfileSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = PlayerFilter
    search_fields = ["player_code", "in_game_name", "user__username", "user__full_name"]
    ordering_fields = ["global_rank", "global_points", "total_wins", "created_at"]

    def get_permissions(self):
        if self.action in ("list", "create"):
            return [IsAdminOrOrganizer()]
        if self.action == "me":
            return [HasPlayerProfile()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        return PlayerDetailSerializer if self.action == "retrieve" else PlayerProfileSerializer

    def create(self, request, *args, **kwargs):
        serializer = PlayerRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = serializer.save()
        return Response(
            {"message": "Player registered successfully.", "player": PlayerProfileSerializer(profile, context={"request": request}).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get", "patch"], url_path="me")
    def me(self, request):
        try:
            profile = request.user.player_profile
        except PlayerProfile.DoesNotExist:
            raise NotFound("No player profile exists for this account.")
        if request.method == "PATCH":
            serializer = PlayerUpdateSerializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            profile.refresh_from_db()
            return Response(
                {"message": "Profile updated successfully.", "player": PlayerDetailSerializer(profile, context={"request": request}).data}
            )
        return Response(PlayerDetailSerializer(profile, context={"request": request}).data)
