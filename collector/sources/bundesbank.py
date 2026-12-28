"""Deutsche Bundesbank time series database. Key: FLOW/SERIES, for example BBDE1/W.DE.Y.WAI.A2N400000.A.N.R00.A"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://api.statistiken.bundesbank.de/rest/data/{}?format=csv&lang=en"


def page(key):
    return f"https://statistiken.bundesbank.de/statistiken-en/timeseries/{key}"


def fetch(keys, net):
    def one(k):
        # The first rows describe the series. A row of data starts with its period; "." is a missing value.
        rows = csv.reader(io.StringIO(net.text(URL.format(k))))
        out = [(parse(r[0]), float(r[1])) for r in rows if r[0][:4].isdigit() and r[1] not in ("", ".")]
        if not out:
            raise LookupError("no values")
        return sorted(out)
    return each(keys, one, 4)
