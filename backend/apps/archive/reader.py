"""Read tournament poster pictures into data (rankings, points, prize pool, awards).

The picture is sent to a vision model. Gemini has a free tier (GEMINI_API_KEY);
Claude is used instead when ANTHROPIC_API_KEY is set. Nothing is saved here:
the result is a draft that the organizer checks once and then saves.
"""
import base64
import json
import re

import requests
from django.conf import settings

PROMPT = """You read esports tournament poster screenshots and return ONLY JSON.
The pictures may include: an overall ranking table, a prize pool poster, and a champions / MVP poster.
Return this exact shape (use null for anything not visible, never guess a number):
{
 "event": {"name": str|null, "game": str|null, "event_type": "TOURNAMENT"|"SCRIM",
           "organizer_name": str|null, "event_date": "YYYY-MM-DD"|null, "prize_pool": number|null},
 "placings": [{"rank": int, "team_name": str, "matches": int|null, "wwcd": int|null,
               "placement_points": int|null, "kill_points": int|null, "total_points": int|null,
               "prize_amount": number|null}],
 "awards": [{"title": str, "player_name": str, "team_name": str|null}],
 "notes": [str]
}
Rules: copy team names exactly as printed. Table columns map as: games/matches played -> matches,
WWCD / chicken dinners / wins -> wwcd, placement/position points -> placement_points,
kill/elimination points -> kill_points, total/points -> total_points.
event_type is SCRIM for practice scrims with small prize pools, otherwise TOURNAMENT.
Do not include phone numbers, emails or any personal contact details. Put doubts in "notes"."""

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
CLAUDE_URL = "https://api.anthropic.com/v1/messages"


class ReaderError(Exception):
    """A problem to show the user in plain words."""


def engine():
    if getattr(settings, "ANTHROPIC_API_KEY", ""):
        return "claude"
    if getattr(settings, "GEMINI_API_KEY", ""):
        return "gemini"
    return None


def _call_gemini(images):
    parts = [{"text": PROMPT}] + [{"inline_data": {"mime_type": m, "data": base64.b64encode(b).decode()}} for b, m in images]
    r = requests.post(GEMINI_URL.format(model=settings.GEMINI_MODEL), timeout=90,
                      headers={"x-goog-api-key": settings.GEMINI_API_KEY},
                      json={"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}})
    if r.status_code == 429:
        raise ReaderError("The free reading limit was reached. Wait a minute and try again.")
    if r.status_code >= 400:
        raise ReaderError("The reading service refused the request. Check the API key in .env.")
    try:
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, ValueError):
        raise ReaderError("The reading service returned nothing for this picture.")


def _call_claude(images):
    content = [{"type": "image", "source": {"type": "base64", "media_type": m, "data": base64.b64encode(b).decode()}} for b, m in images]
    content.append({"type": "text", "text": PROMPT})
    r = requests.post(CLAUDE_URL, timeout=90,
                      headers={"x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                      json={"model": settings.CLAUDE_MODEL, "max_tokens": 4000, "messages": [{"role": "user", "content": content}]})
    if r.status_code == 429:
        raise ReaderError("Too many requests. Wait a minute and try again.")
    if r.status_code >= 400:
        raise ReaderError("The reading service refused the request. Check the API key in .env.")
    try:
        return r.json()["content"][0]["text"]
    except (KeyError, IndexError, ValueError):
        raise ReaderError("The reading service returned nothing for this picture.")


def _int(v):
    try:
        return None if v is None or v == "" else max(0, int(float(str(v).replace(",", ""))))
    except ValueError:
        return None


def parse(text):
    """Turn the model's reply into a clean draft. Never trusts the shape: bad rows are dropped with a note."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        raw = json.loads(m.group(0)) if m else None
        if not isinstance(raw, dict):
            raise ValueError
    except ValueError:
        raise ReaderError("Could not understand the reply. Try a clearer picture.")
    notes = [str(n)[:200] for n in (raw.get("notes") or [])][:10]
    ev = raw.get("event") or {}
    event = {
        "name": (ev.get("name") or "")[:150], "game": (ev.get("game") or "")[:60],
        "event_type": "SCRIM" if ev.get("event_type") == "SCRIM" else "TOURNAMENT",
        "organizer_name": (ev.get("organizer_name") or "")[:120],
        "event_date": ev.get("event_date") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(ev.get("event_date") or "")) else "",
        "prize_pool": _int(ev.get("prize_pool")),
    }
    placings, seen = [], set()
    for p in raw.get("placings") or []:
        rank, team = _int(p.get("rank")), str(p.get("team_name") or "").strip()[:120]
        if not rank or not 1 <= rank <= 64 or not team or rank in seen:
            notes.append(f"Skipped a row (place {p.get('rank')!r}, team {team!r}): missing or repeated place.")
            continue
        seen.add(rank)
        row = {"rank": rank, "team_name": team, "matches": _int(p.get("matches")), "wwcd": _int(p.get("wwcd")),
               "placement_points": _int(p.get("placement_points")), "kill_points": _int(p.get("kill_points")),
               "total_points": _int(p.get("total_points")), "prize_amount": _int(p.get("prize_amount"))}
        if None not in (row["placement_points"], row["kill_points"], row["total_points"]) and \
                row["placement_points"] + row["kill_points"] != row["total_points"]:
            notes.append(f"Check {team}: placement + kill points do not add up to the total.")
        placings.append(row)
    placings.sort(key=lambda r: r["rank"])
    totals = [p["total_points"] for p in placings]
    if placings and all(t is not None for t in totals) and totals != sorted(totals, reverse=True):
        # Higher points must rank higher: re-rank by total and say so (a number may also have been misread).
        placings.sort(key=lambda r: (-r["total_points"], -(r["wwcd"] or 0), -(r["placement_points"] or 0), -(r["kill_points"] or 0), r["rank"]))
        for i, r in enumerate(placings, start=1):
            r["rank"] = i
        notes.append("The places did not match the points, so the teams were re-ordered by total points. Check the numbers.")
    if event["event_type"] == "SCRIM":  # practice: no prizes
        event["prize_pool"] = None
        for r in placings:
            r["prize_amount"] = None
    awards = [{"title": str(a.get("title") or "")[:80], "player_name": str(a.get("player_name") or "")[:120],
               "team_name": str(a.get("team_name") or "")[:120]}
              for a in raw.get("awards") or [] if a.get("title") and a.get("player_name")]
    return {"event": event, "placings": placings, "awards": awards, "notes": notes}


def read_posters(images):
    """images: list of (bytes, mime). Returns a draft dict plus which engine read it."""
    which = engine()
    if not which:
        raise ReaderError("Poster reading is not set up. Add GEMINI_API_KEY (free, from aistudio.google.com) to the .env file and restart the server.")
    text = _call_claude(images) if which == "claude" else _call_gemini(images)
    draft = parse(text)
    draft["engine"] = which
    return draft
