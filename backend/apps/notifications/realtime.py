"""Small helpers for pushing events through the Channels layer (SRS-88, SRS-100)."""
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction

logger = logging.getLogger("egs.realtime")


def group_send(group: str, message: dict) -> None:
    """Send to a Channels group. Raises if the layer is missing or unreachable."""
    layer = get_channel_layer()
    if layer is None:
        raise RuntimeError("No channel layer configured.")
    async_to_sync(layer.group_send)(group, message)


def broadcast_tournament(tournament_id: int, scope: list[str], data: dict | None = None) -> None:
    """Tell everyone watching a tournament page what to refetch, once the DB transaction commits."""
    payload = {"type": "tournament.event", "event": "updated", "tournament": tournament_id,
               "scope": scope, "data": data or {}}

    def _send():
        try:
            group_send(f"tournament_{tournament_id}", payload)
        except Exception:  # live updates are best-effort; the page also polls as a fallback
            logger.warning("tournament broadcast failed", exc_info=True)

    transaction.on_commit(_send)
