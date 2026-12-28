"""Robert Shiller (Yale), long history of the US share market, monthly from 1871. Keys: price (average of the closing values of the
S&P 500 in the month), dividend and earnings (last 12 months, for one unit of the index), cape (price divided by the average real
earnings of ten years). The author estimates the newest values and corrects them later."""
import datetime as dt
import re

import xlrd

from ..net import each

PAGE = "https://shillerdata.com/"
COLUMNS = {"price": 1, "dividend": 2, "earnings": 3, "cape": 12}


def page(key):
    return PAGE


def fetch(keys, net):
    link = re.search(r'(?:https:)?(//[^"\']+/ie_data\.xls[^"\']*)', net.text(PAGE))[1]
    sheet = xlrd.open_workbook(file_contents=net.get("https:" + link)).sheet_by_name("Data")
    if [str(sheet.cell_value(7, c)).strip() for c in (0, 1, 2, 3, 12)] != ["Date", "P", "D", "E", "CAPE"]:
        raise LookupError("the columns of the file have changed")
    rows = [sheet.row_values(r) for r in range(8, sheet.nrows) if isinstance(sheet.cell_value(r, 0), float)]

    def one(k):       # 2026.1 is October 2026, 2026.01 is January
        return [(dt.date(int(r[0]), round(r[0] % 1 * 100), 1), r[COLUMNS[k]]) for r in rows if isinstance(r[COLUMNS[k]], float)]
    return each(keys, one, 1)
