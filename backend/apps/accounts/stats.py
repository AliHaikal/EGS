"""Admin overview numbers for the dashboard (SRS-16 module overview, NFR 3.4)."""
from datetime import timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminRole
from apps.matches.models import Match
from apps.notifications.models import DisputeReport
from apps.players.models import PlayerProfile
from apps.streaming.models import StreamLink
from apps.teams.models import Team
from apps.tournaments.models import Tournament, TournamentRegistration


def counts_by(qs, field, choices):
    found = dict(qs.values_list(field).annotate(n=Count("pk")).order_by())
    return {key: found.get(key, 0) for key, _ in choices}


class AdminStatsView(APIView):
    """GET /api/admin/stats/ - totals, breakdowns and a 14-day signup series (Admin only)."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        now = timezone.now()
        today = timezone.localdate()
        since_day = today - timedelta(days=13)
        signups = dict(
            User.objects.filter(date_joined__date__gte=since_day)
            .annotate(d=TruncDate("date_joined")).values_list("d").annotate(n=Count("pk")).order_by()
        )
        series = [{"date": (since_day + timedelta(days=i)).isoformat(),
                   "count": signups.get(since_day + timedelta(days=i), 0)} for i in range(14)]
        live_t = Tournament.objects.exclude(status="CANCELLED")
        return Response({
            "generated_at": now.isoformat(),
            "users": {
                "total": User.objects.count(),
                "blocked": User.objects.filter(status="BLOCKED").count(),
                "new_7d": User.objects.filter(date_joined__gte=now - timedelta(days=7)).count(),
                "by_role": counts_by(User.objects, "role", User.Role.choices),
            },
            "players": PlayerProfile.objects.count(),
            "teams": Team.objects.count(),
            "tournaments": {
                "total": Tournament.objects.count(),
                "by_status": counts_by(Tournament.objects, "status", Tournament.Status.choices),
                "by_game": dict(Tournament.objects.values_list("game").annotate(n=Count("pk")).order_by("-n")[:6]),
                "prize_pool_total": live_t.aggregate(s=Sum("prize_pool"))["s"] or 0,
                "registrations": TournamentRegistration.objects.count(),
            },
            "matches": {
                "total": Match.objects.count(),
                "live": Match.objects.filter(status="LIVE").count(),
                "completed": Match.objects.filter(status="COMPLETED").count(),
            },
            "streams_live": StreamLink.objects.filter(is_live=True).count(),
            "reports_open": DisputeReport.objects.filter(status="OPEN").count(),
            "signups_14d": series,
            "recent_users": list(User.objects.order_by("-date_joined").values("id", "username", "role", "date_joined")[:5]),
            "recent_tournaments": list(Tournament.objects.order_by("-created_at").values("id", "name", "status", "game")[:5]),
        })
