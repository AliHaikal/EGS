from rest_framework import serializers

from .models import StreamLink
from .services import check_target, parse_or_error
from .urlparse import embed_for, parse_stream_url


class StreamLinkSerializer(serializers.ModelSerializer):
    tournament_name = serializers.CharField(source="tournament.name", read_only=True)
    platform_label = serializers.CharField(source="get_platform_display", read_only=True)
    embed = serializers.SerializerMethodField()

    class Meta:
        model = StreamLink
        fields = ["id", "tournament", "tournament_name", "match", "platform", "platform_label", "url",
                  "channel_identifier", "streamer_name", "is_live", "viewer_count", "last_checked_at", "embed",
                  "created_at"]
        validators = []  # the duplicate check lives in validate() (NULL match is not covered by the DB constraint)
        extra_kwargs = {"match": {"required": False, "allow_null": True}}
        read_only_fields = ["id", "platform", "channel_identifier", "is_live", "viewer_count", "last_checked_at",
                            "created_at"]

    def get_embed(self, obj):
        try:
            p = parse_stream_url(obj.url)
        except ValueError:
            return None
        return embed_for(p.platform, p.kind, p.identifier)

    def validate(self, attrs):
        inst = self.instance
        if inst and "tournament" in attrs and attrs["tournament"].pk != inst.tournament_id:
            raise serializers.ValidationError({"tournament": ["A stream cannot move to another tournament."]})
        tournament = attrs.get("tournament") or (inst.tournament if inst else None)
        match = attrs.get("match", inst.match if inst else None)
        check_target(tournament, match)
        if "url" in attrs:
            p = parse_or_error(attrs["url"])
            attrs["platform"], attrs["channel_identifier"] = p.platform, p.identifier
            attrs["url"] = attrs["url"].strip()
            dup = StreamLink.objects.filter(tournament=tournament, match=match, url=attrs["url"])
            if inst:
                dup = dup.exclude(pk=inst.pk)
            if dup.exists():
                raise serializers.ValidationError({"url": ["This stream is already linked here."]})
        return attrs
