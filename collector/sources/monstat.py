"""Statistical Office of Montenegro. Key: path/value in the data of the page 'Indicators', or dwelling prices/place

The page keeps its data as JSON. A path goes to an object with the times t and the values v, for example rad.neto/uk,
or to one object for each year with a list for the months, for example tur.mj.uk/noc.
"""
import datetime as dt
import json
import re
import time

import xlrd

from ..net import each

URL = "https://monstat.org/DS/POKAZATELJI/indicators.html"
DWELLINGS = "https://www.monstat.org/eng/page.php?id=320&pageid=36"
GAP = 2         # seconds between two requests, from robots.txt


def page(key):
    return DWELLINGS if key.startswith("dwelling") else URL


def fetch(keys, net):
    out = {k: LookupError("not found") for k in keys}
    prices = [k for k in keys if k.startswith("dwelling")]
    if len(prices) < len(keys):
        text = net.text(URL)
        data = json.JSONDecoder().raw_decode(text, text.index("const DM = ") + len("const DM = "))[0]
        out |= each([k for k in keys if k not in prices], lambda k: _series(data, *k.split("/")))
        time.sleep(GAP)
    if prices:                      # the address of the workbook changes with each quarter
        link = re.search(r'href="([^"]+\.xls)">\s*Data', net.text(DWELLINGS)) or re.search(r'href="([^"]*baza-podataka[^"]*\.xls)"', net.text(DWELLINGS))
        time.sleep(GAP)
        sheet = xlrd.open_workbook(file_contents=net.get(link[1])).sheet_by_name("Baza")
        rows = [sheet.row_values(i) for i in range(sheet.nrows)]
        out |= each(prices, lambda k: _prices(rows, rows[0].index(k.split("/")[1])))
    return out


def _series(data, path, name):
    for part in path.split("."):
        data = data[part]
    if "t" in data:                 # t = year * 12 + month - 1, or year * 4 + quarter - 1
        n = 12 if data["t"][0] > 12000 else 4
        points = [(dt.date(t // n, t % n * (12 // n) + 1, 1), v) for t, v in zip(data["t"], data["v"][name])]
    else:
        points = [(dt.date(int(y), i + 1, 1), v) for y, months in data.items() for i, v in enumerate(months[name])]
    return sorted((d, float(v)) for d, v in points if v is not None)


def _prices(rows, column):
    quarters = {"IQ": 1, "IIQ": 4, "IIIQ": 7, "IVQ": 10}
    return [(dt.date(int(r[0].split()[1]), quarters[r[0].split()[0]], 1), float(r[column])) for r in rows[1:] if isinstance(r[column], float)]
