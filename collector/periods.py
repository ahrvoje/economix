"""Time scales: one way to read a period, name it and place it on the shared axes."""
import datetime as dt
import re
from bisect import bisect_left
from collections import defaultdict

SCALES = ("1d", "1w", "1m", "1q", "1y")
POINTS = 100
DAY = dt.timedelta(days=1)


def in_force(changes, today):
    """Daily rates from a table of changes by effective date."""
    d, out = min(changes), []
    while d <= today:
        if d in changes:
            rate = changes[d]
        out.append((d, rate))
        d += DAY
    return out


def parse(text):
    """Any published period text -> a date inside that period."""
    t = str(text).strip()
    if m := re.fullmatch(r"(\d{4})-?W(\d{1,2})", t):
        return dt.date.fromisocalendar(int(m[1]), int(m[2]), 5)
    if m := re.fullmatch(r"(\d{4})-?Q([1-4])", t):
        return dt.date(int(m[1]), int(m[2]) * 3 - 2, 1)
    if m := re.fullmatch(r"(\d{4})-?S([12])", t):
        return dt.date(int(m[1]), int(m[2]) * 6 - 5, 1)
    if m := re.fullmatch(r"(\d{4})(?:-|M|-M)(\d{1,2})", t):
        return dt.date(int(m[1]), int(m[2]), 1)
    if re.fullmatch(r"\d{4}", t):
        return dt.date(int(t), 1, 1)
    if re.fullmatch(r"\d{8}", t):
        return dt.date(int(t[:4]), int(t[4:6]), int(t[6:]))
    return dt.date.fromisoformat(t[:10])


def label(scale, d):
    """The name of the period that contains date d. A week is named by its Friday."""
    if scale == "1d":
        return d.isoformat()
    if scale == "1w":
        return (d + DAY * (4 - d.weekday())).isoformat()
    if scale == "1m":
        return f"{d.year}-{d.month:02d}"
    if scale == "1q":
        return f"{d.year}-Q{(d.month + 2) // 3}"
    if scale == "1y":
        return str(d.year)
    raise ValueError(f"unknown scale {scale!r}")


def end_of(scale, d):
    """The last day of the period that contains date d."""
    if scale == "1d":
        return d
    if scale == "1w":
        return d + DAY * (6 - d.weekday())
    months = {"1m": 1, "1q": 3, "1y": 12}[scale]
    first = d.year * 12 + (d.month - 1) // months * months + months
    return dt.date(first // 12, first % 12 + 1, 1) - DAY


def axis(scale, today):
    """The last POINTS periods, up to the one that contains today. The daily axis has weekdays only."""
    out, d = [], today
    while len(out) < POINTS:
        if scale != "1d" or d.weekday() < 5:
            out.append(label(scale, d))
        if scale == "1d":
            d -= DAY
        elif scale == "1w":
            d -= DAY * 7
        else:
            d = end_of(scale, d).replace(day=1)
            back = {"1m": 1, "1q": 3, "1y": 12}[scale]
            m = d.year * 12 + d.month - 1 - back
            d = dt.date(m // 12, m % 12 + 1, 1)
    return out[::-1]


def axes(today):
    return {s: axis(s, today) for s in SCALES}


_PARTS = {("1m", "1q"): 3, ("1m", "1y"): 12, ("1q", "1y"): 4}


def _start_of(scale, d):
    """The first day of the period that contains date d."""
    e = end_of(scale, d)
    return e - DAY * 6 if scale == "1w" else dt.date(e.year, e.month - {"1m": 0, "1q": 2, "1y": 11}[scale], 1)


def _complete(points, freq, scale, b, agg):
    """True if the points b are all that will exist for their period. A sum needs each part. An average
    can miss up to a third of the parts, because some months are never published (US consumer prices, October 2025)."""
    first, last = points[0][0], points[-1][0]
    start, end = _start_of(scale, b[0][0]), end_of(scale, b[0][0])

    def enough(parts):
        return len(b) == parts or agg == "avg" and 3 * len(b) >= 2 * parts

    if freq == "1w" and len(points) > 4 and {d.day for d, _ in points[-20:]} == {7, 14, 21, 28}:
        # A fixed four-week calendar uses day 28 for the last week even in longer months.
        return last >= end.replace(day=28) and enough({"1m": 4, "1q": 12, "1y": 48}[scale])
    if parts := _PARTS.get((freq, scale)):
        return end_of(freq, last) >= end and enough(parts)
    usual = {d.weekday() for d, _ in points[-20:]}          # the days of the week on which this series has values
    if any((d + DAY * k).weekday() in usual for d, n in ((start, (first - start).days), (last + DAY, (end - last).days)) for k in range(n)):
        return False
    weeks, extra = divmod((end - start).days + 1, 7)
    needed = weeks * len(usual) + sum((start.weekday() + k) % 7 in usual for k in range(extra))
    return enough(needed)


def resample(points, freq, agg, axs):
    """Sorted (date, value) points -> values for each scale that is not finer than freq.

    Lists are aligned to the end of the axis; leading empty values are removed.
    A sum or an average exists only for a complete period.
    """
    out = {}
    for scale in SCALES[SCALES.index(freq):]:
        buckets = defaultdict(list)
        start = parse(axs[scale][0])
        if scale == "1w":
            start = _start_of(scale, start)
        for d, v in points[bisect_left(points, (start,)):]:
            buckets[label(scale, d)].append((d, v))
        values = []
        for name in axs[scale]:
            b = buckets.get(name)
            if not b:
                values.append(None)
            elif scale == freq or agg == "last":
                values.append(b[-1][1])
            elif _complete(points, freq, scale, b, agg):
                total = sum(v for _, v in b)
                values.append(total if agg == "sum" else total / len(b))
            else:
                values.append(None)
        while values and values[0] is None:
            values.pop(0)
        if values:
            out[scale] = values
    return out
