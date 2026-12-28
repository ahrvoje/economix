"""Federal Reserve Board, distribution of household wealth in the US. Key: table/group/column, for example networth-shares/TopPt1/Net worth.
Groups: TopPt1 (the richest 0.1 %), RemainingTop1, Next9, Next40, Bottom50. Shares are %, levels are USD mn."""
import csv
import io
import zipfile

from ..net import each
from ..periods import parse

URL = "https://www.federalreserve.gov/releases/z1/dataviz/download/zips/dfa.zip"


def page(key):
    return "https://www.federalreserve.gov/releases/z1/dataviz/dfa/"


def fetch(keys, net):
    def one(k):
        table, group, column = k.split("/")
        with zipfile.ZipFile(io.BytesIO(net.get(URL))) as z, z.open(f"dfa-{table}.csv") as f:
            rows = csv.DictReader(io.TextIOWrapper(f, "utf-8-sig", newline=""))
            return sorted((parse(r["Date"].replace(":", "-")), float(r[column])) for r in rows if r["Category"] == group) or LookupError("no data for this key")
    return each(keys, one)
