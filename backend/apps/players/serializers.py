from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.services import validate_password_complexity

from .models import PlayerProfile

SUPPORTED_GAMES = ["PUBG Mobile", "Free Fire", "Valorant", "COD Mobile", "CS2", "Dota 2"]


def _validate_games(value):
    if not isinstance(value, list):
        raise serializers.ValidationError("Preferred games must be a list.")
    cleaned = []
    for g in value:
        g = str(g).strip()
        if g and g not in cleaned:
            cleaned.append(g)
    return cleaned


class PlayerProfileSerializer(serializers.ModelSerializer):
    """Read view of a profile with the owner's basic account info (SRS-56)."""

    username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    teams = serializers.SerializerMethodField()
    win_rate = serializers.SerializerMethodField()

    class Meta:
        model = PlayerProfile
        fields = [
            "id", "player_code", "username", "full_name", "email", "in_game_name",
            "preferred_games", "contact_details", "total_wins", "total_losses", "win_rate",
            "global_points", "global_rank", "status", "teams", "created_at",
        ]
        read_only_fields = fields

    def to_representation(self, instance):
        """Email and contact details are private: owner, Admin and Organizer only."""
        data = super().to_representation(instance)
        request = self.context.get("request")
        viewer = getattr(request, "user", None)
        allowed = viewer is not None and viewer.is_authenticated and (
            viewer.pk == instance.user_id or viewer.role in ("ADMIN", "ORGANIZER"))
        if not allowed:
            data.pop("email", None)
            data.pop("contact_details", None)
        return data

    def get_teams(self, obj):
        memberships = getattr(obj, "active_memberships", None)  # prefetched on list views
        if memberships is None:
            memberships = obj.team_memberships.select_related("team").filter(team__status="ACTIVE")
        return [{"id": m.team_id, "name": m.team.name, "game": m.team.game, "role": m.member_role} for m in memberships]

    def get_win_rate(self, obj):
        played = obj.total_wins + obj.total_losses
        return round(obj.total_wins * 100 / played, 1) if played else 0.0


class PlayerDetailSerializer(PlayerProfileSerializer):
    """Single-profile view: adds match history (SRS-56) and awarded prizes (SRS-112)."""

    match_history = serializers.SerializerMethodField()
    prizes = serializers.SerializerMethodField()

    class Meta(PlayerProfileSerializer.Meta):
        fields = PlayerProfileSerializer.Meta.fields + ["match_history", "prizes"]
        read_only_fields = fields

    def get_match_history(self, obj):
        from apps.matches.services import player_match_history  # lazy: avoids an import cycle

        return player_match_history(obj)

    def get_prizes(self, obj):
        from apps.prizes.services import player_prizes

        return player_prizes(obj)


class PlayerUpdateSerializer(serializers.ModelSerializer):
    """Fields a player may edit on their own profile (SRS-58, SRS-59)."""

    class Meta:
        model = PlayerProfile
        fields = ["in_game_name", "preferred_games", "contact_details"]

    def validate_in_game_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("In-game name cannot be empty.")
        return value

    def validate_preferred_games(self, value):
        return _validate_games(value)


class PlayerRegisterSerializer(serializers.Serializer):
    """Admin/Organizer registers a player account + profile in one step (SRS-52..55)."""

    full_name = serializers.CharField(max_length=150)
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    in_game_name = serializers.CharField(max_length=60)
    preferred_games = serializers.ListField(child=serializers.CharField(), required=False)
    contact_number = serializers.CharField(max_length=30, required=False, allow_blank=True)

    def validate_username(self, value):
        value = value.strip()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")  # SRS-54
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email address is already registered.")
        return value

    def validate_password(self, value):
        validate_password_complexity(value, field=None)
        return value

    def validate_preferred_games(self, value):
        return _validate_games(value)

    def create(self, data):
        user = User(
            username=data["username"], email=data["email"], full_name=data["full_name"],
            contact_number=data.get("contact_number", ""), role=User.Role.PLAYER,
        )
        user.set_password(data["password"])
        user.save()  # signal creates the profile
        profile = user.player_profile
        profile.in_game_name = data["in_game_name"].strip()
        profile.preferred_games = data.get("preferred_games", [])
        profile.save(update_fields=["in_game_name", "preferred_games"])
        return profile
