"""New York Fed research data. Key: file/column, for example gscpi/GSCPI (global supply chain pressure), cmdi/Market CMDI
(corporate bond market distress), recession/Rec_prob (probability of a US recession in the month of the date, made 12 months
before, as a fraction) and growth/p10, inflation/p50, unemployment/p90 (Outlook-at-Risk: next 12 months, in %)."""
import csv
import datetime as dt
import io

import openpyxl
import xlrd

from ..net import each

SITE = "https://www.newyorkfed.org/medialibrary/"
PAGE = {"gscpi": "policy/gscpi", "cmdi": "policy/cmdi", "recession": "capital_markets/ycfaq"}


def page(key):
    return "https://www.newyorkfed.org/research/" + PAGE.get(key.split("/")[0], "policy/outlook-at-risk")


def _table(name, net):
    """(names of the columns, rows); the date is the first column."""
    if name in ("gscpi", "recession"):
        path = "research/interactives/gscpi/downloads/gscpi_data.xlsx" if name == "gscpi" else "media/research/capital_markets/allmonth.xls"
        book = xlrd.open_workbook(file_contents=net.get(SITE + path))      # both files are in the old Excel format
        sheet = book.sheet_by_name("GSCPI Monthly Data" if name == "gscpi" else "rec_prob")
        rows = [sheet.row_values(i) for i in range(sheet.nrows)]
        for r in rows:
            if isinstance(r[0], float):
                r[0] = xlrd.xldate_as_datetime(r[0], book.datemode).date()
            elif name == "gscpi" and r[0].count("-") == 2:
                r[0] = dt.datetime.strptime(r[0], "%d-%b-%Y").date()
        rows = rows if name == "recession" else [["Date", "GSCPI"]] + rows
    elif name == "cmdi":
        book = openpyxl.load_workbook(io.BytesIO(net.get(SITE + "research/interactives/data/cmdi/cmdi_interactive_data.xlsx")), read_only=True)
        rows = [list(r) for r in book["Sheet1"].iter_rows(values_only=True)]
        rows = [[r[0].date() if isinstance(r[0], dt.datetime) else r[0]] + r[1:] for r in rows]
    else:
        rows = list(csv.reader(io.StringIO(net.text(f"{SITE}Research/Interactives/Data/outlook-at-risk/oar-{name}-time.csv"))))
        for r in rows[1:]:
            d = dt.datetime.strptime(r[0], "%d-%b-%y").date()
            r[0] = d
    return rows[0], [r for r in rows[1:] if isinstance(r[0], dt.date)]


def fetch(keys, net):
    def one(k):
        name, column = k.split("/", 1)
        head, rows = _table(name, net)
        i = head.index(column)
        return sorted((r[0], float(r[i])) for r in rows if r[i] not in ("", None, "NaN", "#N/A"))
    return each(keys, one)


def vintages(keys, net):
    """The recession model looks 12 months ahead, so its data end one year before its last month."""
    found = fetch([k for k in keys if k.startswith("recession/")], net)
    return {k: p[-1][0] - dt.timedelta(365) for k, p in found.items() if not isinstance(p, Exception)}
