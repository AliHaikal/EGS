import django_filters

from .models import PlayerProfile


class PlayerFilter(django_filters.FilterSet):
    """Filters for the Admin/Organizer player list (SRS-61)."""

    game = django_filters.CharFilter(method="filter_game")
    team = django_filters.NumberFilter(field_name="team_memberships__team_id")
    rank = django_filters.NumberFilter(field_name="global_rank")
    status = django_filters.ChoiceFilter(choices=PlayerProfile.Status.choices)

    class Meta:
        model = PlayerProfile
        fields = ["game", "team", "rank", "status"]

    def filter_game(self, queryset, name, value):
        # preferred_games is a JSON list; matching in Python keeps SQLite and
        # PostgreSQL behaviour identical (the player table is small).
        wanted = value.strip().lower()
        ids = [
            pk for pk, games in queryset.values_list("pk", "preferred_games")
            if wanted in [str(g).lower() for g in games]
        ]
        return queryset.filter(pk__in=ids)
