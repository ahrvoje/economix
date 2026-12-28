"""European Commission (DG ECFIN), files of the business and consumer surveys. Key: FILE/SHEET/COLUMN,
for example main_indicators_sa_nace2/MONTHLY/EA.ESI"""
import datetime as dt
import io
import re
import zipfile

import openpyxl

from ..net import each

PAGE = ("https://economy-finance.ec.europa.eu/economic-forecast-and-surveys/business-and-consumer-surveys/"
        "download-business-and-consumer-survey-data/time-series_en")


def page(key):
    return PAGE


def fetch(keys, net):
    # The folder of the files has another name each month, so the addresses come from the page.
    links = {name: url for url, name in re.findall(r'"(https://[^"]+/(\w+)\.zip)"', net.text(PAGE))}

    def sheet(name):
        file, tab = name
        z = zipfile.ZipFile(io.BytesIO(net.get(links[file])))
        book = openpyxl.load_workbook(io.BytesIO(z.read(z.namelist()[0])), read_only=True, data_only=True)
        return list(book[tab].iter_rows(values_only=True))
    sheets = each({tuple(k.split("/")[:2]) for k in keys}, sheet, 2)

    def one(k):
        *name, column = k.split("/")
        rows = sheets[tuple(name)]
        if isinstance(rows, Exception):
            raise rows
        c = rows[0].index(column)
        out = [(r[0].date().replace(day=1), float(r[c])) for r in rows[1:] if isinstance(r[0], dt.datetime) and isinstance(r[c], (int, float))]
        if not out:
            raise LookupError("no values")
        return sorted(out)
    return each(keys, one)
