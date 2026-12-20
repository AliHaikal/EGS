from rest_framework import serializers

from .images import clean_image
from .models import Award, PastEvent, Placing


class ImageMixin:
    """Validate and convert any uploaded image to a small WebP."""

    def validate_image(self, value):
        return clean_image(value) if value else value


class PlacingSerializer(ImageMixin, serializers.ModelSerializer):
    class Meta:
        model = Placing
        fields = ["id", "event", "rank", "team_name", "prize_amount", "image",
                  "matches", "wwcd", "placement_points", "kill_points", "total_points"]
        validators = []  # uniqueness handled below for a friendlier message

    def validate_rank(self, v):
        if v < 1 or v > 64:
            raise serializers.ValidationError("Rank must be between 1 and 64.")
        return v

    def validate(self, attrs):
        event = attrs.get("event") or getattr(self.instance, "event", None)
        rank = attrs.get("rank", getattr(self.instance, "rank", None))
        qs = Placing.objects.filter(event=event, rank=rank)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError({"rank": f"Place {rank} is already filled for this event."})
        return attrs


class AwardSerializer(ImageMixin, serializers.ModelSerializer):
    class Meta:
        model = Award
        fields = ["id", "event", "title", "player_name", "team_name", "prize_amount", "image"]


def ranked_placings(event):
    """Placings in table order. When every team has total points, higher points always rank higher
    (ties keep the typed place), and the place shown is the position in that order."""
    rows = list(event.placings.all())
    if rows and all(p.total_points is not None for p in rows):
        rows.sort(key=lambda p: (-p.total_points, -(p.wwcd or 0), -(p.placement_points or 0), -(p.kill_points or 0), p.rank))
        for i, p in enumerate(rows, start=1):
            p.rank = i
    return rows


class PastEventSerializer(ImageMixin, serializers.ModelSerializer):
    placings = serializers.SerializerMethodField()
    awards = AwardSerializer(many=True, read_only=True)
    created_by_name = serializers.CharField(source="created_by.username", read_only=True, default=None)

    class Meta:
        model = PastEvent
        fields = ["id", "name", "game", "event_type", "organizer_name", "event_date", "prize_pool", "summary", "image",
                  "placings", "awards", "created_by", "created_by_name", "created_at"]
        read_only_fields = ["created_by", "created_at"]

    def get_placings(self, obj):
        return PlacingSerializer(ranked_placings(obj), many=True, context=self.context).data

    def validate(self, attrs):
        # Scrims are practice: no prize pool.
        if attrs.get("event_type", getattr(self.instance, "event_type", None)) == "SCRIM":
            attrs["prize_pool"] = None
        return attrs


class PastEventListSerializer(PastEventSerializer):
    champion = serializers.SerializerMethodField()
    mvp = serializers.SerializerMethodField()

    class Meta(PastEventSerializer.Meta):
        fields = ["id", "name", "game", "event_type", "organizer_name", "event_date", "prize_pool", "image", "champion", "mvp"]

    def get_champion(self, obj):
        p = next(iter(ranked_placings(obj)), None)
        return p.team_name if p else None

    def get_mvp(self, obj):
        a = next((a for a in obj.awards.all() if a.title.lower() == "mvp"), None)
        return a.player_name if a else None
