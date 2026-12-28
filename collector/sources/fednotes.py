"""Data files of Federal Reserve Board staff notes. Key: file/column, for example ebp/ebp (excess bond premium),
ebp/est_prob (recession probability from credit spreads, a fraction) and fcig/FCI-G Index (baseline)"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://www.federalreserve.gov/econres/notes/feds-notes/"
FILES = {"ebp": "ebp_csv.csv", "fcig": "fci_g_public_monthly_3yr.csv"}
NOTE = {"ebp": "updating-the-recession-risk-and-the-excess-bond-premium-20161006.html",
        "fcig": "a-new-index-to-measure-us-financial-conditions-20230630.html"}


def page(key):
    return URL + NOTE[key.split("/")[0]]


def fetch(keys, net):
    def one(k):
        name, column = k.split("/", 1)
        rows = csv.DictReader(io.StringIO(net.text(URL + FILES[name])))
        date = rows.fieldnames[0]
        return sorted((parse(r[date]), float(r[column])) for r in rows if r[column] not in ("", "NA", "NaN"))
    return each(keys, one)
