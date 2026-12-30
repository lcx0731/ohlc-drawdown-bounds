from datetime import date
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import pytest

from barbounds import review, rolling
from barbounds.data import COLUMNS, cents, prepare, read_panel

DATA = Path(__file__).resolve().parents[1] / "data" / "weekly.csv"


def direct(bars, order):
    peak = 0
    numerator, denominator = 0, 1
    for bar, high_first in zip(bars, order, strict=True):
        mid = (bar.high, bar.low) if high_first else (bar.low, bar.high)
        for price in (bar.open, *mid, bar.close):
            peak = max(peak, price)
            if (peak - price) * denominator > numerator * peak:
                numerator, denominator = peak - price, peak
    return F(numerator, denominator)


def test_every_four_week_window_against_all_sixteen_orders():
    panel = read_panel(DATA)
    assert len(panel) == 30
    threshold = F(1, 20)
    windows = inspected = 0
    for dates, bars in panel.values():
        assert len(bars) == 25
        assert dates[0] == date(2011, 1, 7) and dates[-1] == date(2011, 6, 24)
        plan = review(bars, 4, threshold)
        required = set()
        for start, s in enumerate(rolling(bars, 4)):
            chunk = bars[start:start+4]
            outcomes = {order: direct(chunk, order) for order in product((0, 1), repeat=4)}
            assert (s.lower, s.upper) == (min(outcomes.values()), max(outcomes.values()))
            # A bar is essential iff flipping only its order can change the verdict.
            for order, value in outcomes.items():
                for i in range(4):
                    flipped = order[:i] + (1 - order[i],) + order[i+1:]
                    if (value >= threshold) != (outcomes[flipped] >= threshold):
                        required.add(start+i)
            windows += 1
        assert tuple(sorted(required)) == plan.inspect
        inspected += len(required)
    assert (windows, inspected) == (660, 44)


def test_no_rounding_or_silent_archive_substitution(tmp_path):
    assert cents("$10.01") == 1001
    assert cents("$5.9") == 590
    with pytest.raises(ValueError):
        cents("2.001")
    bad = tmp_path / "source.zip"
    bad.write_bytes(b"wrong data")
    with pytest.raises(ValueError, match="digest"):
        prepare(bad, tmp_path / "out.csv")


def test_reject_duplicate_or_unaligned_calendar(tmp_path):
    path = tmp_path / "table.csv"
    row = "A,2011-04-01,100,102,99,100\n"
    for other in [row, "B,2011-04-08,101,102,100,102\n"]:
        path.write_text(",".join(COLUMNS) + "\n" + row + other, encoding="utf-8")
        with pytest.raises(ValueError):
            read_panel(path)
