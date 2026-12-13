from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrOrganizer
from apps.matches.services import display_name
from apps.tournaments.models import Tournament

from . import services


def _payload(t):
    awards = [{"placement": a.placement, "name": display_name(a.registration), "amount": a.amount}
              for a in t.prize_awards.select_related("registration__team", "registration__player__user")]
    return {
        "tournament": t.pk, "status": t.status, "prize_pool": t.prize_pool,
        "rules": services.breakdown(t), "awards": awards,
    }


class PrizesView(APIView):
    """Public prize breakdown and awards (SRS-109, SRS-111)."""

    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            t = Tournament.objects.get(pk=pk)
        except Tournament.DoesNotExist:
            raise NotFound("Tournament not found.")
        return Response(_payload(t))


class PrizeRulesView(APIView):
    """Organizer/Admin sets the distribution (SRS-106, SRS-107)."""

    permission_classes = [IsAdminOrOrganizer]

    def put(self, request, pk):
        try:
            t = Tournament.objects.get(pk=pk)
        except Tournament.DoesNotExist:
            raise NotFound("Tournament not found.")
        services.set_rules(t, request.user, request.data.get("rules"))
        return Response({"message": "Prize distribution saved.", **_payload(t)})
