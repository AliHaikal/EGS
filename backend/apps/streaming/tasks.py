from celery import shared_task

from . import services


@shared_task
def refresh_streams():
    """Poll YouTube/Twitch for live status (no-op in mock mode)."""
    return services.refresh_active()
