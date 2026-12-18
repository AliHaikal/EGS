from rest_framework.routers import DefaultRouter

from .views import AwardViewSet, PastEventViewSet, PlacingViewSet

router = DefaultRouter()
router.register("archive/events", PastEventViewSet, basename="archive-event")
router.register("archive/placings", PlacingViewSet, basename="archive-placing")
router.register("archive/awards", AwardViewSet, basename="archive-award")
urlpatterns = router.urls
