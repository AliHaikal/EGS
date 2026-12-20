from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Tournament, TournamentRegistration, WaitlistEntry
from .rules import clean_placement_points, is_battle_royale

EDITABLE = [
    "name", "game", "format", "participant_type", "seeding_mode", "max_participants",
    "max_team_size", "prize_pool", "start_date", "end_date", "registration_deadline", "description",
    "event_type", "placement_points", "kill_points", "checkin_required",
]


class TournamentSerializer(serializers.ModelSerializer):
    organizer_username = serializers.CharField(source="organizer.username", read_only=True)
    registered_count = serializers.SerializerMethodField()
    waitlist_count = serializers.SerializerMethodField()

    class Meta:
        model = Tournament
        fields = ["id", *EDITABLE, "status", "organizer", "organizer_username",
                  "registered_count", "waitlist_count", "created_at"]
        read_only_fields = ["id", "status", "organizer", "created_at"]
        extra_kwargs = {"registration_deadline": {"required": False}}

    def get_waitlist_count(self, obj):
        total = getattr(obj, "waitlist_total", None)
        return total if total is not None else obj.waitlist.count()

    def get_registered_count(self, obj):
        # Annotated by the view; falls back to a query when it is missing.
        total = getattr(obj, "registered_total", None)
        return total if total is not None else obj.registrations.count()

    # ----- field rules (SRS-37) -----
    def validate_name(self, value):
        value = value.strip()
        qs = Tournament.objects.filter(name__iexact=value)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A tournament with this name already exists.")  # SRS-38
        return value

    def validate_max_participants(self, value):
        if not 2 <= value <= 256:
            raise serializers.ValidationError("Participants must be between 2 and 256.")
        return value

    def validate_max_team_size(self, value):
        if not 1 <= value <= 10:
            raise serializers.ValidationError("Team size must be between 1 and 10.")
        return value

    def validate_prize_pool(self, value):
        if value < Decimal("0"):
            raise serializers.ValidationError("Prize pool cannot be negative.")
        return value

    def validate_placement_points(self, value):
        try:
            return clean_placement_points(value)
        except ValueError as e:
            raise serializers.ValidationError(str(e))

    def validate_kill_points(self, value):
        if not 0 <= value <= 10:
            raise serializers.ValidationError("Points per kill must be between 0 and 10.")
        return value

    def validate(self, attrs):
        inst = self.instance
        # Scrims are practice: no prize pool, whatever was sent.
        if attrs.get("event_type", inst.event_type if inst else None) == Tournament.EventType.SCRIM:
            attrs["prize_pool"] = Decimal("0")
        game = attrs.get("game", inst.game if inst else "")
        fmt = attrs.get("format", inst.format if inst else None)
        br_game, br_format = is_battle_royale(game), fmt == Tournament.Format.BATTLE_ROYALE
        # Only check the pairing when it is being set. Older events (and edits to their dates) stay editable.
        check_pair = inst is None or "game" in attrs or "format" in attrs
        if check_pair and br_game and not br_format:
            raise serializers.ValidationError({"format": [
                f"{game} is a battle royale game. Its results are ranked on a points table, not a bracket."]})
        if check_pair and br_format and not br_game:
            raise serializers.ValidationError({"format": [
                "The points table is for battle royale games (PUBG Mobile, Free Fire). Pick a bracket format."]})
        start = attrs.get("start_date", inst.start_date if inst else None)
        end = attrs.get("end_date", inst.end_date if inst else None)
        deadline = attrs.get("registration_deadline", inst.registration_deadline if inst else None)

        if start and inst is None and start <= timezone.now():
            raise serializers.ValidationError({"start_date": ["Start date must be in the future."]})
        if deadline is None:
            deadline = start  # default: registration closes when the tournament starts
            attrs["registration_deadline"] = deadline
        if start and deadline and deadline > start:
            raise serializers.ValidationError(
                {"registration_deadline": ["Registration must close on or before the start date."]}
            )
        if start and end and end <= start:
            raise serializers.ValidationError({"end_date": ["End date must be after the start date."]})

        if inst is not None:
            # SRS-43/44: only before start, and reject updates that change nothing
            if inst.status != Tournament.Status.UPCOMING:
                raise serializers.ValidationError(
                    {"detail": "Only upcoming tournaments can be edited."}
                )
            changed = any(getattr(inst, k) != v for k, v in attrs.items())
            if not changed:
                raise serializers.ValidationError(
                    {"detail": "No changes detected. Update at least one field before saving."}
                )
        return attrs


class RegistrationSerializer(serializers.ModelSerializer):
    team_name = serializers.CharField(source="team.name", read_only=True, default=None)
    player_username = serializers.CharField(source="player.user.username", read_only=True, default=None)
    checked_in = serializers.SerializerMethodField()

    class Meta:
        model = TournamentRegistration
        fields = ["id", "team", "team_name", "player", "player_username", "seed_number", "registered_at", "checked_in"]

    def get_checked_in(self, obj):
        return obj.checked_in_at is not None


class WaitlistSerializer(serializers.ModelSerializer):
    team_name = serializers.CharField(source="team.name", read_only=True, default=None)
    player_username = serializers.CharField(source="player.user.username", read_only=True, default=None)

    class Meta:
        model = WaitlistEntry
        fields = ["id", "team", "team_name", "player", "player_username", "created_at"]
