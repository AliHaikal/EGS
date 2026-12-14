import logging

from celery import shared_task

from .models import Notification
from .services import MAX_RETRIES, push

logger = logging.getLogger("egs.notifications")


@shared_task(bind=True, max_retries=MAX_RETRIES)
def retry_notification(self, notification_id: int):
    """Retry a failed WebSocket push with exponential back-off (UC-24 exception flow)."""
    n = Notification.objects.filter(pk=notification_id).first()
    if n is None or n.delivery_status == Notification.Delivery.DELIVERED:
        return
    n.retry_count += 1
    try:
        push(n)
    except Exception as exc:
        n.delivery_status = Notification.Delivery.FAILED
        n.save(update_fields=["retry_count", "delivery_status"])
        if self.request.retries >= MAX_RETRIES:
            logger.error("notification %s gave up after %s retries", n.pk, MAX_RETRIES)
            return
        raise self.retry(exc=exc, countdown=5 * 2 ** (self.request.retries + 1))
    n.delivery_status = Notification.Delivery.DELIVERED
    n.save(update_fields=["retry_count", "delivery_status"])
