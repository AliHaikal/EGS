from rest_framework.routers import DefaultRouter

from django.urls import path

from .views import AwardViewSet, PastEventViewSet, PlacingViewSet, ReadPosterView, SaveDraftView

router = DefaultRouter()
router.register("archive/events", PastEventViewSet, basename="archive-event")
router.register("archive/placings", PlacingViewSet, basename="archive-placing")
router.register("archive/awards", AwardViewSet, basename="archive-award")
urlpatterns = [
    path("archive/read-poster/", ReadPosterView.as_view(), name="archive-read-poster"),
    path("archive/save-draft/", SaveDraftView.as_view(), name="archive-save-draft"),
    *router.urls,
]
