"""Central Bank of the Republic of China (Taiwan). Key: discount, collateral or no_collateral, the three rates of the central bank.
The file is a list of changes since 1989: each day has the rate of the last change."""
import datetime as dt
import json
from itertools import pairwise

from ..net import each
from ..periods import DAY, parse

URL = "https://cpx.cbc.gov.tw/API/DataAPI/Get?FileName=EG28D01en"
COLUMNS = ("discount", "collateral", "no_collateral")


def page(key):
    return "https://www.cbc.gov.tw/en/lp-640-2.html"


def fetch(keys, net):
    def one(k):
        i = COLUMNS.index(k) + 1
        steps = [(parse(r[0]), float(r[i])) for r in json.loads(net.get(URL))["data"]["dataSets"]]
        return [(d + DAY * n, v) for (d, v), (end, _) in pairwise(sorted(steps) + [(dt.date.today() + DAY, 0)]) for n in range((end - d).days)]
    return each(keys, one)
