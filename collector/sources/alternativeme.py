"""alternative.me, Crypto Fear and Greed Index: 0 extreme fear, 100 extreme greed. Key: fng"""
import datetime as dt
import json

from ..net import each

URL = "https://api.alternative.me/fng/?limit=0"


def page(key):
    return "https://alternative.me/crypto/fear-and-greed-index/"


def fetch(keys, net):
    return each(keys, lambda k: sorted((dt.datetime.fromtimestamp(int(r["timestamp"]), dt.UTC).date(), float(r["value"])) for r in json.loads(net.get(URL))["data"]))
