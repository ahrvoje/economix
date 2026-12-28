"""US nonfarm business productivity and costs. Key: column in the quarterly file."""
import csv
import io

from ..net import each
from ..periods import parse

SHARE = "labour_share_index_2017"


def page(key):
    return "https://datahub.io/core/" + ("us-labour-share" if key == SHARE else "us-productivity")


def fetch(keys, net):
    def series(k):
        file, period = ("nonfarm-labour-share-quarterly", "quarter_start") if k == SHARE else ("productivity", "quarter")
        text = net.text(page(k) + "/_r/-/data/" + file + ".csv")
        rows = csv.DictReader(io.StringIO(text))
        return [(parse(r[period]), float(r[k])) for r in rows if r[k]]
    return each(keys, series, 1)
