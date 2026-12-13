from rest_framework import serializers

from .models import Match
from .services import display_name


def participant(reg):
    if reg is None:
        return None
    return {
        "id": reg.pk, "kind": "TEAM" if reg.team_id else "PLAYER",
        "name": display_name(reg), "seed": reg.seed_number,
        "team_id": reg.team_id, "player_id": reg.player_id,
    }


class MatchSerializer(serializers.ModelSerializer):
    """Public match view: participants, time, status and result (SRS-85, SRS-86)."""

    participant_a = serializers.SerializerMethodField()
    participant_b = serializers.SerializerMethodField()
    winner = serializers.SerializerMethodField()
    tournament_name = serializers.CharField(source="tournament.name", read_only=True)
    submitted_by_id = serializers.IntegerField(read_only=True)  # SRS-84

    class Meta:
        model = Match
        fields = [
            "id", "tournament", "tournament_name", "bracket_type", "round_number", "match_number",
            "participant_a", "participant_b", "winner", "score_a", "score_b", "is_bye",
            "slot_a_dead", "slot_b_dead", "scheduled_at", "duration_minutes", "status",
            "submitted_by_id", "result_submitted_at",
        ]

    def get_participant_a(self, obj):
        return participant(obj.participant_a)

    def get_participant_b(self, obj):
        return participant(obj.participant_b)

    def get_winner(self, obj):
        return participant(obj.winner)


class ScheduleSerializer(serializers.Serializer):
    scheduled_at = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField(min_value=5, max_value=720, required=False)


class ResultSerializer(serializers.Serializer):
    winner = serializers.IntegerField()
    score_a = serializers.IntegerField(required=False, allow_null=True)
    score_b = serializers.IntegerField(required=False, allow_null=True)
