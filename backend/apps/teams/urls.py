from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import MyInvitationsView, RespondInvitationView, TeamViewSet

router = DefaultRouter()
router.register(r"teams", TeamViewSet, basename="team")

urlpatterns = [
    # Must come before the router so "invitations" is not read as a team id.
    path("teams/invitations/mine/", MyInvitationsView.as_view(), name="my-invitations"),
    path("teams/invitations/<int:pk>/respond/", RespondInvitationView.as_view(), name="invitation-respond"),
    *router.urls,
]
