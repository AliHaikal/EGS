import django_filters
from django.db.models import Q

from .models import Match


class MatchFilter(django_filters.FilterSet):
    team = django_filters.NumberFilter(method="by_team")
    player = django_filters.NumberFilter(method="by_player")

    class Meta:
        model = Match
        fields = ["tournament", "status", "bracket_type", "team", "player"]

    def by_team(self, qs, name, value):
        return qs.filter(Q(participant_a__team_id=value) | Q(participant_b__team_id=value))

    def by_player(self, qs, name, value):
        return qs.filter(Q(participant_a__player_id=value) | Q(participant_b__player_id=value))
