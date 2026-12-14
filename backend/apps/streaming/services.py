"""Stream links, live status and alerts (SRS-94..SRS-104, SRS-118)."""
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.notifications.realtime import broadcast_tournament
from apps.notifications.services import notify_many
from apps.tournaments.services import participant_users

from . import providers
from .models import StreamLink
from .urlparse import UnsupportedStream, parse_stream_url


def parse_or_error(url: str):
    try:
        return parse_stream_url(url)
    except UnsupportedStream as exc:
        raise ValidationError({"url": [str(exc)]})


def check_target(tournament, match):
    if tournament.status in ("COMPLETED", "CANCELLED"):
        raise ValidationError({"detail": "Streams can only be changed for upcoming or ongoing tournaments."})
    if match is not None and match.tournament_id != tournament.pk:
        raise ValidationError({"match": ["This match does not belong to the tournament."]})


@transaction.atomic
def set_live(link: StreamLink, is_live: bool, viewers: int = 0) -> StreamLink:
    """Store the live state; on a change push it to open pages and alert participants (SRS-99, SRS-100, SRS-118)."""
    was_live = link.is_live
    link.is_live = is_live
    link.viewer_count = viewers if is_live else 0
    link.last_checked_at = timezone.now()
    link.save(update_fields=["is_live", "viewer_count", "last_checked_at"])
    if was_live != is_live or is_live:
        broadcast_tournament(link.tournament_id, ["streams"], {"stream": link.pk, "is_live": is_live})
    if is_live and not was_live:
        who = link.streamer_name or link.get_platform_display()
        notify_many(participant_users(link.tournament), "STREAM", "Stream is live",
                    f"{who} is live for {link.tournament.name}.",
                    {"tournament_id": link.tournament_id, "stream_id": link.pk})
    return link


def refresh(link: StreamLink) -> StreamLink:
    """Ask the real API (if configured); otherwise leave the manual state alone."""
    result = providers.check(link)
    if result is None:
        return link
    return set_live(link, *result)


def refresh_active() -> int:
    """Celery beat entry: re-check streams of unfinished tournaments."""
    n = 0
    for link in StreamLink.objects.filter(tournament__status__in=["UPCOMING", "ONGOING"]).select_related("tournament"):
        if providers.api_configured(link.platform):
            refresh(link)
            n += 1
    return n
