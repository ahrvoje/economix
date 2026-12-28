"""The Economist, Big Mac index. Key: ISO3/COLUMN, for example CHE/dollar_price (price of a Big Mac in USD), CHE/USD_raw and
CHE/USD_adjusted (over- or undervaluation against the dollar, 0.1 = 10% too expensive; adjusted = for GDP per person)."""
import csv
import io
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://raw.githubusercontent.com/TheEconomist/big-mac-data/master/output-data/big-mac-full-index.csv"


def page(key):
    return "https://www.economist.com/interactive/big-mac-index"


def fetch(keys, net):
    def table(_):
        found = defaultdict(list)
        for r in csv.DictReader(io.StringIO(net.text(URL))):
            found[r["iso_a3"]].append(r)
        return found
    rows = each([0], table)[0]

    def one(k):
        if isinstance(rows, Exception):
            raise rows
        area, column = k.split("/")
        out = sorted((parse(r["date"]), float(r[column])) for r in rows[area] if r[column])
        return out or LookupError("no data for this key")
    return each(keys, one)
