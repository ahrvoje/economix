"""Agency for Statistics of Bosnia and Herzegovina, time series workbooks. Key: WORKBOOK/sheet/label > label

The labels are the code (if the sheet has one) and the English names of the row, from left to right, for example
STS_01/RTI volume/ukupno 47 > Seasonal adjusted Index > Total retail trade
"""
import datetime as dt
import io
import re
from collections import defaultdict

import openpyxl

from ..net import each

URL = "https://bhas.gov.ba/data/Publikacije/VremenskeSerije/{}.xlsx"


def page(key):
    return URL.format(key.split("/")[0])


def period(text):
    """'2026-9', '2026-Q3' and '2026-3Q' -> (scale, date). None for an annual value."""
    if m := re.fullmatch(r"(\d{4})-(\d\d?)", text):
        return "1m", dt.date(int(m[1]), int(m[2]), 1)
    if m := re.fullmatch(r"(\d{4})-Q?(\d)Q?", text):
        return "1q", dt.date(int(m[1]), int(m[2]) * 3 - 2, 1)
    return None


def fetch(keys, net):
    books = defaultdict(list)
    for k in keys:
        books[k.split("/", 1)[0]].append(k)

    def one(book):
        wb = openpyxl.load_workbook(io.BytesIO(net.get(URL.format(book))), read_only=True, data_only=True)
        return {s: _rows(wb[s]) for s in {k.split("/")[1] for k in books[book]}}
    out = {}
    for book, sheets in each(books, one, 3).items():
        for k in books[book]:
            if isinstance(sheets, Exception):
                out[k] = sheets
            else:
                out[k] = sheets[k.split("/")[1]].get(k.split("/", 2)[2]) or LookupError("no row with these labels")
    return out


def _rows(sheet):
    rows = sheet.iter_rows(values_only=True)
    head = [str(c or "").strip() for c in next(rows)]
    names = [j for j, c in enumerate(head) if c.startswith(("Kod", "EN"))]
    when = {j: p[1] for j, c in enumerate(head) if (p := period(c))}
    return {" > ".join(" ".join(str(r[j]).split()) for j in names): sorted((d, float(r[j])) for j, d in when.items() if isinstance(r[j], (int, float)))
            for r in rows if names and r[names[-1]]}
