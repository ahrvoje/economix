"""Magyar Nemzeti Bank (Hungary), baseline of the newest Inflation Report. Key: English name of a row in its summary table,
for example Inflation, Core inflation, GDP, Current account balance, ESA balance. Yearly values, the first year is actual."""
import datetime as dt
import io
import re

import openpyxl

SITE = "https://www.mnb.hu"
LIST = SITE + "/en/publications/reports/inflation-report"


def page(key):
    return LIST


def _report(net):
    return re.search(r'href="(?:https:)?(?://www\.mnb\.hu)?(/en/publications/reports/inflation-report/(\d\d)-(\d\d)-(\d{4})-inflation-report[^"]*)"', net.text(LIST))


def fetch(keys, net):
    data = re.search(r'href="(/letoltes/1-fejezet[^"]*\.xlsx)"', net.text(SITE + _report(net)[1]))[1]
    rows = [r[8:] for r in openpyxl.load_workbook(io.BytesIO(net.get(SITE + data)), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True)]
    years = next(r for r in rows if sum(str(c).isdigit() for c in r) > 3)            # the English half of the table starts in the ninth column
    table = {str(r[0]).strip(): r for r in reversed(rows) if isinstance(r[1], (int, float))}
    return {k: [(dt.date(int(y), 1, 1), float(v)) for y, v in zip(years[1:], table[k][1:]) if v is not None] if k in table else LookupError("no such row") for k in keys}


def vintages(keys, net):
    m = _report(net)
    return dict.fromkeys(keys, dt.date(int(m[4]), int(m[3]), int(m[2])))
