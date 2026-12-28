"""Sveriges Riksbank, SWEA service. Key: a series, for example FRGVB10Y (French government bond, 10 years; also DE, NL, FI, DK, NO, GB, US, JP)
and SEGVB10YC (Sweden). Without a key the service permits five requests in a minute. List: https://api.riksbank.se/swea/v1/Series"""
import datetime as dt
import json

from ..net import each
from ..periods import parse

URL = "https://api.riksbank.se/swea/v1/Observations/{}/1986-01-01/{}"
LIMIT = 5


def page(key):
    return "https://www.riksbank.se/en-gb/statistics/interest-rates-and-exchange-rates/"


def fetch(keys, net):
    if len(keys) > LIMIT:
        raise ValueError(f"more than {LIMIT} series: the service refuses them")

    def one(k):
        return sorted((parse(r["date"]), float(r["value"])) for r in json.loads(net.get(URL.format(k, dt.date.today()))) if r["value"] is not None)
    return each(keys, one, 3)
