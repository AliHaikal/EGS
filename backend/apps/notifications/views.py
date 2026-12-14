from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts.permissions import IsAdminRole

from .models import DisputeReport, Notification
from .serializers import DisputeReportSerializer, NotificationSerializer, ReviewSerializer
from .services import notify, notify_admins


class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """The signed-in user's notification centre (SRS-114, SRS-115)."""

    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer

    def get_queryset(self):
        qs = Notification.objects.filter(user=self.request.user)
        if self.request.query_params.get("unread") in ("1", "true", "True"):
            qs = qs.filter(is_read=False)
        return qs

    def list(self, request, *args, **kwargs):
        res = super().list(request, *args, **kwargs)
        res.data["unread_count"] = Notification.objects.filter(user=request.user, is_read=False).count()
        return res

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        n = self.get_object()
        if not n.is_read:
            n.is_read = True
            n.save(update_fields=["is_read"])
        return Response({"message": "Marked as read.", "notification": NotificationSerializer(n).data})

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        count = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({"message": "All notifications marked as read.", "updated": count})


class DisputeReportViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                           viewsets.GenericViewSet):
    """Users report problems; the Admin reviews them (SRS-119, UC-26)."""

    serializer_class = DisputeReportSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        return [IsAdminRole()] if self.action == "partial_update" else [IsAuthenticated()]

    def get_queryset(self):
        qs = DisputeReport.objects.select_related("reporter", "tournament", "flagged_user", "reviewed_by")
        if self.request.user.role != "ADMIN":
            qs = qs.filter(reporter=self.request.user)
        if s := self.request.query_params.get("status"):
            qs = qs.filter(status=s)
        return qs

    def get_throttles(self):
        if self.action == "create":
            self.throttle_scope = "report"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        report = s.save(reporter=request.user)
        notify_admins("ADMIN", f"New {report.get_report_type_display().lower()} report",
                      f"{request.user.username}: {report.description[:120]}", {"report_id": report.pk})
        return Response({"message": "Report sent to the administrators.", "report": self.get_serializer(report).data},
                        status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        report = self.get_object()
        if report.status != DisputeReport.Status.OPEN:
            return Response({"detail": "This report has already been reviewed."}, status=status.HTTP_400_BAD_REQUEST)
        s = ReviewSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        report.status = s.validated_data["status"]
        report.admin_note = s.validated_data.get("admin_note", "")
        report.reviewed_by = request.user
        report.reviewed_at = timezone.now()
        report.save()
        notify(report.reporter, "ADMIN", "Your report was reviewed",
               f"Status: {report.status.title()}." + (f" {report.admin_note}" if report.admin_note else ""),
               {"report_id": report.pk})
        return Response({"message": "Report updated.", "report": self.get_serializer(report).data})
