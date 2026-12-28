"""Bank of Russia, macroeconomic survey of about 30 analysts, eight times in a year. The value is the median of the newest survey.
Key: the start of an English sheet title in the workbook of the bank, for example USD / RUB rate (average of the year), CPI (% Dec to Dec,
Key rate, GDP, Unemployment rate (%, average and Consolidated budget balance. Years: this year and the next three years."""
import datetime as dt
import html
import io
import re

import openpyxl

from ..net import each

URL = "https://www.cbr.ru/Content/Document/File/144490/full.xlsx"


def page(key):
    return "https://www.cbr.ru/eng/statistics/ddkp/mo_br/"


def fetch(keys, net):
    sheets = {}
    for ws in openpyxl.load_workbook(io.BytesIO(net.get(URL)), read_only=True, data_only=True):
        rows = list(ws.iter_rows(values_only=True))
        sheets[" ".join(str(rows[4][1]).split())] = rows

    def one(k):
        match = [rows for title, rows in sheets.items() if title.startswith(k)]
        if len(match) != 1:
            return LookupError(f"{len(match)} sheets have a title that starts with this text")
        rows = match[0]
        new = max(i for i, v in enumerate(rows[5]) if isinstance(v, dt.datetime))        # the newest survey is the last column
        start = [r[2] for r in rows].index("Median")
        stop = next(i for i in range(start + 1, len(rows)) if rows[i][2])
        return [(r[3].date(), float(r[new])) for r in rows[start:stop] if isinstance(r[new], (int, float))]
    return each(keys, one)


def vintages(keys, net):
    def one(k):
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", net.text(page(k)))).split())
        return dt.datetime.strptime(" ".join(re.search(r"Survey Dates:.*?(\d+) (\w+),? (\d{4})", text).groups()), "%d %B %Y").date()
    return {k: d for k, d in each(keys, one).items() if not isinstance(d, Exception)}
