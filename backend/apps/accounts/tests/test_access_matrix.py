"""Sweeps every API route as every role: nothing may crash, and anonymous access must match an allow-list (SRS-22, SRS-23)."""
import re

import pytest
from django.urls import get_resolver
from rest_framework.test import APIClient

METHODS = ["get", "post", "put", "patch", "delete"]

# Anonymous GETs that are public by design (viewers need no login, UC-21).
PUBLIC_GET = {
    "tournament-list", "tournament-detail", "tournament-registrations", "team-list", "team-detail",
    "bracket", "match-list", "match-detail", "leaderboard", "tournament-prizes", "stream-list", "stream-detail", "health-check",
    "player-public", "archive-event-list", "archive-event-detail", "archive-read-poster", "archive-save-draft", "archive-placing-list", "archive-placing-detail", "archive-award-list", "archive-award-detail",
}
# Anonymous POSTs that are public by design.
PUBLIC_POST = {"auth-login", "auth-register", "auth-forgot-password", "auth-reset-password", "token-refresh", "health-check"}


def api_routes():
    """(name, path) for every named /api/ route, with <params> filled with 1."""
    seen = {}
    for name, entries in get_resolver().reverse_dict.lists():
        if not isinstance(name, str):
            continue
        for possibilities, _pattern, _defaults, _conv in entries:
            for template, params in possibilities:
                path = "/" + (template % {p: 1 for p in params})
                if path.startswith("/api/"):
                    seen[(name, path)] = None
    return sorted(seen)


ROUTES = api_routes()


def test_routes_were_found():
    assert len(ROUTES) > 40


@pytest.fixture
def clients(make_user, client_for):
    users = {r: make_user(r.lower(), role=r) for r in ("ADMIN", "ORGANIZER", "PLAYER", "VIEWER")}
    out = {"ANON": APIClient()}
    out.update({r: client_for(u) for r, u in users.items()})
    return out


@pytest.mark.django_db
def test_no_route_crashes_for_any_role_or_method(clients):
    bad = []
    for name, path in ROUTES:
        for role, c in clients.items():
            for m in METHODS:
                res = getattr(c, m)(path, {}, format="json")
                if res.status_code >= 500:
                    bad.append((role, m.upper(), path, res.status_code))
    assert not bad, bad


@pytest.mark.django_db
def test_anonymous_access_matches_allowlist(clients):
    anon = clients["ANON"]
    leaks = []
    for name, path in ROUTES:
        res = anon.get(path)
        if res.status_code in (200, 201, 204) and name not in PUBLIC_GET:
            leaks.append(("GET", name, path, res.status_code))
        if name not in PUBLIC_POST:
            res = anon.post(path, {}, format="json")
            if res.status_code not in (401, 403, 404, 405):
                leaks.append(("POST", name, path, res.status_code))
        for m in ("put", "patch", "delete"):
            if name == "health-check":
                continue
            res = getattr(anon, m)(path, {}, format="json")
            if res.status_code not in (401, 403, 404, 405):
                leaks.append((m.upper(), name, path, res.status_code))
    assert not leaks, leaks


@pytest.mark.django_db
def test_no_route_crashes_when_objects_exist(clients, make_user, make_tournament, add_players):
    """Same sweep, but with a real tournament, bracket, team, stream, report and notification behind id 1."""
    from apps.matches import services as ms
    from apps.notifications.models import DisputeReport
    from apps.notifications.services import notify
    from apps.streaming.models import StreamLink
    from apps.teams.models import Team, TeamMembership
    from apps.accounts.models import User

    org = User.objects.get(username="organizer")
    t = make_tournament(org)
    add_players(t, 4)
    ms.generate_bracket(t.pk, org, force=True)
    cap = make_user("captain")
    team = Team.objects.create(name="Alpha", game="PUBG Mobile", captain=cap.player_profile)
    TeamMembership.objects.create(team=team, player=cap.player_profile, member_role="CAPTAIN")
    StreamLink.objects.create(tournament=t, platform="TWITCH", url="https://www.twitch.tv/egs_x", channel_identifier="egs_x")
    for u in User.objects.all():
        notify(u, "TEAM", "hi", "there")
    DisputeReport.objects.create(reporter=cap, report_type="ISSUE", description="x" * 20)

    bodies = [{}, {"winner": 999, "confirm": True, "force": True, "status": "RESOLVED", "rules": []},
              {"scheduled_at": "nope"}, {"url": "javascript:alert(1)"}]
    bad = []
    for name, path in ROUTES:
        if path.endswith("/logout/"):  # would blacklist the shared test token
            continue
        for role, c in clients.items():
            for m in METHODS:
                if m == "get":
                    res = c.get(path)
                    if res.status_code >= 500:
                        bad.append((role, "GET", path, res.status_code))
                    continue
                for body in bodies:
                    res = getattr(c, m)(path, body, format="json")
                    if res.status_code >= 500:
                        bad.append((role, m.upper(), path, body, res.status_code))
    assert not bad, bad[:10]
