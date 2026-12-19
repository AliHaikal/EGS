from django.urls import path

from .views import RoyaleFinalTableView, RoyaleFinishView, RoyaleGameDetailView, RoyaleGamesView, RoyaleStartView, RoyaleView

urlpatterns = [
    path("tournaments/<int:pk>/royale/final-table/", RoyaleFinalTableView.as_view(), name="royale-final-table"),
    path("tournaments/<int:pk>/royale/", RoyaleView.as_view(), name="royale"),
    path("tournaments/<int:pk>/royale/start/", RoyaleStartView.as_view(), name="royale-start"),
    path("tournaments/<int:pk>/royale/games/", RoyaleGamesView.as_view(), name="royale-games"),
    path("tournaments/<int:pk>/royale/games/<int:number>/", RoyaleGameDetailView.as_view(), name="royale-game"),
    path("tournaments/<int:pk>/royale/finish/", RoyaleFinishView.as_view(), name="royale-finish"),
]
