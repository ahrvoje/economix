"""Bank of Russia, consumer prices. The data come from Rosstat, whose own site does not answer. Keys:
inflation: change in % from the same month of the year before, since September 2013;
momentum/ROW: seasonally adjusted change in % from the month before, since 2002, for example momentum/Core CPI;
trend/ROW: trend inflation in %, for example trend/Trend inflation estimates (5-year rolling window)2."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.cbr.ru/"
TABLE, INDICATORS = SITE + "eng/hd_base/infl/", SITE + "eng/statistics/ddkp/aipd/"
BOOKS = {"momentum": SITE + "Content/Document/File/112040/indicators_cpd_eng.xlsx", "trend": SITE + "Content/Document/File/112041/est_infl_e.xlsx"}


def page(key):
    return INDICATORS if "/" in key else TABLE


def _table(net):
    text = net.text(f"{TABLE}?UniDbQuery.Posted=True&UniDbQuery.From=17.09.2013&UniDbQuery.To={dt.date.today():%d.%m.%Y}")
    rows = re.findall(r"<td>(\d\d)\.(\d{4})</td>\s*<td>[^<]*</td>\s*<td>([\d.,-]+)</td>", text)
    return {"inflation": sorted((dt.date(int(y), int(m), 1), float(v.replace(",", "."))) for m, y, v in rows)}


def _book(net, name):
    months, out = (), {}
    for r in openpyxl.load_workbook(io.BytesIO(net.get(BOOKS[name])), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True):
        if any(isinstance(c, dt.datetime) for c in r):
            months = r
        elif r and r[0]:
            out[f"{name}/{str(r[0]).strip()}"] = [(m.date(), float(v)) for m, v in zip(months, r) if isinstance(m, dt.datetime) and isinstance(v, (int, float))]
    return out


def fetch(keys, net):
    parts = each({k.partition("/")[0] for k in keys}, lambda p: _book(net, p) if p in BOOKS else _table(net), 3)

    def one(k):
        found = parts[k.partition("/")[0]]
        if isinstance(found, Exception):
            raise found
        return found.get(k) or LookupError("no data for this key")
    return each(keys, one)
