from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from apps.accounts.stats import AdminStatsView
from django.urls import include, path


def health_check(request):
    """Simple health probe endpoint for Docker and readiness checks."""
    return JsonResponse({"status": "ok", "service": "egs-backend"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/admin/stats/", AdminStatsView.as_view(), name="admin-stats"),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.players.urls")),
    path("api/", include("apps.teams.urls")),
    path("api/", include("apps.matches.urls")),
    path("api/", include("apps.leaderboard.urls")),
    path("api/", include("apps.prizes.urls")),
    path("api/", include("apps.notifications.urls")),
    path("api/", include("apps.streaming.urls")),
    path("api/", include("apps.tournaments.urls")),
    path("api/", include("apps.archive.urls")),
    path("api/", include("apps.royale.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
