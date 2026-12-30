"""Use concrete price paths as an independent check on the summaries."""

from fractions import Fraction as F
from itertools import product

import pytest

from barbounds import Bar, Summary, review, rolling


def path_drop(prices):
    """Reference implementation comparing every time-ordered pair."""
    return max(F(p - q, p) for i, p in enumerate(prices) for q in prices[i:])


def path(bars, high_first):
    points = []
    for b, flag in zip(bars, high_first, strict=True):
        middle = [b.high, b.low] if flag else [b.low, b.high]
        points.extend([b.open, *middle, b.close])
    return points


EXAMPLES = (Bar(95, 100, 90, 98), Bar(91, 92, 89, 90), Bar(90, 98, 89, 89),
            Bar(100, 100, 100, 100), Bar(105, 110, 99, 106), Bar(110, 120, 109, 118))


def test_interior_fluctuations_and_repeated_extrema_stay_in_bounds():
    b = Bar(11, 13, 10, 12)
    s = Summary.single(b)
    possible = set()
    for inside in product(range(10, 14), repeat=5):
        if min(inside) == 10 and max(inside) == 13:
            possible.add(path_drop([b.open, *inside, b.close]))
    assert len(possible) > 2
    assert (min(possible), max(possible)) == (s.lower, s.upper)


def test_join_is_associative_and_chronological():
    for a, b, c in product(map(Summary.single, EXAMPLES), repeat=3):
        assert a.then(b).then(c) == a.then(b.then(c))
    high = Summary.single(Bar(200, 200, 200, 200))
    low = Summary.single(Bar(100, 100, 100, 100))
    assert high.then(low).lower == high.then(low).upper == F(1, 2)
    assert low.then(high).lower == low.then(high).upper == 0


def test_one_pass_windows_match_enumerated_orders_and_reference_prices():
    for width in range(1, 6):
        bars = EXAMPLES + EXAMPLES[::-1]
        spans = list(rolling(iter(bars), width))
        assert len(spans) == len(bars) - width + 1
        for i, span in enumerate(spans):
            chunk = bars[i:i+width]
            draws = [path_drop(path(chunk, order)) for order in product([False, True], repeat=width)]
            assert span.lower == min(draws)
            assert span.upper == max(draws)
            assert span.baseline == path_drop([chunk[0].open, *(b.close for b in chunk)])
            assert span.baseline <= span.lower <= span.upper


def test_threshold_equality_and_shared_check():
    base = Bar(100, 100, 100, 100)
    uncertain = Bar(100, 105, 99, 103)
    fixed = Bar(100, 100, 95, 95)
    assert review([fixed], 1, F(1, 20)).verdicts == (True,)
    assert review([uncertain], 1, F(6, 105)).verdicts == (None,)
    # Flat prices at 100 after a high of 105 imply only 4.76% across bars.
    plan = review([base, uncertain, base, base], 2, F(1, 20))
    assert plan.inspect == (1,)
    assert plan.verdicts == (None, None, False)
    assert plan.resolve({1: True}) == (True, True, False)
    assert plan.resolve({1: False}) == (False, False, False)
    for invalid in ({}, {0: True}, {1: False, 2: False}, {1: 1}):
        with pytest.raises(ValueError):
            plan.resolve(invalid)


def test_each_required_position_is_necessary_and_together_they_suffice():
    bars = [Bar(100, 104, 98, 102), Bar(101, 104, 99, 103),
            Bar(100, 104, 99, 102), Bar(101, 106, 99, 103)]
    t = F(1, 20)
    plan = review(bars, 2, t)
    assert plan.inspect == (0, 3)
    for order in product([False, True], repeat=len(bars)):
        hits = {i: path_drop(path([bars[i]], [order[i]])) >= t for i in plan.inspect}
        truth = tuple(path_drop(path(bars[i:i+2], order[i:i+2])) >= t for i in range(3))
        assert plan.resolve(hits) == truth
    all_clear = {i: False for i in plan.inspect}
    for i in plan.inspect:
        assert plan.resolve(all_clear) != plan.resolve({**all_clear, i: True})


def test_several_checks_may_be_needed_for_one_window():
    # Successive lows rise enough to rule out a cross-bar breach.
    bars = [Bar(100, 104, 98, 102), Bar(102, 107, 100, 105)]
    plan = review(bars, 2, F(1, 20))
    assert plan.inspect == (0, 1)
    for x, y in product([False, True], repeat=2):
        assert plan.resolve({0: x, 1: y}) == (x or y,)


@pytest.mark.parametrize("args", [
    (10, 9, 8, 9), (9, 10, 8, 7), (1, 2, 0, 2),
    (True, 4, 1, 2), (1.0, 2, 1, 2),
])
def test_invalid_prices(args):
    with pytest.raises(ValueError):
        Bar(*args)


def test_invalid_or_empty_queries():
    assert list(rolling([], 1)) == []
    assert list(rolling(EXAMPLES, 7)) == []
    with pytest.raises(ValueError):
        list(rolling(EXAMPLES, 0))
    for width, t in [(0, F(1, 2)), (7, F(1, 2)), (1, F(0)), (1, F(1)), (1, .05)]:
        with pytest.raises(ValueError):
            review(EXAMPLES, width, t)
