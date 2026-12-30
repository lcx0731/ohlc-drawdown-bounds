"""Convert UCI dataset 312 to a small, ordered table of weekly OHLC prices."""

import argparse
import csv
from datetime import date, datetime
from decimal import Decimal
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from .core import Bar

DIGEST = "08ad8e30915f071b46f6f5bef2b1ccdfe70aacfa31aee116117048ad2adec0bf"
COLUMNS = ("stock", "week_end", "open_cents", "high_cents", "low_cents", "close_cents")


def cents(value: str) -> int:
    number = Decimal(value.strip().removeprefix("$")) * 100
    if not number.is_finite() or number != int(number):
        raise ValueError("expected a whole number of cents")
    return int(number)


def prepare(archive: Path, output: Path):
    raw = archive.read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("unexpected archive digest, use UCI dataset 312")
    rows = []
    with ZipFile(BytesIO(raw)) as source, source.open("dow_jones_index.data") as stream:
        for row in csv.DictReader(TextIOWrapper(stream, encoding="utf-8-sig")):
            week = datetime.strptime(row["date"], "%m/%d/%Y").date()
            values = [cents(row[k]) for k in ("open", "high", "low", "close")]
            Bar(*values)
            rows.append((row["stock"], week.isoformat(), *values))
    if len(rows) != 750 or len({r[:2] for r in rows}) != len(rows):
        raise ValueError("unexpected count or duplicate symbol and date")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(sorted(rows))


def read_panel(path: Path):
    panel = {}
    with path.open(encoding="utf-8", newline="") as f:
        rows = csv.reader(f)
        if tuple(next(rows, ())) != COLUMNS:
            raise ValueError("unexpected OHLC columns")
        for symbol, label, o, h, l, c in rows:
            week = date.fromisoformat(label)
            dates, bars = panel.setdefault(symbol, ([], []))
            if not symbol or (dates and week <= dates[-1]):
                raise ValueError("expected strictly increasing dates within each symbol")
            dates.append(week)
            bars.append(Bar(int(o), int(h), int(l), int(c)))
    if not panel or len({tuple(dates) for dates, _ in panel.values()}) != 1:
        raise ValueError("expected nonempty aligned histories")
    return panel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.archive, args.output)
