"""Read the Markdown archive files (one `## Event:` block per tournament) into plain dicts.

Only the `## Event:` blocks are read. The classification tables and the
"Unsure or conflicting" notes in the same files are ignored on purpose.
"""
import re
from datetime import date
from decimal import Decimal

IMG = re.compile(r"\.(jpe?g|png|webp)$", re.I)
CONFLICT = re.compile(r"^(?P<table>.+?)\s*\(table\)\s*/\s*(?P<poster>.+?)\s*\(poster\)$", re.I)
EMPTY = {"", "?", "none", "none shown", "n/a", "-"}


def _clean(v):
    return (v or "").strip()


def _money(v):
    v = _clean(v)
    if v.lower() in EMPTY:
        return None
    m = re.search(r"\d[\d,]*(?:\.\d+)?", v)  # first number; "Rs." and thousands commas are ignored
    return Decimal(m.group(0).replace(",", "")) if m else None


def _date(v, warnings, name):
    v = _clean(v)
    if v.lower() in EMPTY:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        warnings.append(f"{name}: date '{v}' is not YYYY-MM-DD, left empty")
        return None


def _team(raw, prefer, warnings, where):
    """'A (table) / B (poster)' means two spellings were found. Pick one by `prefer` and say so."""
    m = CONFLICT.match(raw)
    if not m:
        return raw
    chosen = m.group(prefer)
    warnings.append(f"{where}: two spellings '{m.group('table')}' (table) / '{m.group('poster')}' (poster), using '{chosen}'")
    return chosen


def parse(text, prefer="table"):
    """Return (events, warnings). Each event is a dict ready to create models from."""
    warnings, events, cur, section = [], [], None, None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## "):
            cur, section = None, None
            if s[3:].lower().startswith("event:"):
                cur = {"name": _clean(s.split(":", 1)[1]), "organizer_name": "", "game": "", "event_type": "TOURNAMENT", "event_date": None,
                       "prize_pool": None, "placings": [], "awards": [], "display_images": [], "_raw": {}}
                events.append(cur)
            continue
        if cur is None or not s or s == "---":
            if s == "---":
                section = None
            continue
        low = s.lower()
        if low.startswith("organizer:"):
            cur["organizer_name"] = _clean(s.split(":", 1)[1])
        elif low.startswith("type:"):
            t = _clean(s.split(":", 1)[1]).upper()
            if t in ("TOURNAMENT", "SCRIM"):
                cur["event_type"] = t
            else:
                warnings.append(f"{cur['name']}: type '{t}' not recognised (use Tournament or Scrim), treated as Tournament")
        elif low.startswith("game:"):
            cur["game"] = _clean(s.split(":", 1)[1])
        elif low.startswith("date:"):
            cur["event_date"] = _date(s.split(":", 1)[1], warnings, cur["name"])
        elif low.startswith("prize pool:"):
            cur["prize_pool"] = _money(s.split(":", 1)[1])
        elif low.startswith("placings:"):
            section = "placings"
        elif low.startswith("awards:"):
            section = "awards"
        elif low.startswith("display images:"):
            section = None
            cur["display_images"] = [x.strip() for x in s.split(":", 1)[1].split(",") if x.strip().lower() not in EMPTY]
        elif section in ("placings", "awards") and "|" in s:
            cols = [c.strip() for c in s.split("|")]
            where = f"{cur['name']} #{cols[0]}"
            if section == "placings":
                row = _placing(cols, prefer, warnings, where)
                if row:
                    cur["placings"].append(row)
            else:
                row = _award(cols, warnings, where)
                if row:
                    cur["awards"].append(row)
        # anything else (such as "Why: ...") is commentary and is skipped
    for e in events:
        _check(e, warnings)
    return events, warnings


def _split_money_image(cols):
    prize, image = None, ""
    for c in cols:
        if IMG.search(c.split("/")[0].strip()):
            image = c
        elif c.lower() not in EMPTY:
            prize = _money(c)
    return prize, image


STAT_KEYS = {"matches": "matches", "wwcd": "wwcd", "place": "placement_points", "placement": "placement_points",
             "kills": "kill_points", "kill": "kill_points", "total": "total_points", "pts": "total_points", "points": "total_points"}


def _placing(cols, prefer, warnings, where):
    try:
        rank = int(cols[0])
    except ValueError:
        warnings.append(f"{where}: place '{cols[0]}' is not a number, row skipped")
        return None
    if len(cols) < 2 or cols[1].lower() in EMPTY:
        warnings.append(f"{where}: team name missing, row skipped")
        return None
    # Optional stats written as key=value, e.g.  total=120 wwcd=3 place=70 kills=50 matches=8
    stats = {}
    rest = []
    for c in cols[2:]:
        tokens = c.split()
        pairs = [re.fullmatch(r"([a-z_]+)=(\d+)", t.lower()) for t in tokens]
        if tokens and all(pairs) and all(m.group(1) in STAT_KEYS for m in pairs):  # "total=120 wwcd=3 ..." in one or several columns
            for m in pairs:
                stats[STAT_KEYS[m.group(1)]] = int(m.group(2))
        else:
            rest.append(c)
    prize, _image = _split_money_image(rest)  # the image column is only the source screenshot
    return {"rank": rank, "team_name": _team(cols[1], prefer, warnings, where), "prize_amount": prize, **stats}


def _award(cols, warnings, where):
    if len(cols) < 2 or cols[0].lower() in EMPTY or cols[1].lower() in EMPTY:
        return None  # "? | ? | ?" means no award was found, which is normal
    prize, image = _split_money_image(cols[3:])
    return {"title": cols[0], "player_name": cols[1], "team_name": cols[2] if len(cols) > 2 and cols[2].lower() not in EMPTY else "",
            "prize_amount": prize, "image_name": image}


def _check(e, warnings):
    ranks = [p["rank"] for p in e["placings"]]
    if len(set(ranks)) != len(ranks):
        warnings.append(f"{e['name']}: a place number appears twice, the importer will refuse this event")
    missing = sorted(set(range(1, max(ranks, default=0) + 1)) - set(ranks))
    if missing:
        warnings.append(f"{e['name']}: places {missing} are missing")
    seen = {}
    for p in e["placings"]:
        key = p["team_name"].casefold()
        if key in seen:
            warnings.append(f"{e['name']}: team '{p['team_name']}' appears at #{seen[key]} and #{p['rank']} (kept as written, check the source)")
        seen.setdefault(key, p["rank"])
    if not e["game"]:
        warnings.append(f"{e['name']}: game is missing")
    for f, label in (("event_date", "date"), ("prize_pool", "prize pool")):
        if e[f] is None:
            warnings.append(f"{e['name']}: no {label} (shown as 'not announced' on the site)")
