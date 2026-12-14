from rest_framework.routers import DefaultRouter

from .views import DisputeReportViewSet, NotificationViewSet

router = DefaultRouter()
router.register(r"notifications", NotificationViewSet, basename="notification")
router.register(r"dispute-reports", DisputeReportViewSet, basename="dispute-report")
urlpatterns = router.urls
