"""Pure scoring rules (no database), so they can be tested on their own.

Per game:   points = placement points (from the table, 0 if the place is not listed) + kills x points per kill
Standings:  total points, then (tie-breaks, as in PMGC) most winner-winner-chicken-dinners (1st places),
            then most placement points, then most kill points, then the better placement in the LAST game.
"""


def game_points(table: dict, kill_points: int, placement: int, kills: int) -> dict:
    place_pts = int(table.get(str(placement), 0))
    kill_pts = int(kills) * int(kill_points)
    return {"placement_points": place_pts, "kill_points": kill_pts, "total": place_pts + kill_pts}


def sort_key(row: dict):
    return (-row["total"], -row["wwcd"], -row["placement_points"], -row["kill_points"],
            row["last_placement"] if row["last_placement"] is not None else 10**6,
            row["seed"] if row["seed"] is not None else 10**6, row["registration"])


def rank_rows(rows: list) -> list:
    """Sort rows in place by the tie-break rules and add a 1-based `rank`. Rows that tie on every rule share no rank."""
    rows.sort(key=sort_key)
    for i, row in enumerate(rows, start=1):
        row["rank"] = i
    return rows
