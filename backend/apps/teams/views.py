from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.players.permissions import HasPlayerProfile

from . import services
from .models import Team, TeamInvitation
from .serializers import (
    InvitationSerializer, InviteSerializer, RespondSerializer,
    TeamCreateSerializer, TeamSerializer,
)


class TeamViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                  viewsets.GenericViewSet):
    """
    Public read access (viewers included, SRS-70); players create; captains manage.
    References: SRS-62..SRS-73, UC-13, UC-14.
    """

    queryset = Team.objects.select_related("captain__user").prefetch_related(
        "memberships__player__user"
    )
    serializer_class = TeamSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["game", "status"]
    search_fields = ["name", "game"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        if self.action == "create":
            return [HasPlayerProfile()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        s = TeamCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        team = services.create_team(request.user.player_profile, **s.validated_data)
        return Response(
            {"message": "Team created. You are the captain.", "team": TeamSerializer(team).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def invite(self, request, pk=None):
        s = InviteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        invite = services.invite_player(self.get_object(), request.user, s.validated_data["username"])
        return Response(
            {"message": "Invitation sent.", "invitation": InvitationSerializer(invite).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def disband(self, request, pk=None):
        team = services.disband_team(self.get_object(), request.user)
        return Response({"message": "Team disbanded.", "team": TeamSerializer(team).data})

    @action(detail=True, methods=["delete"], url_path=r"members/(?P<player_id>\d+)")
    def remove_member(self, request, pk=None, player_id=None):
        services.remove_member(self.get_object(), request.user, int(player_id))
        return Response({"message": "Member removed."})


class MyInvitationsView(APIView):
    """Pending invitations addressed to the current player."""

    permission_classes = [HasPlayerProfile]

    def get(self, request):
        qs = TeamInvitation.objects.select_related("team", "invited_by__user", "invited_player__user").filter(
            invited_player=request.user.player_profile, status=TeamInvitation.Status.PENDING,
            team__status=Team.Status.ACTIVE,
        )
        return Response(InvitationSerializer(qs, many=True).data)


class RespondInvitationView(APIView):
    permission_classes = [HasPlayerProfile]

    def post(self, request, pk):
        invitation = TeamInvitation.objects.select_related("team", "invited_player__user").filter(pk=pk).first()
        if invitation is None or invitation.invited_player.user_id != request.user.pk:
            raise PermissionDenied("This invitation is not addressed to you.")
        s = RespondSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        accept = s.validated_data["action"] == "accept"
        invitation = services.respond_to_invitation(invitation, request.user, accept)
        return Response({
            "message": "Invitation accepted. You joined the team." if accept else "Invitation declined.",
            "invitation": InvitationSerializer(invitation).data,
        })
