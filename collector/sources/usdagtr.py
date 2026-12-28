"""US Department of Agriculture, tables of the Grain Transportation Report. Keys: price/GRAIN/PORT, export price of grain at a port each week,
USD for one bushel (Corn/Gulf, Soybean/Gulf, HRW/Gulf for hard red winter wheat, HRS/Portland for hard red spring wheat);
vessel/Gulf and vessel/PNW, ocean freight for grain to Japan each month from the Gulf or the Pacific Northwest, USD for one tonne.
The files are on the website of the department. The Open Ag Transport API also publishes the two vessel rates."""
import datetime as dt
import io
import re
from collections import defaultdict

import openpyxl

URL = "https://www.ams.usda.gov/sites/default/files/media/"


def page(key):
    return "https://www.ams.usda.gov/services/transportation-analysis/gtr-datasets"


def _rows(net, file):
    sheet = openpyxl.load_workbook(io.BytesIO(net.get(URL + file)), read_only=True, data_only=True).worksheets[0]
    return [(r + (None,) * 5)[:5] for r in sheet.iter_rows(values_only=True)]


def _prices(net):
    """The date stands only in the first row of each week."""
    out, day = defaultdict(dict), None
    for date, grain, route, _, price in _rows(net, "GTRTable2A_B.xlsx"):
        day = date.date() if isinstance(date, dt.datetime) else day
        if day and isinstance(price, (int, float)):
            out[f"price/{grain}/{re.split('[-–]+', route)[-1]}"][day] = float(price)
    return {k: sorted(v.items()) for k, v in out.items()}


def _vessels(net):
    """The months follow each other from January 1996. Their names have many forms, so the position gives the date, and the newest name is the check."""
    rows = _rows(net, "GTRFigure20.xlsx")
    first = next(i for i, r in enumerate(rows) if r[0] == "96-Jan")
    months = [(dt.date(1996 + n // 12, n % 12 + 1, 1), r) for n, r in enumerate(rows[first:])]
    end, newest = [(d, r[0].date()) for d, r in months if isinstance(r[0], dt.datetime)][-1]
    if end != newest:
        raise ValueError(f"the table has {newest} in the place of {end}")
    return {f"vessel/{k}": [(d, float(r[c])) for d, r in months if d <= end and isinstance(r[c], (int, float))] for k, c in (("Gulf", 1), ("PNW", 3))}


def fetch(keys, net):
    found = {}
    for part, load in (("price/", _prices), ("vessel/", _vessels)):
        wanted = [k for k in keys if k.startswith(part)]
        if wanted:
            try:
                got = load(net)
            except Exception as e:          # one file must not stop the other
                got = dict.fromkeys(wanted, e)
            found |= got
    return {k: found.get(k) or LookupError("no data for this key") for k in keys}
