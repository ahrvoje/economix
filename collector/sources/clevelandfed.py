"""Cleveland Fed. Keys: month/CPI Inflation (change on the month before), year/CPI Inflation (change on a year before) and quarter/CPI Inflation
(quarterly change at an annual rate): the last nowcast that was made for each period, %; also Core CPI, PCE and Core PCE Inflation;
median/mediancpi and median/trimmedmeancpi (change on a year before, %); expected/1 and expected/10 (inflation expected for the next 1 to 30
years, model with bond yields and swaps, % a year)."""
import csv
import datetime as dt
import io
import json

import openpyxl

from ..net import each
from ..periods import parse

SITE = "https://www.clevelandfed.org/"
FILES = SITE + "-/media/files/webcharts/"


def page(key):
    return SITE + "indicators-and-data/" + {"median": "median-cpi", "expected": "inflation-expectations"}.get(key.split("/")[0], "inflation-nowcasting")


def _charts(net, kind):
    return json.loads(net.text(f"{FILES}inflationnowcasting/nowcast_{kind}.json"))      # one chart for each period


def fetch(keys, net):
    def one(k):
        kind, name = k.split("/")
        if kind == "median":
            rows = csv.DictReader(io.StringIO(net.text(FILES + "mediancpi/mediancpi_chartdata.csv")))
            return sorted((parse(r["date"]), float(r[name])) for r in rows if r[name])
        if kind == "expected":      # the workbook has fractions, the charts on the page show %
            book = openpyxl.load_workbook(io.BytesIO(net.get(FILES + "inflationexpectations/inflation-expectations.xlsx")), read_only=True, data_only=True)
            rows = list(book["Expected Inflation"].iter_rows(values_only=True))
            col = next(i for i, c in enumerate(rows[0]) if str(c).strip() == f"{name} year Expected Inflation")
            return sorted((r[0].date(), r[col] * 100) for r in rows[1:] if isinstance(r[0], dt.datetime) and isinstance(r[col], float))
        out = []
        for c in _charts(net, kind):
            values = [x["value"] for s in c["dataset"] if s["seriesname"] == name for x in s["data"] if x.get("value")]
            if values:
                out.append((parse(c["chart"]["subcaption"].replace(":", "-")), float(values[-1])))
        if not out:
            raise LookupError("no data for this key")
        return sorted(out)
    return each(keys, one, 4)


def vintages(keys, net):
    found = each([k for k in keys if k.split("/")[0] in ("month", "quarter", "year")], lambda k: parse(_charts(net, k.split("/")[0])[-1]["chart"]["_comment"]), 3)
    return {k: d for k, d in found.items() if isinstance(d, dt.date)}
