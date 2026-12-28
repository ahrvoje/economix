"""Magyar Nemzeti Bank (Hungary). Key: file/column. Daily: bubor/3m (interbank fixing), birs/10y (interest rate swap fixing), hufonia/rate and
hufonia/turnover (overnight, HUF mn). Each month: benchmark/10y (government bond yield of the debt agency at the end of the month).
base_rate is a list of changes since 2000: each day has the rate of the last change."""
import datetime as dt
import re
from itertools import pairwise

import xlrd

from ..net import each
from ..periods import DAY

URLS = {"bubor": "https://www.mnb.hu/letoltes/bubor2.xls", "birs": "https://www.mnb.hu/letoltes/birs.xls", "hufonia": "https://www.mnb.hu/letoltes/hufonia.xls",
        "benchmark": "https://statisztika.mnb.hu/timeseries/en0904_benchmark.xls"}
BASE_RATE = "https://www.mnb.hu/en/jegybanki_alapkamat_alakulasa?datefrom=01/01/2000&datetill={:%d/%m/%Y}&order=1"
MONTHS = "January February March April May June July August September October November December".split()
UNITS = (("m", "hó|month"), ("y", "év|year"), ("w", "hét|week"))


def page(key):
    return URLS.get(key.split("/")[0], BASE_RATE.split("?")[0])


def _column(text):
    """3 hó, 3months, 3-month -> 3m"""
    t = str(text).strip()
    if n := re.match(r"\d+", t):
        return next((n[0] + u for u, names in UNITS if re.search(names, t)), "")
    return {"O/N": "on", "HUFONIA": "rate"}.get(t, "turnover" if t.startswith("Turnover") else "")


def _month(text, before):
    """The file has the year only at the first month of a year."""
    name, *year = str(text).split()
    if name not in MONTHS:
        return None
    m = MONTHS.index(name) + 1
    return dt.date(int(year[0]) if year else before.year + (m <= before.month), m, 1)


def _base_rate(net):
    today = dt.date.today()
    rows = re.findall(r"<td[^>]*>\s*(\d+ [A-Z][a-z]+ \d{4})\s*</td>\s*<td[^>]*>\s*([\d.]+)%", net.text(BASE_RATE.format(today)))
    steps = sorted((dt.datetime.strptime(d, "%d %B %Y").date(), float(v)) for d, v in rows) + [(today + DAY, 0)]
    return [(d + DAY * n, v) for (d, v), (end, _) in pairwise(steps) for n in range((end - d).days)] or LookupError("the page has no list of changes")


def fetch(keys, net):
    def one(k):
        if k == "base_rate":
            return _base_rate(net)
        file, column = k.split("/")
        out, at, last = {}, None, None
        for s in xlrd.open_workbook(file_contents=net.get(URLS[file])).sheets():
            for r in range(s.nrows):
                row = s.row_values(r)
                if column in (names := [_column(x) for x in row[1:]]):
                    at = names.index(column) + 1
                    continue
                if file == "benchmark":
                    last = day = _month(row[0], last) if row[0] else None
                else:
                    day = dt.date(1899, 12, 30) + dt.timedelta(row[0]) if isinstance(row[0], float) and row[0] > 30000 else None
                if day and at and at < len(row) and isinstance(row[at], float):
                    out[day] = row[at]
        return sorted(out.items())
    return each(keys, one, 4)
