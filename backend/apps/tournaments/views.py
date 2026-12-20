from django.db.models import Count
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrOrganizer
from apps.players.permissions import HasPlayerProfile

from . import services
from .filters import TournamentFilter
from .models import Tournament
from .serializers import RegistrationSerializer, TournamentSerializer, WaitlistSerializer


class TournamentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                        mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """
    Public read access (SRS-41, SRS-49, SRS-51); Organizer/Admin manage.
    References: SRS-36..SRS-51, UC-10, UC-11.
    """

    serializer_class = TournamentSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = TournamentFilter
    search_fields = ["name", "game", "description"]
    ordering_fields = ["start_date", "created_at", "prize_pool", "name"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        # Fresh query on every request so lists always reflect the database (SRS-51).
        return (
            Tournament.objects.select_related("organizer").annotate(registered_total=Count("registrations", distinct=True), waitlist_total=Count("waitlist", distinct=True))
            .order_by("-created_at", "-id")
        )

    def get_permissions(self):
        if self.action in ("list", "retrieve", "registrations") or (self.action == "waitlist" and self.request.method == "GET"):
            return [AllowAny()]
        if self.action in ("create", "partial_update", "cancel", "close_checkin", "duplicate"):
            return [IsAdminOrOrganizer()]
        if self.action in ("register", "waitlist", "withdraw", "check_in"):
            return [HasPlayerProfile()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        t = s.save(organizer=request.user)
        return Response({"message": "Tournament created successfully.",
                         "tournament": self.get_serializer(t).data}, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        t = self.get_object()
        services.require_owner_or_admin(t, request.user)
        old = (t.start_date, t.registration_deadline)
        s = self.get_serializer(t, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        t = self.get_queryset().get(pk=t.pk)
        services.notify_rescheduled(t, *old)
        return Response({"message": "Tournament updated successfully.",
                         "tournament": self.get_serializer(t).data})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        t = services.cancel_tournament(
            self.get_object(), request.user, confirmed=bool(request.data.get("confirm"))
        )
        return Response({"message": "Tournament cancelled and participants notified.",
                         "tournament": self.get_serializer(self.get_queryset().get(pk=t.pk)).data})

    @action(detail=True, methods=["post"])
    def register(self, request, pk=None):
        services.register_participant(int(pk), request.user, team_id=request.data.get("team_id"))
        t = self.get_queryset().get(pk=pk)
        return Response({"message": "Registration successful.",
                         "tournament": self.get_serializer(t).data}, status=status.HTTP_201_CREATED)

    def _done(self, pk, message, code=status.HTTP_200_OK):
        t = self.get_queryset().get(pk=pk)
        return Response({"message": message, "tournament": self.get_serializer(t).data}, status=code)

    @action(detail=True, methods=["get", "post", "delete"])
    def waitlist(self, request, pk=None):
        if request.method == "GET":
            rows = self.get_object().waitlist.select_related("team", "player__user")
            return Response(WaitlistSerializer(rows, many=True).data)
        team_id = request.data.get("team_id") or request.query_params.get("team_id")
        if request.method == "POST":
            services.join_waitlist(int(pk), request.user, team_id=team_id)
            return self._done(pk, "You are on the waitlist.", status.HTTP_201_CREATED)
        services.leave_waitlist(int(pk), request.user, team_id=team_id)
        return self._done(pk, "You left the waitlist.")

    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        services.withdraw(int(pk), request.user, team_id=request.data.get("team_id"))
        return self._done(pk, "You withdrew from the tournament.")

    @action(detail=True, methods=["post"], url_path="check-in")
    def check_in(self, request, pk=None):
        services.check_in(int(pk), request.user, team_id=request.data.get("team_id"))
        return self._done(pk, "You are checked in.")

    @action(detail=True, methods=["post"], url_path="close-checkin")
    def close_checkin(self, request, pk=None):
        removed, promoted = services.close_checkin(int(pk), request.user)
        return Response({"message": f"Check-in closed. {removed} removed, {promoted} moved up from the waitlist.",
                         "removed": removed, "promoted": promoted,
                         "tournament": self.get_serializer(self.get_queryset().get(pk=pk)).data})

    @action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        copy = services.duplicate_tournament(self.get_object(), request.user)
        return Response(self.get_serializer(self.get_queryset().get(pk=copy.pk)).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def registrations(self, request, pk=None):
        regs = self.get_object().registrations.select_related("team", "player__user")
        return Response(RegistrationSerializer(regs, many=True).data)
