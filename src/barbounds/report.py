"""Run the historical panel study and export a follow-up list for four-week windows."""

import argparse
import csv
from fractions import Fraction
from pathlib import Path

from .core import Summary, review, rolling
from .data import read_panel


THRESHOLD = Fraction(1, 20)
HORIZON = 4


def percentage(value):
    return f"{float(value) * 100:.6f}"


def save(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def measure(panel):
    summary, windows, checks = [], [], []
    n = len(next(iter(panel.values()))[0])
    for width in range(1, n + 1):
        exact = baseline = certain = uncertain = excluded = queries = 0
        for symbol, (dates, bars) in sorted(panel.items()):
            plan = review(bars, width, THRESHOLD)
            queries += len(plan.inspect)
            certain += plan.verdicts.count(True)
            uncertain += plan.verdicts.count(None)
            excluded += plan.verdicts.count(False)
            for start, span in enumerate(rolling(bars, width)):
                exact += span.lower == span.upper
                baseline += span.baseline >= THRESHOLD
                if width == HORIZON:
                    windows.append({
                        "symbol": symbol, "first_week_end": dates[start],
                        "last_week_end": dates[start + width - 1],
                        "first_open_and_closes_pct": percentage(span.baseline),
                        "lower_pct": percentage(span.lower), "upper_pct": percentage(span.upper),
                        "breach_5pct": {True: "certain", None: "unresolved",
                                       False: "excluded"}[plan.verdicts[start]],
                    })
            if width == HORIZON:
                for i in plan.inspect:
                    span = Summary.single(bars[i])
                    affected = sum(flag is None and start <= i < start + width
                                   for start, flag in enumerate(plan.verdicts))
                    checks.append({
                        "symbol": symbol, "week_end": dates[i],
                        "open_cents": bars[i].open, "high_cents": bars[i].high,
                        "low_cents": bars[i].low, "close_cents": bars[i].close,
                        "within_week_lower_pct": percentage(span.lower),
                        "within_week_upper_pct": percentage(span.upper),
                        "unresolved_windows_covered": affected,
                    })
        summary.append({
            "weeks": width, "windows": certain + uncertain + excluded,
            "exact_drawdowns": exact, "baseline_breaches": baseline, "certain": certain,
            "unresolved": uncertain, "excluded": excluded, "weekly_checks": queries,
        })
    return summary, windows, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/weekly.csv"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    panel = read_panel(args.data)
    if len(panel) != 30 or len(next(iter(panel.values()))[0]) != 25:
        parser.error("the panel study requires the 30 by 25 UCI sample")
    summary, windows, checks = measure(panel)
    args.output.mkdir(parents=True, exist_ok=True)
    save(args.output / "horizons.csv", summary)
    save(args.output / "four_weeks.csv", windows)
    save(args.output / "inspect.csv", checks)
    from .plot import plot
    plot(summary, checks, args.output / "bounds.png")
    for row in summary:
        if row["weeks"] in (1, 4, 12, 25):
            print(("{weeks:2d} weeks  {windows:3d} windows  {certain:3d} certain  "
                   "{unresolved:2d} unresolved  {excluded:3d} excluded  "
                   "{weekly_checks:2d} checks").format(**row))


if __name__ == "__main__":
    main()
