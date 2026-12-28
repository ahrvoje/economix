"""UK Office for National Statistics, System Average Price of gas (the average price of gas traded for the same day in Great Britain).
Key: day or month. Unit: pence per kilowatt hour. The name of the file changes each week, so it is read from the page."""
import datetime as dt
import io
import re

import openpyxl

SITE = "https://www.ons.gov.uk"
PAGE = SITE + "/economy/economicoutputandproductivity/output/datasets/systemaveragepricesapofgas"
SHEET = {"day": "1.Daily SAP Gas", "month": "2.Monthly SAP Gas"}


def page(key):
    return PAGE


def fetch(keys, net):
    file = re.search(r'href="(/file\?uri=[^"]+\.xlsx)"', net.text(PAGE))[1]
    book = openpyxl.load_workbook(io.BytesIO(net.get(SITE + file)), read_only=True, data_only=True)
    return {k: sorted((r[0].date(), float(r[1])) for r in book[SHEET[k]].iter_rows(values_only=True) if isinstance(r[0], dt.datetime) and isinstance(r[1], (int, float)))
            if k in SHEET else LookupError("no data for this key") for k in keys}
