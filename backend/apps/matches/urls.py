from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import BracketView, GenerateBracketView, MatchViewSet

router = DefaultRouter()
router.register(r"matches", MatchViewSet, basename="match")

urlpatterns = [
    path("tournaments/<int:pk>/generate-bracket/", GenerateBracketView.as_view(), name="generate-bracket"),
    path("tournaments/<int:pk>/bracket/", BracketView.as_view(), name="bracket"),
    *router.urls,
]
