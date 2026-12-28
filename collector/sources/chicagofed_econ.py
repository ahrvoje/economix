"""Chicago Fed, data on the economy. Keys: cfnai/CFNAI, cfnai/CFNAI_MA3 and cfnai/DIFFUSION (national activity index); carts/Weekly Index of
Retail Trade (sales without motor vehicles, million USD a month, 4 values a month); labor/hiring_rate_uw and labor/layoffs_other_seps (%);
unemployment (forecast of the official unemployment rate of the month, made before its release)."""
import csv
import datetime as dt
import io

import openpyxl

from ..net import each

SITE = "https://api.data.chicagofed.org/"
FILES = {"cfnai": ("CFNAI/cfnai-data-series-csv.csv", "%Y/%m"), "carts": ("CARTS/retail-and-food-services-sales-ex-auto-csv.csv", "%m/%d/%Y")}
PAGE = {"cfnai": "cfnai/current-data", "carts": "carts/current-data"}


def page(key):
    return "https://www.chicagofed.org/research/data/" + PAGE.get(key.split("/")[0], "chicago-fed-labor-market-indicators/latest-release")


def _labor(net, sheet):
    book = openpyxl.load_workbook(io.BytesIO(net.get(SITE + "CFLMI/chi-labor-market-indicators.xlsx")), read_only=True, data_only=True)
    rows = list(book[sheet].iter_rows(values_only=True))
    n = next(i for i, r in enumerate(rows) if r[0] == "date")
    return [dict(zip(rows[n], r)) for r in rows[n + 1:] if isinstance(r[0], dt.datetime)]


def fetch(keys, net):
    def one(k):
        kind, _, column = k.partition("/")
        if kind == "unemployment":
            rows = _labor(net, "2. Chicago Fed Real-Time UR")
            return sorted((r["date"].date(), float(r["forecast50a"] if r["forecast50f"] is None else r["forecast50f"])) for r in rows)
        if kind == "labor":
            return sorted((r["date"].date(), float(r[column])) for r in _labor(net, "1. Rates") if r[column] is not None)
        path, form = FILES[kind]
        rows = csv.DictReader(io.StringIO(net.text(SITE + path)))
        return sorted((dt.datetime.strptime(r["Date"], form).date(), float(r[column])) for r in rows if r[column] not in ("", "NaN"))
    return each(keys, one, 4)


def vintages(keys, net):
    found = each([k for k in keys if k == "unemployment"], lambda k: dt.datetime.strptime(net.text(SITE + "CFLMI/release-date.txt").strip(), "%B %d, %Y").date())
    return {k: d for k, d in found.items() if isinstance(d, dt.date)}
