"""Philadelphia Fed surveys of companies and daily activity index. Keys: mbos/GAC and other columns of the Manufacturing Business Outlook Survey;
nbos/gabndif_sa and other columns of the Nonmanufacturing survey (both: balance of answers, seasonally adjusted);
ads (Aruoba-Diebold-Scotti index of business conditions, daily, 0 = average growth). The Survey of Professional Forecasters is in phillyfed."""
import csv
import datetime as dt
import io

import openpyxl

from ..net import each
from ..periods import parse

SITE = "https://www.philadelphiafed.org/"
FILES = SITE + "-/media/FRBP/Assets/Surveys-And-Data/"
PAGE = {"mbos": "regional-economic-analysis/manufacturing-business-outlook-survey", "nbos": "regional-economic-analysis/nonmanufacturing-business-outlook-survey",
        "ads": "real-time-data-research/ads"}


def page(key):
    return SITE + "surveys-and-data/" + PAGE[key.split("/")[0]]


def _rows(net, file):
    return list(openpyxl.load_workbook(io.BytesIO(net.get(FILES + file)), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))


def fetch(keys, net):
    def one(k):
        kind, _, name = k.partition("/")
        if kind == "mbos":
            rows = [(dt.datetime.strptime(r["DATE"], "%b-%y").date(), r[name]) for r in csv.DictReader(io.StringIO(net.text(FILES + "mbos/historical-data/diffusion-indexes/bos_dif.csv")))]
            return sorted((d.replace(year=d.year - 100) if d.year > 2067 else d, float(v)) for d, v in rows if v)      # the file has two digits for the year, from 1968
        if kind == "nbos":
            rows = _rows(net, "NBOS/nboshistory.xlsx")
            return sorted((r[0].date(), float(r[rows[0].index(name)])) for r in rows[1:] if r[0])
        return [(parse(r[0].replace(":", "-")), float(r[1])) for r in _rows(net, "ads/ADS_Index_Most_Current_Vintage.xlsx")[1:] if r[0]]
    return each(keys, one, 3)
