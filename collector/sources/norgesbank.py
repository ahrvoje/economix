"""Norges Bank data (SDMX). Key: FLOW/SERIES, for example GOVT_GENERIC_RATES/B.10Y.GBON, SHORT_RATES/B.NOWA.ON.R, IR/B.KPRA.SD.R"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://data.norges-bank.no/api/data/{}?format=csv"


def page(key):
    return f"https://data.norges-bank.no/#/dataset/{key.split('/')[0]}"


def fetch(keys, net):
    def one(k):
        rows = csv.DictReader(io.StringIO(net.text(URL.format(k))), delimiter=";")
        return sorted((parse(r["TIME_PERIOD"]), float(r["OBS_VALUE"])) for r in rows if r["OBS_VALUE"] not in ("", "NaN", "ND"))
    return each(keys, one, 4)
