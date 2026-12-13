"""
Notification hook used by every module (SRS-113, SRS-48, SRS-73, SRS-79).

Phase 3 stub: it only logs. Phase 5 replaces the body with a DB-backed
Notification row + WebSocket push + Celery retry, so callers never change.
"""
import logging

logger = logging.getLogger("egs.notifications")


def notify(user, category: str, title: str, message: str, metadata: dict | None = None) -> None:
    """Queue an in-app notification for one user."""
    logger.info("notify user=%s category=%s title=%s", getattr(user, "pk", user), category, title)


def notify_many(users, category: str, title: str, message: str, metadata: dict | None = None) -> None:
    """Notify several users; duplicates are ignored."""
    seen = set()
    for user in users:
        if user.pk in seen:
            continue
        seen.add(user.pk)
        notify(user, category, title, message, metadata)
