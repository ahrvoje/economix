"""National Bank of Belgium, NBB.Stat (SDMX). Key: FLOW/SERIES, for example DF_BUSSURVM/M.SYNC.BE.A999.S"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://nsidisseminate-stat.nbb.be/rest/data/BE2,{},1.0/{}?format=csvfile"


def page(key):
    return f"https://dataexplorer.nbb.be/vis?df[ds]=disseminate&df[id]={key.split('/')[0]}&df[ag]=BE2"


def fetch(keys, net):
    def one(k):
        rows = csv.DictReader(io.StringIO(net.text(URL.format(*k.split("/")))))
        return sorted((parse(r["TIME_PERIOD"]), float(r["OBS_VALUE"])) for r in rows if r["OBS_VALUE"] not in ("", "NaN"))
    return each(keys, one, 4)
