"""Croatian National Bank, macroeconomic projections (March, June, September, December). Key: name of a row in the newest table,
for example HICP, Real GDP, Unemployment rate (%), Nominal gross wage (rate of change, in %). Yearly values, the last two years are actual."""
import datetime as dt
import io
import re

import openpyxl

SITE = "https://www.hnb.hr"
LIST = SITE + "/en/analyses-and-publications/macroeconomic-projections"


def page(key):
    return LIST


def _book(net):
    path = re.search(r'href="(/documents/[^"]*projections-for-croatia_\d+-\d{4}\.xlsx[^"]*)"', net.text(LIST))[1]
    return openpyxl.load_workbook(io.BytesIO(net.get(SITE + path)), read_only=True, data_only=True)


def fetch(keys, net):
    rows = list(_book(net).worksheets[0].iter_rows(values_only=True))
    head = next(r for r in rows if sum(str(c).isdigit() for c in r) > 5)
    columns = {}
    for i, c in enumerate(head):
        if str(c).isdigit():
            columns.setdefault(int(c), i)        # the years again to the right are differences from the last projection
    table = {" ".join(str(r[1]).split()): r for r in rows if r[1]}
    return {k: [(dt.date(y, 1, 1), float(table[k][i])) for y, i in columns.items() if table[k][i] is not None] if k in table else LookupError("no such row") for k in keys}


def vintages(keys, net):
    """The page gives only the month, so this is the day on which the file was saved."""
    return dict.fromkeys(keys, _book(net).properties.modified.date())
