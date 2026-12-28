"""UK Office for National Statistics. Key: path of a time series, for example economy/inflationandpriceindices/timeseries/d7bt/mm23.
The answer has the finest frequency that the series has."""
import datetime as dt
import json

from ..net import each
from ..periods import parse

SITE = "https://www.ons.gov.uk/"


def page(key):
    return SITE + key


def fetch(keys, net):
    def day(text):
        return parse(text.replace(" ", "-")) if "Q" in text else dt.datetime.strptime(text, "%Y %b").date()

    def one(k):
        js = json.loads(net.get(SITE + k + "/data"))
        return sorted((day(p["date"]), float(p["value"])) for p in js["months"] or js["quarters"] if p["value"] not in ("", None))
    return each(keys, one, 4)
