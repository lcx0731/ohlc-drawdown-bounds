# What can weekly prices tell us about maximum drawdown?

A stock opens at $19.53, visits $19.45 and $21.46, and closes at $21.46.
Did it fall at least 5% from a previous peak? **The order matters.**
Two price paths consistent with this Intel bar have maximum drawdowns
of 0.41% and 9.37%.

This project computes the smallest and largest possible drawdown from
open, high, low and close (OHLC) bars. It also identifies exactly which
weeks need finer price data to settle a threshold question across
overlapping windows.

![Two possible paths for one INTC bar and the range of 5 percent breach rates across window lengths](results/bounds.png)

## What the weekly data establish

The example uses all 750 stock-weeks in the UCI Dow Jones Index dataset.
A window starts fresh at its first open. A breach means a decline of
**at least 5%** from an earlier price in that window. The baseline observes
only the first open and each weekly close.

| Window | Stock windows | Baseline breaches | Certain | Unresolved | Excluded | Stock-weeks to check |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 week | 750 | 15 | 60 | 86 | 604 | 86 |
| 4 weeks | 660 | 166 | 388 | 77 | 195 | 44 |
| 12 weeks | 420 | 270 | 402 | 13 | 5 | 7 |
| 25 weeks | 30 | 28 | 30 | 0 | 0 | 0 |

For four-week windows, the baseline misses **at least 222 breaches**.
The OHLC bars imply between 388 and 465 breaches, or 58.8% to 70.5% of
the 660 windows. Both totals are attainable across the panel at once.
The precise drawdown is identified in 404 windows, while the yes/no
decision is identified in 583.

For example, the four INTC bars ending April 15 through May 6, 2011
give a baseline of 1.59% and a feasible range of 3.71% to 9.37%. The
figure shows the week ending April 21 that drives the uncertainty.
The two illustrated paths are hypothetical. The source omits their
actual intraweek order.

- [All 25 horizons](results/horizons.csv) count breaches and follow-up checks.
- [All four-week windows](results/four_weeks.csv) give both endpoints and a verdict.
- [The 44 stock-weeks to inspect](results/inspect.csv) identify the dates and
  the number of unresolved windows each one affects.

## Reproduce

Use Python 3.11–3.13 in a POSIX shell from the repository root. The
prepared data are included. Tests and analysis run offline after installation.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps .
python -m pip check
python -m pytest -q
bar-study --output reproduced
cmp results/horizons.csv reproduced/horizons.csv
cmp results/four_weeks.csv reproduced/four_weeks.csv
cmp results/inspect.csv reproduced/inspect.csv
```

Successful comparisons are silent. The report also writes
`reproduced/bounds.png`. To regenerate the input from the original archive
and check it against the included table, run the optional commands below.

```sh
curl --fail --location --retry 3 --output .uci.zip \
  'https://archive.ics.uci.edu/static/public/312/dow+jones+index.zip'
python -m barbounds.data .uci.zip reproduced/weekly.csv
cmp data/weekly.csv reproduced/weekly.csv
```

### Use the solver on a small example

```python
from fractions import Fraction
from barbounds import Bar, review, rolling

# Synthetic integer prices in common units, in open/high/low/close order.
flat = Bar(100, 100, 100, 100)
bars = [flat, Bar(100, 105, 99, 103), flat, flat]
first = next(rolling(bars, width=2))
assert (first.lower, first.upper) == (Fraction(2, 105), Fraction(6, 105))

plan = review(bars, width=2, threshold=Fraction(1, 20))
assert plan.verdicts == (None, None, False)
assert plan.inspect == (1,)  # one zero-based index shared by two windows
assert plan.resolve({1: True}) == (True, True, False)
assert plan.resolve({1: False}) == (False, False, False)
```

## Why the bounds are sharp

Write `drop(p, q) = max(0, 1 - q/p)` for positive prices. Maximum
drawdown is the largest drop over ordered pairs of observations.

1. **One bar.** The open precedes the low and the high precedes the close,
   allowing equality in time. The larger of those two drops is unavoidable.
   The path open → low → high → close attains it. The path open → high →
   low → close attains the upper bound `drop(high, low)`. Repeated visits
   and intermediate prices cannot exceed that bound.
2. **Two consecutive spans.** A peak and trough either lie in one span or
   cross the boundary. The largest crossing drop is always
   `drop(left.high, right.low)`. Take the maximum of this value and the
   two lower bounds, then repeat with the two upper bounds. Choosing the
   low-first path everywhere realizes every lower bound simultaneously.
   The high-first paths do the same for all upper bounds.
3. **Rolling windows.** Joining summaries preserves chronological order and
   is associative. The [streaming implementation](src/barbounds/core.py)
   uses two stacks of summaries. Each bar enters once, transfers at most
   once and exits once. Computing all windows at one width takes O(n)
   merges and O(width) working memory. The separate review plan stores
   O(n) verdicts and coverage counts. Integer prices and exact fractions
   keep threshold decisions independent of display rounding.

### Why exactly 44 checks?

For an unresolved window, no cross-week decline reaches the threshold.
A breach must occur within a week. Request one Boolean per stock-week
whose high-to-low drop reaches 5% and that belongs to an unresolved
window. The Boolean states whether **any** ordered peak and trough inside
that week breached 5%. Simply knowing which extreme was reached first
can miss a later decline.

These checks suffice because an unresolved window breaches exactly when
at least one of its requested weeks breaches. Each check is also necessary
in the worst case. Start with every week on its low-first path. Switching
only one requested week to its high-first path changes at least one
unresolved verdict and leaves all other weekly checks unchanged.
This minimality applies to a fixed set of individual weekly checks.
An adaptive process may stop early after observing a breach.

The [panel tests](tests/test_panel.py) enumerate all 16 extreme orders
per four-week window, covering 10,560 paths. They independently identify
every week whose order can change a verdict. [Additional tests](tests/test_core.py)
cover repeated extrema, boundary gaps, equality at the threshold, stack
transfers and completion of the review plan.

## Data and limitations

Michael Brown (2013), [Dow Jones Index](https://doi.org/10.24432/C5788V),
UCI Machine Learning Repository. The [prepared data](data/README.md)
retain the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license.
The [MIT License](LICENSE) covers the code.

These are individual stock prices from January to June 2011. The analysis
uses prices as reported, with no dividend adjustment or reconstruction
of trading times. Windows overlap, and the bounds describe path ambiguity.
They carry no probability or confidence level. The 5% threshold is
illustrative. The 44 finer histories have not been obtained.

**For educational purposes only. This project does not provide investment advice.**
