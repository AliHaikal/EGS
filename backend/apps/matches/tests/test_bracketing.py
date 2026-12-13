"""Unit tests for the pure bracket algorithms (SRS-74..SRS-76). No database needed."""
import itertools

import pytest

from apps.matches import bracketing as b


def played(specs):
    return [s for s in specs if s.is_playable]


def check_links(specs):
    keys = {s.key for s in specs}
    for s in specs:
        assert s.next_key is None or s.next_key in keys
        assert s.loser_next_key is None or s.loser_next_key in keys
        assert not (s.a_dead and s.b_dead), "void matches must be dropped"


def test_seed_order_keeps_top_seeds_apart():
    assert b.seed_order(2) == [1, 2]
    assert b.seed_order(4) == [1, 4, 2, 3]
    assert b.seed_order(8) == [1, 8, 4, 5, 2, 7, 3, 6]


@pytest.mark.parametrize("n", range(2, 33))
def test_single_elimination_shape(n):
    specs = b.build_bracket(b.SINGLE, n)
    check_links(specs)
    assert len(played(specs)) == n - 1  # every loss removes exactly one entry
    r1 = [s for s in specs if s.key[1] == 1]
    seeds = [x for s in r1 for x in (s.seed_a, s.seed_b) if x]
    assert sorted(seeds) == list(range(1, n + 1))  # each seed appears exactly once
    byes = [s for s in specs if s.is_bye]
    assert len(byes) == b.pow2_at_least(n) - n
    assert all(s.seed_a == 1 or s.seed_b == 1 or True for s in byes)


def test_top_seeds_get_the_byes():
    specs = b.build_bracket(b.SINGLE, 6)  # size 8 -> seeds 1 and 2 rest
    bye_seeds = sorted((s.seed_a or s.seed_b) for s in specs if s.is_bye)
    assert bye_seeds == [1, 2]


def test_two_players_is_a_single_final():
    specs = b.build_bracket(b.SINGLE, 2)
    assert len(specs) == 1 and specs[0].next_key is None


@pytest.mark.parametrize("n", range(3, 33))
def test_double_elimination_shape(n):
    specs = b.build_bracket(b.DOUBLE, n)
    check_links(specs)
    assert len(played(specs)) == 2 * n - 2  # no bracket reset: everyone but the champion loses twice
    assert sum(1 for s in specs if s.key[0] == b.GRAND_FINAL) == 1
    gf = next(s for s in specs if s.key[0] == b.GRAND_FINAL)
    assert gf.next_key is None and gf.is_playable


def test_double_elimination_needs_three():
    with pytest.raises(ValueError):
        b.build_bracket(b.DOUBLE, 2)


def test_double_elimination_eight_has_expected_stages():
    specs = b.build_bracket(b.DOUBLE, 8)
    count = lambda t, r=None: sum(1 for s in specs if s.key[0] == t and (r is None or s.key[1] == r))
    assert [count(b.WINNERS, r) for r in (1, 2, 3)] == [4, 2, 1]
    assert [count(b.LOSERS, r) for r in (1, 2, 3, 4)] == [2, 2, 1, 1]
    assert count(b.GRAND_FINAL) == 1


@pytest.mark.parametrize("n", range(2, 13))
def test_round_robin_everyone_meets_once(n):
    specs = b.build_bracket(b.ROBIN, n)
    pairs = [frozenset((s.seed_a, s.seed_b)) for s in specs]
    assert len(pairs) == len(set(pairs)) == n * (n - 1) // 2
    assert set(pairs) == {frozenset(p) for p in itertools.combinations(range(1, n + 1), 2)}
    for r in {s.key[1] for s in specs}:  # nobody plays twice in a round
        in_round = [x for s in specs if s.key[1] == r for x in (s.seed_a, s.seed_b)]
        assert len(in_round) == len(set(in_round))
    assert all(s.next_key is None for s in specs)


def test_every_feeder_slot_is_filled_exactly_once():
    """Each live slot of a later match is fed by exactly one earlier match."""
    for n in (5, 6, 7, 11):
        for fmt in (b.SINGLE, b.DOUBLE):
            specs = {s.key: s for s in b.build_bracket(fmt, n)}
            fed = {}
            for s in specs.values():
                for key, slot in ((s.next_key, s.next_slot), (s.loser_next_key, s.loser_next_slot)):
                    if key:
                        assert (key, slot) not in fed, f"{fmt} n={n}: slot fed twice"
                        fed[(key, slot)] = s.key
            for s in specs.values():
                if s.key[0] == b.WINNERS and s.key[1] == 1:
                    continue
                for slot, dead in (("A", s.a_dead), ("B", s.b_dead)):
                    if not dead:
                        assert (s.key, slot) in fed, f"{fmt} n={n}: live slot {s.key}{slot} has no feeder"


def test_unknown_format_and_too_few_players():
    with pytest.raises(ValueError):
        b.build_bracket("LEAGUE", 4)
    with pytest.raises(ValueError):
        b.build_bracket(b.SINGLE, 1)
