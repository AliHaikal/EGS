import django_filters

from .models import Tournament


class TournamentFilter(django_filters.FilterSet):
    """game, status, format, date range (SRS-50)."""

    game = django_filters.CharFilter(field_name="game", lookup_expr="iexact")
    date_from = django_filters.DateFilter(field_name="start_date", lookup_expr="date__gte")
    date_to = django_filters.DateFilter(field_name="start_date", lookup_expr="date__lte")
    organizer = django_filters.NumberFilter(field_name="organizer_id")

    class Meta:
        model = Tournament
        fields = ["game", "status", "format", "event_type", "participant_type", "date_from", "date_to", "organizer"]
