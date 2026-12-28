"""US Bureau of Economic Analysis, workbooks for trade and vehicle sales. Keys: trade/GROUP/ITEM from table 1 of the monthly trade release
(Balance, Exports, Imports; Total, Goods, Services; million USD, seasonally adjusted, balance of payments basis),
services/Travel and other exports of services from table 2, and vehicles/Light Total or vehicles/Total (sales, million a year, seasonally adjusted)."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

TRADE = "https://www.bea.gov/data/intl-trade-investment/international-trade-goods-and-services"
VEHICLES = "https://apps.bea.gov/national/xls/gap_hist.xlsx"


def page(key):
    return "https://www.bea.gov/data/gdp/gross-domestic-product" if key.startswith("vehicles") else TRADE


def _clean(name):
    return re.sub(r" *\d*$", "", " ".join(str(name or "").split()))      # 'Goods 1' -> 'Goods': the number of a note


def _rows(net, url, sheet):
    return list(openpyxl.load_workbook(io.BytesIO(net.get(url)), read_only=True, data_only=True)[sheet].iter_rows(values_only=True))


def _trade(net, sheet):
    """{column name: column}, rows. Table 1 has groups of three columns, and the name of a group stands above one of the three."""
    link = re.search(r'href="(?:https://www.bea.gov)?(/[^"]+/trad\d{4}-time-series\.xlsx)"', net.text(TRADE))[1]      # new name each month
    rows = _rows(net, "https://www.bea.gov" + link, sheet)
    n = next(i for i, r in enumerate(rows) if r[0] == "Period")
    if sheet == "Table 2":
        return {_clean(c): i for i, c in enumerate(rows[n])}, rows
    cols = {}
    for first in (i for i, c in enumerate(rows[n + 1]) if _clean(c) == "Total"):
        group = next(_clean(c) for c in rows[n][first:first + 3] if c)
        cols.update({f"{group}/{_clean(rows[n + 1][i])}": i for i in range(first, first + 3)})
    return cols, rows


def fetch(keys, net):
    def one(k):
        kind, name = k.split("/", 1)
        if kind == "vehicles":
            rows = _rows(net, VEHICLES, "Table 6")
            col = next(i for r in rows for i, c in enumerate(r) if _clean(c).startswith(f"{name} -- seasonally adjusted"))
            return [(dt.datetime.strptime(f"{r[0]} {r[1]}", "%B %Y").date(), float(r[col])) for r in rows if isinstance(r[1], int | float) and isinstance(r[col], int | float)]
        cols, rows = _trade(net, "Table 1" if kind == "trade" else "Table 2")
        months = ((re.match(r"\d{4} [A-Z][a-z]{2}\b", str(r[0])), r[cols[name]]) for r in rows)      # '2026 Sep (R)'
        return sorted((dt.datetime.strptime(m[0], "%Y %b").date(), float(v)) for m, v in months if m)
    return each(keys, one, 4)
