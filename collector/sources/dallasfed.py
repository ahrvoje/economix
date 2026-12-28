"""Dallas Fed. Keys: tmos/bact, tmos/prod and other columns of the Texas Manufacturing Outlook Survey, tssos/bact and other columns of the
Texas Service Sector Outlook Survey (both: balance of answers, seasonally adjusted);
pce/12-month (also 1-month and 6-month): trimmed mean PCE inflation, % a year; wei: Weekly Economic Index, scaled to the yearly growth of
real GDP, %."""
import datetime as dt
import io

import openpyxl

from ..net import each

SITE = "https://www.dallasfed.org/"
FILES = {     # file, sheet (None = the first), row with the names. All files are in the new Excel format, also those with the ending .xls
    "tmos": ("-/media/documents/research/surveys/tmos/documents/index_sa.xls", None),
    "tssos": ("~/media/Documents/research/surveys/tssos/documents/tssos_index_sa.xls", None),
    "pce": ("~/media/documents/research/pce/pcehist.xls", "Web - Historical"),
    "wei": ("-/media/documents/research/wei/weekly-economic-index.xlsx", "2008-current"),
}


def page(key):
    return SITE + {"tmos": "research/surveys/tmos", "tssos": "research/surveys/tssos", "pce": "research/pce", "wei": "research/wei"}[key.split("/")[0]]


def _date(value):
    if isinstance(value, dt.datetime):
        return value.date()
    for form in ("%b-%y", "%m/%d/%Y"):      # 'Nov-26' and '12/19/2026'
        try:
            return dt.datetime.strptime(str(value), form).date()
        except ValueError:
            pass


def fetch(keys, net):
    def one(k):
        kind, _, name = k.partition("/")
        path, sheet = FILES[kind]
        book = openpyxl.load_workbook(io.BytesIO(net.get(SITE + path)), read_only=True, data_only=True)
        rows = list((book[sheet] if sheet else book.worksheets[0]).iter_rows(values_only=True))
        col = next(i for r in rows for i, c in enumerate(r) if i and str(c).strip().lower().startswith(name or "wei"))
        return sorted((d, float(r[col])) for r in rows if (d := _date(r[0])) and isinstance(r[col], int | float))
    return each(keys, one, 3)
