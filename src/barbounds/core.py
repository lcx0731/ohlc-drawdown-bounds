"""Price-only drawdown bounds for positive integer prices in common units."""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction


def _drop(peak: int, trough: int) -> Fraction:
    return Fraction(max(0, peak - trough), peak)


@dataclass(frozen=True, slots=True)
class Bar:
    open: int
    high: int
    low: int
    close: int

    def __post_init__(self):
        if any(type(x) is not int or x <= 0 for x in (self.open, self.high, self.low, self.close)):
            raise ValueError("prices must be positive integers")
        if not (self.low <= self.open <= self.high and self.low <= self.close <= self.high):
            raise ValueError("open and close must lie inside the bar")


@dataclass(frozen=True, slots=True)
class Summary:
    high: int
    low: int
    lower: Fraction
    upper: Fraction
    first_open: int
    max_close: int
    min_close: int
    close_drop: Fraction

    @classmethod
    def single(cls, bar: Bar) -> "Summary":
        o, h, l, c = bar.open, bar.high, bar.low, bar.close
        return cls(h, l, max(_drop(o, l), _drop(h, c)), _drop(h, l), o, c, c, Fraction(0))

    def then(self, right: "Summary") -> "Summary":
        """Concatenate two consecutive spans in chronological order."""
        cross = _drop(self.high, right.low)
        return Summary(
            max(self.high, right.high), min(self.low, right.low),
            max(self.lower, right.lower, cross), max(self.upper, right.upper, cross),
            self.first_open, max(self.max_close, right.max_close),
            min(self.min_close, right.min_close),
            max(self.close_drop, right.close_drop, _drop(self.max_close, right.min_close)),
        )

    @property
    def baseline(self) -> Fraction:
        """Observe only the first open and all closes, on the same time span."""
        return max(self.close_drop, _drop(self.first_open, self.min_close))


def rolling(bars: Iterable[Bar], width: int) -> Iterator[Summary]:
    """Stream complete windows in amortized constant merges per input bar."""
    if type(width) is not int or width < 1:
        raise ValueError("width must be a positive integer")
    # The back stack holds each item and its chronological prefix. The front
    # stack holds suffixes with the oldest remaining item at the top.
    back: list[tuple[Summary, Summary]] = []
    front: list[Summary] = []
    for bar in bars:
        if len(back) + len(front) == width:
            if not front:
                while back:
                    item, _ = back.pop()
                    front.append(item.then(front[-1]) if front else item)
            front.pop()
        item = Summary.single(bar)
        back.append((item, back[-1][1].then(item) if back else item))
        if len(back) + len(front) == width:
            yield front[-1].then(back[-1][1]) if front else back[-1][1]


@dataclass(frozen=True, slots=True)
class Plan:
    width: int
    threshold: Fraction
    verdicts: tuple[bool | None, ...]  # one per window start, None means unresolved
    inspect: tuple[int, ...]  # zero-based bar positions in the original sequence

    def resolve(self, hits: Mapping[int, bool]) -> tuple[bool, ...]:
        """Supply within-bar breach indicators at exactly the requested positions."""
        if set(hits) != set(self.inspect) or any(type(v) is not bool for v in hits.values()):
            raise ValueError("provide one Boolean per requested position")
        prefix = [0]
        for i in range(len(self.verdicts) + self.width - 1):
            prefix.append(prefix[-1] + hits.get(i, False))
        return tuple(
            flag if flag is not None else prefix[start + self.width] > prefix[start]
            for start, flag in enumerate(self.verdicts)
        )


def review(bars: Sequence[Bar], width: int, threshold: Fraction) -> Plan:
    """Identify the smallest fixed set of within-bar checks resolving every window."""
    if not isinstance(threshold, Fraction) or not 0 < threshold < 1:
        raise ValueError("threshold must be a Fraction strictly between zero and one")
    if type(width) is not int or not 1 <= width <= len(bars):
        raise ValueError("width must fit at least one complete window")
    covered = [0] * (len(bars) + 1)
    verdicts = []
    for start, span in enumerate(rolling(bars, width)):
        if span.lower >= threshold:
            verdicts.append(True)
        elif span.upper < threshold:
            verdicts.append(False)
        else:
            verdicts.append(None)
            covered[start] += 1
            covered[start + width] -= 1

    positions = []
    depth = 0
    for i, bar in enumerate(bars):
        depth += covered[i]
        if depth and _drop(bar.high, bar.low) >= threshold:
            positions.append(i)
    return Plan(width, threshold, tuple(verdicts), tuple(positions))
