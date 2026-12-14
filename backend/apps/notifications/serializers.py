from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import DisputeReport, Notification

User = get_user_model()


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "category", "title", "message", "metadata", "is_read", "delivery_status", "created_at"]
        read_only_fields = fields


class DisputeReportSerializer(serializers.ModelSerializer):
    reporter_username = serializers.CharField(source="reporter.username", read_only=True)
    flagged_username = serializers.CharField(write_only=True, required=False, allow_blank=True)
    flagged_user_username = serializers.CharField(source="flagged_user.username", read_only=True, default=None)
    tournament_name = serializers.CharField(source="tournament.name", read_only=True, default=None)
    reviewed_by_username = serializers.CharField(source="reviewed_by.username", read_only=True, default=None)

    class Meta:
        model = DisputeReport
        fields = ["id", "report_type", "tournament", "tournament_name", "match", "flagged_username",
                  "flagged_user_username", "description", "status", "admin_note", "reporter_username",
                  "reviewed_by_username", "reviewed_at", "created_at"]
        read_only_fields = ["id", "status", "admin_note", "reviewed_at", "created_at"]

    def validate_description(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError("Please describe the problem in at least 10 characters.")
        return value

    def validate(self, attrs):
        kind = attrs["report_type"]
        name = (attrs.pop("flagged_username", "") or "").strip()
        if kind == DisputeReport.Kind.FLAGGED_ACCOUNT:
            user = User.objects.filter(username__iexact=name).first() if name else None
            if user is None:
                raise serializers.ValidationError({"flagged_username": ["Enter the username of an existing account."]})
            attrs["flagged_user"] = user
        if kind == DisputeReport.Kind.DISPUTE and not (attrs.get("tournament") or attrs.get("match")):
            raise serializers.ValidationError({"tournament": ["Choose the tournament this dispute is about."]})
        match = attrs.get("match")
        if match and attrs.get("tournament") and match.tournament_id != attrs["tournament"].pk:
            raise serializers.ValidationError({"match": ["This match does not belong to that tournament."]})
        if match and not attrs.get("tournament"):
            attrs["tournament"] = match.tournament
        return attrs


class ReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[DisputeReport.Status.RESOLVED, DisputeReport.Status.DISMISSED])
    admin_note = serializers.CharField(required=False, allow_blank=True, max_length=1000)
