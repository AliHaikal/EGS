from itertools import groupby

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrOrganizer
from apps.tournaments.models import Tournament

from . import services
from .filters import MatchFilter
from .models import Match
from .serializers import MatchSerializer, ResultSerializer, ScheduleSerializer

MATCH_QS = Match.objects.select_related(
    "tournament", "winner",
    "participant_a__team", "participant_a__player__user",
    "participant_b__team", "participant_b__player__user",
)


class MatchViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public match list/detail (SRS-85). Organizer/Admin schedule, start and submit results.
    """

    queryset = MATCH_QS.order_by("tournament", "bracket_type", "round_number", "match_number")
    serializer_class = MatchSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = MatchFilter

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAdminOrOrganizer()]

    @action(detail=True, methods=["patch"])
    def schedule(self, request, pk=None):
        s = ScheduleSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        m = services.schedule_match(self.get_object(), request.user, **s.validated_data)
        return Response({"message": "Match scheduled and participants notified.",
                         "match": MatchSerializer(m).data})

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        m = services.start_match(self.get_object(), request.user)
        return Response({"message": "Match is now live.", "match": MatchSerializer(m).data})

    @action(detail=True, methods=["post"], url_path="submit-result")
    def submit_result(self, request, pk=None):
        self.get_object()  # 404 early
        s = ResultSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        services.submit_result(int(pk), request.user, d["winner"], d.get("score_a"), d.get("score_b"))
        m = MATCH_QS.get(pk=pk)
        return Response({"message": "Result recorded. The bracket and standings are updated.",
                         "match": MatchSerializer(m).data})


class GenerateBracketView(APIView):
    """UC-15: Organizer/Admin builds the bracket (SRS-74)."""

    permission_classes = [IsAdminOrOrganizer]

    def post(self, request, pk):
        if not Tournament.objects.filter(pk=pk).exists():
            raise NotFound("Tournament not found.")
        services.generate_bracket(pk, request.user, force=bool(request.data.get("force")))
        return Response({"message": "Bracket generated.", **bracket_payload(pk)}, status=status.HTTP_201_CREATED)


class BracketView(APIView):
    """Public bracket tree/grid data (SRS-77)."""

    permission_classes = [AllowAny]

    def get(self, request, pk):
        if not Tournament.objects.filter(pk=pk).exists():
            raise NotFound("Tournament not found.")
        return Response(bracket_payload(pk))


def bracket_payload(tournament_id):
    t = Tournament.objects.get(pk=tournament_id)
    matches = list(MATCH_QS.filter(tournament=t).order_by("bracket_type", "round_number", "match_number"))

    def rounds(kind):
        sel = [m for m in matches if m.bracket_type == kind]
        return [
            {"round": r, "matches": MatchSerializer(list(ms), many=True).data}
            for r, ms in groupby(sel, key=lambda m: m.round_number)
        ]

    return {
        "tournament": t.pk, "format": t.format, "status": t.status, "generated": bool(matches),
        "winners": rounds("WINNERS"), "losers": rounds("LOSERS"),
        "grand_final": rounds("GRAND_FINAL"), "round_robin": rounds("ROUND_ROBIN"),
    }
