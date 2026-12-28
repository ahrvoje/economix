"""500metrics. US unemployment at ages 20 to 24 and the private wage index. Keys are page names."""
import csv
import datetime as dt
import html
import io
import itertools
import json
import re

from ..net import each
from ..periods import parse

ROOT = "https://500metrics.com/"
RECENT_ONLY = True       # The unemployment chart shows the last five years.


def page(key):
    return ROOT + key


def fetch(keys, net):
    def one(k):
        headers = {"User-Agent": "economix/1.0 (personal dashboard)"}
        if k == "employment-cost-index":
            text = net.text(ROOT + "data/csv/" + k + ".csv", headers=headers)
            return [(parse(r["quarter"]), float(r["value"])) for r in csv.DictReader(io.StringIO(text))
                    if r["line"] == "Private, wages and salaries" and r["value"]]
        text = net.text(page(k), headers=headers)
        for item in re.findall(' data-kit-view="([^"]+)"', text):
            if "Age 20 to 24" not in item:
                continue
            chart = json.loads(html.unescape(item))
            line = next(s for s in chart["s"] if s["n"] == "Age 20 to 24")
            # The first date counts days from 1970. Each later number counts days from the preceding point.
            days = (dt.date(1970, 1, 1) + dt.timedelta(days=n) for n in itertools.accumulate(chart["d"]))
            return [(d.replace(day=1), float(v)) for d, v in zip(days, line["v"], strict=True) if v is not None]
        raise LookupError("missing unemployment rate for age 20 to 24")
    return each(keys, one, 1)
