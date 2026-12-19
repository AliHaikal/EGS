import json

from django.db import transaction
from rest_framework import serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import Award, PastEvent, Placing
from .serializers import AwardSerializer, PastEventListSerializer, PastEventSerializer, PlacingSerializer


class PublicReadStaffWrite(BasePermission):
    """Anyone can read. Admins and organizers can add; only the creator or an admin can change or delete."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        u = request.user
        return bool(u and u.is_authenticated and not u.is_blocked and u.role in ("ADMIN", "ORGANIZER"))

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        event = obj if isinstance(obj, PastEvent) else obj.event
        return request.user.role == "ADMIN" or event.created_by_id == request.user.id


class ArchiveBase(viewsets.ModelViewSet):
    permission_classes = [PublicReadStaffWrite]
    parser_classes = [MultiPartParser, FormParser, JSONParser]


class PastEventViewSet(ArchiveBase):
    def get_queryset(self):
        qs = PastEvent.objects.select_related("created_by").prefetch_related("placings", "awards")
        p = self.request.query_params
        if p.get("game"):
            qs = qs.filter(game__iexact=p["game"])
        if p.get("type") in ("TOURNAMENT", "SCRIM"):
            qs = qs.filter(event_type=p["type"])
        if p.get("search"):
            qs = qs.filter(name__icontains=p["search"])
        return qs

    def get_serializer_class(self):
        return PastEventListSerializer if self.action == "list" else PastEventSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class OwnedChildViewSet(ArchiveBase):
    """Placings and awards: you may only add to events you own (admins: any)."""

    def get_queryset(self):
        qs = self.queryset
        if self.request.query_params.get("event"):
            qs = qs.filter(event_id=self.request.query_params["event"])
        return qs

    def perform_create(self, serializer):
        from rest_framework.exceptions import PermissionDenied
        event = serializer.validated_data["event"]
        if self.request.user.role != "ADMIN" and event.created_by_id != self.request.user.id:
            raise PermissionDenied("You can only add to events you created.")
        serializer.save()


class PlacingViewSet(OwnedChildViewSet):
    queryset = Placing.objects.select_related("event")
    serializer_class = PlacingSerializer


class AwardViewSet(OwnedChildViewSet):
    queryset = Award.objects.select_related("event")
    serializer_class = AwardSerializer


class ReadPosterView(APIView):
    """Upload 1-6 poster pictures; get back a draft to review. Nothing is saved."""
    permission_classes = [PublicReadStaffWrite]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        from . import reader
        files = request.FILES.getlist("images")
        if not 1 <= len(files) <= 6:
            raise serializers.ValidationError({"images": "Upload between 1 and 6 pictures."})
        images = []
        for f in files:
            if f.size > 5 * 1024 * 1024:
                raise serializers.ValidationError({"images": f"{f.name} is larger than 5 MB."})
            if f.content_type not in ("image/jpeg", "image/png", "image/webp"):
                raise serializers.ValidationError({"images": f"{f.name}: use a JPG, PNG or WebP picture."})
            images.append((f.read(), f.content_type))
        try:
            return Response(reader.read_posters(images))
        except reader.ReaderError as e:
            return Response({"detail": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception:  # network problems, timeouts
            return Response({"detail": "Could not reach the reading service. Check your internet and try again."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)


class SaveDraftView(APIView):
    """Save a reviewed draft (event + placings + awards, optional cover picture) in one step."""
    permission_classes = [PublicReadStaffWrite]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        try:
            data = json.loads(request.data.get("data") or "{}")
        except ValueError:
            raise serializers.ValidationError({"data": "Invalid draft."})
        ctx = {"request": request}
        with transaction.atomic():
            es = PastEventSerializer(data={**(data.get("event") or {}), **({"image": request.FILES["image"]} if request.FILES.get("image") else {})}, context=ctx)
            es.is_valid(raise_exception=True)
            ev = es.save(created_by=request.user)
            for key, ser in (("placings", PlacingSerializer), ("awards", AwardSerializer)):
                for i, row in enumerate(data.get(key) or []):
                    s = ser(data={**row, "event": ev.id}, context=ctx)
                    if not s.is_valid():
                        raise serializers.ValidationError({key: f"Row {i + 1}: {s.errors}"})
                    s.save()
        ev.refresh_from_db()
        return Response(PastEventSerializer(ev, context=ctx).data, status=status.HTTP_201_CREATED)
