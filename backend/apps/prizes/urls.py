from django.urls import path

from .views import PrizeRulesView, PrizesView

urlpatterns = [
    path("tournaments/<int:pk>/prizes/", PrizesView.as_view(), name="tournament-prizes"),
    path("tournaments/<int:pk>/prize-rules/", PrizeRulesView.as_view(), name="tournament-prize-rules"),
]
