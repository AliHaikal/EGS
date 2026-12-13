from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tournaments.models import Tournament

from . import services


class LeaderboardView(APIView):
    """
    Public leaderboards (SRS-88..SRS-91, UC-18).
    ?type=team|player  &tournament=<id>  &game=<name>  &period=7d|30d|all
    """

    permission_classes = [AllowAny]

    def get(self, request):
        kind = request.query_params.get("type", "team")
        if kind not in ("team", "player"):
            raise ValidationError({"type": ["Use 'team' or 'player'."]})
        period = request.query_params.get("period", "all")
        if period not in services.PERIODS:
            raise ValidationError({"period": ["Use 7d, 30d or all."]})
        tournament = None
        if request.query_params.get("tournament"):
            try:
                tournament = Tournament.objects.get(pk=int(request.query_params["tournament"]))
            except (ValueError, Tournament.DoesNotExist):
                raise ValidationError({"tournament": ["Tournament not found."]})
        scope, rows = services.leaderboard_rows(
            kind, tournament=tournament, game=request.query_params.get("game"), period=period
        )
        return Response({
            "type": kind, "scope": scope, "pending": len(rows) == 0,  # UC-18: "Standings Pending"
            "tournament": tournament.pk if tournament else None, "results": rows,
        })
