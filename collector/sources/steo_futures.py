"""EIA Short-Term Energy Outlook charts. Key: WTIPUUS/1 or NGHHUUS/1.
The number is the delivery month after the observation month. Keep each monthly release."""
import datetime as dt
import io
import re

import openpyxl
import requests

from ..net import each

URL = "https://www.eia.gov/outlooks/steo/xls/chart-gallery.xlsx"
RECENT_ONLY = True


def page(key):
    return "https://www.eia.gov/outlooks/steo/data.php"


def _curve(rows):
    """Only the Settle column. The neighbouring forecast is a different measure."""
    column = next(r.index("Settle") for r in rows if "Settle" in r)
    note = next(v for r in rows for v in r if str(v).startswith("Note: Futures curve"))
    end = re.search(r"five trading days ending (\w+ \d+, \d{4})", note)[1]
    day = dt.datetime.strptime(end, "%B %d, %Y").date()
    return {(r[1].year - day.year) * 12 + r[1].month - day.month: [(day, r[column])]
            for r in rows if isinstance(r[1], dt.datetime) and isinstance(r[column], (int, float))}


def fetch(keys, net):
    data = net.get(URL, headers={"User-Agent": requests.utils.default_user_agent()})
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    wanted = {k.split("/")[0] for k in keys}
    tables = {}
    for sheet in book.worksheets:
        rows = list(sheet.values)
        for code in wanted.intersection(v for row in rows[:12] for v in row):
            if any("Settle" in r for r in rows):
                tables[code] = rows
    curves = each(wanted, lambda code: _curve(tables[code]))

    def one(key):
        code, month = key.split("/")
        curve = curves[code]
        return curve if isinstance(curve, Exception) else curve[int(month)]
    return each(keys, one)
