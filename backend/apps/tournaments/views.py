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
from .serializers import RegistrationSerializer, TournamentSerializer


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
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        # Fresh query on every request so lists always reflect the database (SRS-51).
        return (
            Tournament.objects.select_related("organizer").annotate(registered_total=Count("registrations"))
            .order_by("-created_at", "-id")
        )

    def get_permissions(self):
        if self.action in ("list", "retrieve", "registrations"):
            return [AllowAny()]
        if self.action in ("create", "partial_update", "cancel"):
            return [IsAdminOrOrganizer()]
        if self.action == "register":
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

    @action(detail=True, methods=["get"])
    def registrations(self, request, pk=None):
        regs = self.get_object().registrations.select_related("team", "player__user")
        return Response(RegistrationSerializer(regs, many=True).data)
