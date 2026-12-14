"""Prize rules, amounts and awards (SRS-105..SRS-112)."""
from decimal import ROUND_DOWN, Decimal, InvalidOperation

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.notifications.services import notify_many
from apps.tournaments.models import Tournament
from apps.tournaments.services import require_owner_or_admin

from .models import PrizeAward, PrizePoolRule

CENT = Decimal("0.01")
HUNDRED = Decimal("100.00")


def _to_pct(value):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValidationError({"rules": ["Percentages must be numbers."]})
    if d <= 0 or d > 100 or d != d.quantize(CENT):
        raise ValidationError({"rules": ["Each percentage must be above 0, at most 100, with up to 2 decimals."]})
    return d.quantize(CENT)


@transaction.atomic
def set_rules(tournament, user, rules):
    """Replace the distribution; the sum must be exactly 100% (SRS-106, SRS-107)."""
    require_owner_or_admin(tournament, user)
    if tournament.status in (Tournament.Status.COMPLETED, Tournament.Status.CANCELLED):
        raise ValidationError({"detail": "Prize rules can no longer be changed for this tournament."})
    if not isinstance(rules, list) or not rules:
        raise ValidationError({"rules": ["Add at least one placement."]})
    if len(rules) > min(10, tournament.max_participants):
        raise ValidationError({"rules": ["Too many placements for this tournament."]})

    parsed = []
    for item in rules:
        try:
            placement = int(item.get("placement"))
        except (TypeError, ValueError, AttributeError):
            raise ValidationError({"rules": ["Every rule needs a placement number."]})
        parsed.append((placement, _to_pct(item.get("percentage"))))
    parsed.sort()
    if [p for p, _ in parsed] != list(range(1, len(parsed) + 1)):
        raise ValidationError({"rules": ["Placements must be 1, 2, 3 ... with no gaps or repeats."]})
    total = sum(pct for _, pct in parsed)
    if total != HUNDRED:  # SRS-107
        raise ValidationError({"rules": [f"Percentages must add up to exactly 100% (currently {total}%)."]})

    tournament.prize_rules.all().delete()
    PrizePoolRule.objects.bulk_create(
        PrizePoolRule(tournament=tournament, placement=p, percentage=pct) for p, pct in parsed
    )
    from apps.notifications.realtime import broadcast_tournament

    broadcast_tournament(tournament.pk, ["prizes"])
    return breakdown(tournament)


def breakdown(tournament):
    """Amount per placement; rounding leftovers go to 1st place so the total always matches (SRS-108)."""
    rules = list(tournament.prize_rules.all())
    pool = Decimal(tournament.prize_pool)
    rows = [{"placement": r.placement, "percentage": r.percentage,
             "amount": (pool * r.percentage / 100).quantize(CENT, rounding=ROUND_DOWN)} for r in rules]
    if rows:
        rows[0]["amount"] += pool - sum(r["amount"] for r in rows)
    return rows


@transaction.atomic
def award_prizes(tournament, placements):
    """Write the awards when final standings are confirmed (SRS-110, UC-23)."""
    if tournament.prize_awards.exists():
        return
    winners = []
    for row in breakdown(tournament):
        if row["placement"] > len(placements):
            continue
        reg = placements[row["placement"] - 1]
        PrizeAward.objects.create(tournament=tournament, placement=row["placement"],
                                  registration=reg, amount=row["amount"])
        winners.append((reg, row["amount"]))
    from apps.matches.services import registration_users  # local import avoids a cycle

    for reg, amount in winners:
        notify_many(registration_users(reg), "TOURNAMENT", "Prize awarded",
                    f"You won Rs. {amount:,.2f} in {tournament.name}.")


def player_prizes(profile):
    """Awards a player can see on their profile (SRS-112); team prizes show the team's total."""
    team_ids = list(profile.team_memberships.values_list("team_id", flat=True))
    awards = (
        PrizeAward.objects.select_related("tournament", "registration__team")
        .filter(registration__player=profile) | PrizeAward.objects.select_related("tournament", "registration__team")
        .filter(registration__team_id__in=team_ids)
    )
    return [{"tournament_id": a.tournament_id, "tournament": a.tournament.name, "placement": a.placement,
             "amount": a.amount, "team": a.registration.team.name if a.registration.team_id else None}
            for a in awards.distinct().order_by("-awarded_at")]
