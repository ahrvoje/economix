"""Coinbase Exchange, public market data. Key: product, for example BTC-USD. The last trade of each complete UTC day, 300 days."""
import datetime as dt
import json

from ..net import each

URL = "https://api.exchange.coinbase.com/products/{}/candles?granularity=86400"


def page(key):
    return f"https://exchange.coinbase.com/trade/{key}"


def fetch(keys, net):
    today = dt.datetime.now(dt.UTC).date()

    def one(k):      # a row is: time, low, high, open, close, volume
        rows = ((dt.datetime.fromtimestamp(r[0], dt.UTC).date(), float(r[4])) for r in json.loads(net.get(URL.format(k))))
        return sorted(p for p in rows if p[0] < today)
    return each(keys, one, 2)
