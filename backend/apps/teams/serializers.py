from rest_framework import serializers

from .models import Team, TeamInvitation, TeamMembership


class MemberSerializer(serializers.ModelSerializer):
    player_id = serializers.IntegerField(source="player.id", read_only=True)
    username = serializers.CharField(source="player.user.username", read_only=True)
    in_game_name = serializers.CharField(source="player.in_game_name", read_only=True)
    player_code = serializers.CharField(source="player.player_code", read_only=True)

    class Meta:
        model = TeamMembership
        fields = ["player_id", "username", "in_game_name", "player_code", "member_role", "joined_at"]


class TeamSerializer(serializers.ModelSerializer):
    """Public team view with roster (SRS-70, SRS-71)."""

    captain_username = serializers.CharField(source="captain.user.username", read_only=True)
    members = MemberSerializer(source="memberships", many=True, read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = [
            "id", "name", "game", "logo", "status", "captain", "captain_username",
            "member_count", "members", "created_at",
        ]
        read_only_fields = ["id", "status", "captain", "created_at"]

    def get_member_count(self, obj):
        return obj.memberships.count()


class TeamCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60)
    game = serializers.CharField(max_length=60)
    logo = serializers.ImageField(required=False, allow_null=True)


class InviteSerializer(serializers.Serializer):
    username = serializers.CharField()


class InvitationSerializer(serializers.ModelSerializer):
    team_name = serializers.CharField(source="team.name", read_only=True)
    game = serializers.CharField(source="team.game", read_only=True)
    invited_by_username = serializers.CharField(source="invited_by.user.username", read_only=True)
    invited_username = serializers.CharField(source="invited_player.user.username", read_only=True)

    class Meta:
        model = TeamInvitation
        fields = [
            "id", "team", "team_name", "game", "invited_by_username",
            "invited_username", "status", "created_at",
        ]


class RespondSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["accept", "decline"])
