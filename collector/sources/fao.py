"""FAO, food prices and cereal balance. Keys: price/COLUMN (monthly index, 2014-2016=100), for example price/Food Price Index, price/Oils;
cereals/COLUMN (world, one value for each season; 2025/26 is the year 2026), for example cereals/World stock-to-use ratio.
The newest season is a forecast: it is only in cereals/COLUMN/forecast. The addresses of the files change, so they are read from the pages."""
import csv
import datetime as dt
import io
import re

import openpyxl

from ..periods import parse

INDEX, BALANCE = "https://www.fao.org/worldfoodsituation/foodpricesindex/en/", "https://www.fao.org/worldfoodsituation/csdb/en/"


def page(key):
    return INDEX if key.startswith("price") else BALANCE


def _file(net, url, pattern):
    return net.get(re.search(rf'href="([^"]*{pattern}[^"]*)"', net.text(url))[1].replace("&amp;", "&"))


def _prices(net):
    rows = list(csv.reader(io.StringIO(_file(net, INDEX, r"food_price_indices_data[^\"]*\.csv").decode("utf-8-sig"))))
    head = next(r for r in rows if r[0] == "Date")
    return {f"price/{n}": [(parse(r[0]), float(r[c])) for r in rows if re.fullmatch(r"\d{4}-\d\d", r[0]) and r[c]] for c, n in enumerate(head) if c and n}


def _cereals(net):
    """The first table of the sheet is the world market of all cereals."""
    rows = list(openpyxl.load_workbook(io.BytesIO(_file(net, BALANCE, r"csdb-data[^\"]*\.xlsx")), data_only=True)["CSDB data"].iter_rows(values_only=True))
    top = next(i for i, r in enumerate(rows) if r[0] == "WORLD CEREAL MARKET")
    head = [re.sub(r"\s*\d/$", "", str(v or "")) for v in rows[top + 1]]
    seasons = []
    for r in rows[top + 3:]:
        if not re.fullmatch(r"\d{4}/\d\d", str(r[0])):
            break
        seasons.append((dt.date(int(r[0][:4]) + 1, 1, 1), r))
    out = {}
    for c, n in enumerate(head):
        if n:
            points = [(d, float(r[c])) for d, r in seasons]
            out[f"cereals/{n}"], out[f"cereals/{n}/forecast"] = points[:-1], points[-1:]
    return out


def fetch(keys, net):
    found = {}
    for part, load in (("price", _prices), ("cereals", _cereals)):
        wanted = [k for k in keys if k.startswith(part)]
        if wanted:
            try:
                got = load(net)
            except Exception as e:          # one page must not stop the other
                got = dict.fromkeys(wanted, e)
            found |= got
    return {k: found.get(k) or LookupError("no data for this key") for k in keys}


def vintages(keys, net):
    """The date on which FAO published the forecast"""
    d, m, y = re.search(r"Release date(?:<[^>]*>|[\s:])*(\d\d)/(\d\d)/(\d{4})", net.text(BALANCE)).groups()
    return dict.fromkeys(keys, dt.date(int(y), int(m), int(d)))
