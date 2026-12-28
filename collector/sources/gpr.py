"""Risk indices of Dario Caldara and Matteo Iacoviello. Key: file/column.
daily: GPRD, GPRD_ACT, GPRD_THREAT (geopolitical risk), monthly: GPR, GPRT, GPRA, GPRC_CHN and so on by country,
ai: GPR_OIL and others (read by a language model), aicountry: Croatia_all, aipair: USA|China, tpu: TPU, tpudaily: TPUD_index"""
import csv
import datetime as dt
import io

import openpyxl
import xlrd

from ..net import each
from ..periods import parse

URL = "https://www.matteoiacoviello.com/"
FILES = {"daily": "gpr_files/data_gpr_daily_recent.xls", "monthly": "gpr_files/data_gpr_export.xls",
         "ai": "ai_gpr_files/ai_gpr_data_monthly.csv", "aicountry": "ai_gpr_files/ai_gpr_country_monthly.csv",
         "aipair": "ai_gpr_files/ai_gpr_bilateral_monthly.csv", "tpu": "tpu_files/tpu_web_latest.xlsx", "tpudaily": "tpu_files/tpu_web_latest.xlsx"}


def page(key):
    return URL + {"d": "gpr.htm", "m": "gpr.htm", "a": "ai_gpr.html", "t": "tpu.htm"}[key[0]]


def _table(name, net):
    """(names of the columns, rows with a date in the first column)"""
    raw = net.get(URL + FILES[name])
    if name.startswith("ai"):
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        return rows[0], [[parse(r[0])] + r[1:] for r in rows[1:]]
    if name.startswith("tpu"):
        rows = openpyxl.load_workbook(io.BytesIO(raw), read_only=True)["TPU_DAILY" if name == "tpudaily" else "TPU_MONTHLY"].iter_rows(values_only=True)
        return list(next(rows)), [[r[0].date(), *r[1:]] for r in rows if isinstance(r[0], dt.datetime)]
    book = xlrd.open_workbook(file_contents=raw)
    sheet = book.sheet_by_index(0)
    head = sheet.row_values(0)
    date = head.index("date" if name == "daily" else "month")
    rows = [sheet.row_values(i) for i in range(1, sheet.nrows)]
    return ["", *head], [[xlrd.xldate_as_datetime(r[date], book.datemode).date(), *r] for r in rows if isinstance(r[date], float)]


def fetch(keys, net):
    tables = each({k.split("/")[0] for k in keys}, lambda name: _table(name, net))

    def one(k):
        name, column = k.split("/", 1)
        if isinstance(tables[name], Exception):
            raise tables[name]
        head, rows = tables[name]
        i = head.index(column)
        return sorted((r[0], float(r[i])) for r in rows if r[i] not in ("", None))
    return each(keys, one)
