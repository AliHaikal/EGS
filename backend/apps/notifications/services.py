"""
Notification hook used by every module (SRS-113..SRS-120).

`notify()` stores a row, then pushes it over WebSockets after the transaction
commits. If the push fails the row is marked FAILED and a Celery task retries
it with exponential back-off (max 3 retries).
"""
import logging

from django.db import transaction

from .models import Notification
from .realtime import group_send

logger = logging.getLogger("egs.notifications")

MAX_RETRIES = 3


def payload_for(n: Notification) -> dict:
    return {
        "id": n.pk, "category": n.category, "title": n.title, "message": n.message,
        "metadata": n.metadata, "is_read": n.is_read, "created_at": n.created_at.isoformat(),
    }


def push(n: Notification) -> None:
    """Send one stored notification to its user's socket group (raises on failure)."""
    group_send(f"user_{n.user_id}", {"type": "notify", "payload": payload_for(n)})


def deliver(notification_id: int) -> None:
    n = Notification.objects.filter(pk=notification_id).first()
    if n is None:
        return
    try:
        push(n)
    except Exception:
        logger.warning("notification %s delivery failed", n.pk, exc_info=True)
        Notification.objects.filter(pk=n.pk).update(delivery_status=Notification.Delivery.FAILED)
        _schedule_retry(n.pk, 0)
        return
    Notification.objects.filter(pk=n.pk).update(delivery_status=Notification.Delivery.DELIVERED)


def _schedule_retry(notification_id: int, retries_done: int) -> None:
    try:
        from .tasks import retry_notification

        retry_notification.apply_async(args=[notification_id], countdown=5 * 2 ** retries_done)
    except Exception:  # broker down: the row stays FAILED and the inbox still shows it
        logger.warning("could not schedule retry for notification %s", notification_id, exc_info=True)


def notify(user, category: str, title: str, message: str, metadata: dict | None = None) -> Notification:
    """Store a notification for one user and push it when the transaction commits."""
    n = Notification.objects.create(user=user, category=category, title=title[:140], message=message,
                                    metadata=metadata or {})
    transaction.on_commit(lambda: deliver(n.pk))
    return n


def notify_many(users, category: str, title: str, message: str, metadata: dict | None = None) -> None:
    """Notify several users; duplicates are ignored."""
    seen = set()
    for user in users:
        if user.pk in seen:
            continue
        seen.add(user.pk)
        notify(user, category, title, message, metadata)


def notify_admins(category: str, title: str, message: str, metadata: dict | None = None, exclude=None) -> None:
    from apps.accounts.models import User

    admins = User.objects.filter(role="ADMIN", is_active=True)
    if exclude is not None:
        admins = admins.exclude(pk=getattr(exclude, "pk", exclude))
    notify_many(list(admins), category, title, message, metadata)
