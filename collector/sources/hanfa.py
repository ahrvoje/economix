"""HANFA, the Croatian supervisor of funds and insurers, monthly workbooks. Key: PAGE/FILE/label

PAGE is the page below /statistika/. FILE is the start of the name of its workbook, because the full address changes.
The start of the label is enough, for example mirovinski-fondovi/c-03/Ukupno obvezni mirovinski fondovi
"""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.hanfa.hr"


def page(key):
    return f"{SITE}/statistika/{key.split('/')[0]}/"


def fetch(keys, net):
    def load(book):
        link = re.search(rf'href="(/media/[^"]*/{book.split("/")[1]}[^"/]*\.xlsx)"', net.text(page(book)))
        if not link:
            raise LookupError("no link to the workbook")
        sheet = openpyxl.load_workbook(io.BytesIO(net.get(SITE + link[1])), read_only=True, data_only=True).worksheets[0]
        return [list(r) for r in sheet.iter_rows(values_only=True)]
    books = each({k.rsplit("/", 1)[0] for k in keys}, load)

    def one(key):
        book, label = key.rsplit("/", 1)
        rows = books[book]
        if isinstance(rows, Exception):
            raise rows
        dates = next(r for r in rows if sum(isinstance(c, dt.datetime) for c in r) > 5)
        row = next((r for r in rows if any(isinstance(c, str) and c.strip().startswith(label) for c in r)), None)
        if row is None:
            raise LookupError(f"no row {label!r}")
        return [(d.date().replace(day=1), float(v)) for d, v in zip(dates, row) if isinstance(d, dt.datetime) and isinstance(v, (int, float))]
    return each(keys, one)
