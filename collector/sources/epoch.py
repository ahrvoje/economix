"""Epoch AI. The files are lists of models, chips, data centres and company reports, so this module makes the totals:
chips/<designer>       computing power of the AI chips sold in a complete quarter, in units of one Nvidia H100
power/<country|World>  power of the AI data centres that Epoch follows, in MW; months in the future are planned capacity
capability/<country>   best score of the Epoch Capabilities Index until that month
training/compute       largest training run until that month, in FLOP
revenue/<company>      revenue of the full company at yearly rate, in USD, as reported"""
import csv
import datetime as dt
import io
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://epoch.ai/data/"
FILES = {"chips": "ai_chip_sales_timelines_by_chip.csv", "power": "data_centers/data_center_timelines.csv", "capability": "eci_scores.csv",
         "training": "all_ai_models.csv", "revenue": "ai_companies_revenue_reports.csv"}
PAGE = {"chips": "ai-chip-sales", "power": "ai-data-centers", "capability": "eci", "training": "ai-models", "revenue": "ai-companies"}


def page(key):
    return URL + PAGE[key.split("/")[0]]


def _months(first, last):
    d = first.replace(day=1)
    while d <= last:
        yield d
        d = (d + dt.timedelta(32)).replace(day=1)


def _best(rows):
    """Record until each month, up to the current month."""
    rows, out, best = sorted(rows), [], None
    for m in _months(rows[0][0], dt.date.today()):
        now = [v for d, v in rows if d < (m + dt.timedelta(32)).replace(day=1)]
        best = max(now)
        out.append((m, best))
    return out


def fetch(keys, net):
    def table(name):
        return list(csv.DictReader(io.StringIO(net.text(URL + name))))

    def one(k):
        kind, who = k.split("/", 1)
        rows = table(FILES[kind])
        if kind == "chips":
            total = defaultdict(float)
            for r in rows:
                if r["Chip manufacturer"] == who and not r["Incomplete"]:
                    total[parse(r["End date"])] += float(r["Compute estimate in H100e (median)"])
            return sorted(total.items()) or LookupError("no data for this key")
        if kind == "power":
            land = {r["Name"]: r["Country"] for r in table("data_centers/data_centers.csv")}
            rows = sorted((parse(r["Date"]), r["Data center"], float(r["Power (MW)"])) for r in rows if r["Power (MW)"] and who in ("World", land[r["Data center"]]))
            out = []
            for m in _months(dt.date(2023, 1, 1), rows[-1][0]):
                out.append((m, sum({name: v for d, name, v in rows if d < (m + dt.timedelta(32)).replace(day=1)}.values())))
            return out
        if kind == "capability":
            return _best((parse(r["date"]), float(r["eci"])) for r in rows if r["eci"] and who in r["Country (of organization)"].split(","))
        if kind == "training":
            return _best((parse(r["Publication date"]), float(r["Training compute (FLOP)"])) for r in rows if r["Training compute (FLOP)"] and r["Publication date"])
        return sorted({parse(r["Date"]): float(r["Annualized revenue (USD)"]) for r in rows
                       if r["Company"] == who and r["Scope"] == "Full company" and r["Date"] and r["Annualized revenue (USD)"]}.items()) or LookupError("no data for this key")
    return each(keys, one)
