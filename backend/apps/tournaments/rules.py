"""Rules that depend on the kind of game.

Battle royale games (PUBG Mobile, Free Fire) put 16 or more teams in ONE match and rank them by
points, so they use a points table. Games that are one team against one team (Valorant, CS2, ...)
use brackets.
"""
BATTLE_ROYALE_GAMES = {"pubg mobile", "free fire"}

# PUBG Mobile esports (PMGC style): placement points per game. Places not listed score 0.
DEFAULT_PLACEMENT_POINTS = {"1": 10, "2": 6, "3": 5, "4": 4, "5": 3, "6": 2, "7": 1, "8": 1}
DEFAULT_KILL_POINTS = 1
MAX_DAYS = 30


def default_placement_points():
    return dict(DEFAULT_PLACEMENT_POINTS)


def is_battle_royale(game: str) -> bool:
    return (game or "").strip().lower() in BATTLE_ROYALE_GAMES


def clean_placement_points(value):
    """Return a {"1": 10, ...} dict with string keys, or raise ValueError with a plain message."""
    if not isinstance(value, dict) or not value:
        raise ValueError("Placement points must be a list of place and points pairs.")
    out = {}
    for k, v in value.items():
        try:
            place, pts = int(k), int(v)
        except (TypeError, ValueError):
            raise ValueError("Places and points must be whole numbers.")
        if not 1 <= place <= 64:
            raise ValueError("Places must be between 1 and 64.")
        if not 0 <= pts <= 100:
            raise ValueError("Points per place must be between 0 and 100.")
        out[str(place)] = pts
    if "1" not in out:
        raise ValueError("Give points for 1st place (the winner).")
    return out
