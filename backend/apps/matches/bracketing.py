"""
Pure bracket generation (SRS-74..SRS-76). No database code lives here, so the
riskiest logic of the project can be unit-tested on its own.

A bracket is a list of MatchSpec objects. Each spec says which two seeds meet
(first round only) and where the winner (and, in double elimination, the
loser) goes next. Byes are worked out ONCE, statically:

  * a first-round slot is "dead" when its seed does not exist (seed > n);
  * a later slot is dead when the match feeding it can never produce a real
    participant for it;
  * a match with exactly one live slot is a bye (the lone participant moves
    on); a match with no live slot is dropped completely.

The database layer then only has to move participants along the links.
"""
from dataclasses import dataclass
from typing import Optional

WINNERS = "WINNERS"
LOSERS = "LOSERS"
GRAND_FINAL = "GRAND_FINAL"
ROUND_ROBIN = "ROUND_ROBIN"

SINGLE = "SINGLE_ELIMINATION"
DOUBLE = "DOUBLE_ELIMINATION"
ROBIN = "ROUND_ROBIN"

MIN_PARTICIPANTS = {SINGLE: 2, DOUBLE: 3, ROBIN: 2}

Key = tuple  # (bracket_type, round_number, match_number)


@dataclass
class MatchSpec:
    key: Key
    seed_a: Optional[int] = None  # only first-round / round-robin matches carry seeds
    seed_b: Optional[int] = None
    a_dead: bool = False
    b_dead: bool = False
    next_key: Optional[Key] = None
    next_slot: Optional[str] = None  # "A" or "B"
    loser_next_key: Optional[Key] = None
    loser_next_slot: Optional[str] = None

    @property
    def is_bye(self) -> bool:
        return self.a_dead != self.b_dead

    @property
    def is_playable(self) -> bool:
        return not self.a_dead and not self.b_dead


# ---------------------------------------------------------------- helpers
def pow2_at_least(n: int) -> int:
    size = 1
    while size < n:
        size *= 2
    return size


def seed_order(size: int) -> list[int]:
    """Standard seeding: 1 meets `size`, 2 meets `size-1`, and the top seeds stay apart."""
    order = [1]
    while len(order) < size:
        m = len(order) * 2
        order = [x for s in order for x in (s, m + 1 - s)]
    return order


def _slot(i: int) -> str:
    return "A" if i % 2 == 1 else "B"


# ------------------------------------------------------- winners bracket
def _winners_bracket(n: int) -> dict[Key, MatchSpec]:
    size = pow2_at_least(n)
    rounds = size.bit_length() - 1
    order = seed_order(size)
    specs: dict[Key, MatchSpec] = {}
    for r in range(1, rounds + 1):
        for i in range(1, size // 2**r + 1):
            spec = MatchSpec(key=(WINNERS, r, i))
            if r == 1:
                a, b = order[2 * i - 2], order[2 * i - 1]
                spec.seed_a = a if a <= n else None
                spec.seed_b = b if b <= n else None
                spec.a_dead, spec.b_dead = spec.seed_a is None, spec.seed_b is None
            if r < rounds:
                spec.next_key, spec.next_slot = (WINNERS, r + 1, (i + 1) // 2), _slot(i)
            specs[spec.key] = spec
    return specs


# ------------------------------------------------------- losers bracket
def _add_losers_bracket(specs: dict[Key, MatchSpec], size: int) -> None:
    k = size.bit_length() - 1
    lb_rounds = 2 * (k - 1)

    def count(L: int) -> int:
        # L1 and L2 have size/4 matches, L3 and L4 size/8, and so on.
        return size // 2 ** ((L + 1) // 2 + 1)

    for L in range(1, lb_rounds + 1):
        for j in range(1, count(L) + 1):
            specs[(LOSERS, L, j)] = MatchSpec(key=(LOSERS, L, j))

    # Winners-bracket losers drop into the losers bracket.
    for r in range(1, k + 1):
        n_matches = size // 2**r
        for i in range(1, n_matches + 1):
            wb = specs[(WINNERS, r, i)]
            if r == 1:
                wb.loser_next_key, wb.loser_next_slot = (LOSERS, 1, (i + 1) // 2), _slot(i)
            else:
                # Reverse the order on drop-in rounds so players do not meet a rematch straight away.
                L = 2 * (r - 1)
                wb.loser_next_key, wb.loser_next_slot = (LOSERS, L, n_matches - i + 1), "B"

    # Losers-bracket winners move forward.
    for L in range(1, lb_rounds + 1):
        for j in range(1, count(L) + 1):
            lb = specs[(LOSERS, L, j)]
            if L == lb_rounds:
                lb.next_key, lb.next_slot = (GRAND_FINAL, 1, 1), "B"
            elif L % 2 == 1:  # consolidation -> next round is a drop-in round (same index)
                lb.next_key, lb.next_slot = (LOSERS, L + 1, j), "A"
            else:  # drop-in -> next round pairs winners up
                lb.next_key, lb.next_slot = (LOSERS, L + 1, (j + 1) // 2), _slot(j)

    # Winners final feeds the grand final.
    specs[(WINNERS, k, 1)].next_key, specs[(WINNERS, k, 1)].next_slot = (GRAND_FINAL, 1, 1), "A"
    specs[(GRAND_FINAL, 1, 1)] = MatchSpec(key=(GRAND_FINAL, 1, 1))


# ------------------------------------------------------------ bye logic
def _resolve_byes(specs: dict[Key, MatchSpec]) -> dict[Key, MatchSpec]:
    sources: dict[Key, dict[str, tuple[Key, str]]] = {k: {} for k in specs}
    for s in specs.values():
        if s.next_key:
            sources[s.next_key][s.next_slot] = (s.key, "W")
        if s.loser_next_key:
            sources[s.loser_next_key][s.loser_next_slot] = (s.key, "L")

    memo: dict[Key, tuple[bool, bool]] = {}

    def outputs(key: Key) -> tuple[bool, bool]:
        """(winner is real, loser is real)"""
        if key not in memo:
            s = specs[key]
            s.a_dead, s.b_dead = slot_dead(key, "A"), slot_dead(key, "B")
            real = 2 - int(s.a_dead) - int(s.b_dead)
            memo[key] = (real >= 1, real == 2)
        return memo[key]

    def slot_dead(key: Key, slot: str) -> bool:
        src = sources[key].get(slot)
        if src is None:  # first-round slot: dead when the seed does not exist
            return (specs[key].seed_a if slot == "A" else specs[key].seed_b) is None
        fkey, kind = src
        win_real, lose_real = outputs(fkey)
        return not (win_real if kind == "W" else lose_real)

    for key in specs:
        outputs(key)

    kept = {k: s for k, s in specs.items() if not (s.a_dead and s.b_dead)}
    for s in kept.values():  # unlink anything that pointed at a dropped match
        if s.next_key not in kept:
            s.next_key = s.next_slot = None
        if s.loser_next_key not in kept:
            s.loser_next_key = s.loser_next_slot = None
    return kept


# ------------------------------------------------------------ round robin
def _round_robin(n: int) -> dict[Key, MatchSpec]:
    seeds: list[Optional[int]] = list(range(1, n + 1))
    if n % 2:
        seeds.append(None)  # resting slot
    m = len(seeds)
    specs: dict[Key, MatchSpec] = {}
    arr = seeds[:]
    for r in range(1, m):
        num = 0
        for i in range(m // 2):
            a, b = arr[i], arr[m - 1 - i]
            if a is None or b is None:
                continue
            num += 1
            specs[(ROUND_ROBIN, r, num)] = MatchSpec(key=(ROUND_ROBIN, r, num), seed_a=a, seed_b=b)
        arr = [arr[0]] + [arr[-1]] + arr[1:-1]  # rotate everything except the first
    return specs


# ------------------------------------------------------------- public API
def build_bracket(fmt: str, n: int) -> list[MatchSpec]:
    """Return every match of a bracket for `n` seeded participants (seeds are 1..n)."""
    if fmt not in MIN_PARTICIPANTS:
        raise ValueError(f"Unknown tournament format: {fmt}")
    if n < MIN_PARTICIPANTS[fmt]:
        raise ValueError(f"{fmt} needs at least {MIN_PARTICIPANTS[fmt]} participants.")
    if fmt == ROBIN:
        specs = _round_robin(n)
    else:
        specs = _winners_bracket(n)
        if fmt == DOUBLE:
            _add_losers_bracket(specs, pow2_at_least(n))
        specs = _resolve_byes(specs)
    order = {WINNERS: 0, LOSERS: 1, GRAND_FINAL: 2, ROUND_ROBIN: 3}
    return sorted(specs.values(), key=lambda s: (order[s.key[0]], s.key[1], s.key[2]))
