from django.db.models import Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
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
        if self.action == "public":
            return [AllowAny()]
        if self.action == "me":
            return [HasPlayerProfile()]
        return [IsAuthenticated()]

    @action(detail=True, methods=["get"])
    def public(self, request, pk=None):
        profile = PlayerProfile.objects.select_related("user").filter(pk=pk, status="ACTIVE").first()
        if profile is None:
            raise NotFound("Player not found.")
        return Response(_public_profile(profile))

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


def _public_profile(profile):
    """Shareable page data. Deliberately has no email, phone or other contact details."""
    from django.db.models import Q
    from apps.leaderboard.models import LeaderboardEntry
    from apps.prizes.models import PrizeAward
    from apps.teams.models import Team

    mine = Q(registration__player=profile) | Q(registration__team__memberships__player=profile)
    entries = (LeaderboardEntry.objects.filter(mine).select_related("tournament", "registration__team").distinct())
    played = {}
    for e in entries:
        played[e.tournament_id] = e
    awards = PrizeAward.objects.filter(
        Q(registration__player=profile) | Q(registration__team__memberships__player=profile)).select_related("tournament").distinct()
    teams = Team.objects.filter(memberships__player=profile, status="ACTIVE")
    recent = sorted(played.values(), key=lambda e: e.tournament.start_date, reverse=True)[:10]
    return {
        "id": profile.pk,
        "display_name": profile.in_game_name or profile.user.username,
        "player_code": profile.player_code,
        "games": profile.preferred_games,
        "teams": [{"id": t.pk, "name": t.name, "game": t.game} for t in teams],
        "tournaments_played": len(played),
        "wins": profile.total_wins,
        "losses": profile.total_losses,
        "podiums": sum(1 for e in played.values() if e.rank and e.rank <= 3),
        "prize_money": sum((a.amount or 0) for a in awards),
        "recent": [{"tournament_id": e.tournament_id, "tournament": e.tournament.name, "game": e.tournament.game,
                    "placement": e.rank, "team": e.registration.team.name if e.registration.team_id else None}
                   for e in recent],
    }
