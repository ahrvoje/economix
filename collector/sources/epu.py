"""Economic Policy Uncertainty (Baker, Bloom, Davis and others). Keys: daily/US, daily/trade; or file/column:
global/GEPU_current, country/Germany, category/9. Trade policy, emv/Overall EMV Tracker (equity market volatility in the news)."""
import csv
import datetime as dt
import io

import openpyxl

from ..net import each

URL = "https://www.policyuncertainty.com/media/"
DAILY = {"US": "All_Daily_Policy_Data.csv", "trade": "All_Daily_TPU_Data.csv"}
FILES = {"global": "Global_Policy_Uncertainty_Data.xlsx", "country": "All_Country_Data.xlsx",
         "category": "Categorical_EPU_Data.xlsx", "emv": "EMV_Data.xlsx"}
PAGE = {"daily": "us_monthly", "global": "global_monthly", "country": "all_country_data", "category": "categorical_epu", "emv": "EMV_monthly"}


def page(key):
    return f"https://www.policyuncertainty.com/{PAGE[key.split('/')[0]]}.html"


def fetch(keys, net):
    def table(name):
        sheet = openpyxl.load_workbook(io.BytesIO(net.get(URL + FILES[name])), read_only=True, data_only=True).worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        return [str(c or "").strip() for c in next(rows)], [r for r in rows if str(r[0]).isdigit() and r[1]]
    tables = each({k.split("/")[0] for k in keys} - {"daily"}, table)

    def one(k):
        name, column = k.split("/", 1)
        if name == "daily":
            rows = csv.DictReader(io.StringIO(net.text(URL + DAILY[column])))
            value = rows.fieldnames[-1]
            return sorted((dt.date(int(r["year"]), int(r["month"]), int(r["day"])), float(r[value])) for r in rows if r[value])
        if isinstance(tables[name], Exception):
            raise tables[name]
        head, rows = tables[name]
        i = head.index(column)
        return sorted((dt.date(int(r[0]), int(r[1]), 1), float(r[i])) for r in rows if len(r) > i and r[i] not in (None, ""))
    return each(keys, one)
