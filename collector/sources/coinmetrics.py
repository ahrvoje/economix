"""Coin Metrics, community data. Key: ASSET/METRIC, for example btc/PriceUSD and eth/CapMrktCurUSD.
The day is a UTC day and the price is that of its end. Limit: 10 requests in 6 seconds."""
import json

from ..net import each
from ..periods import parse

URL = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets={}&metrics={}&frequency=1d&page_size=10000"


def page(key):
    return f"https://charts.coinmetrics.io/crypto-data/?asset={key.split('/')[0]}"


def fetch(keys, net):
    def one(k):
        asset, metric = k.split("/")
        out, url = [], URL.format(asset, metric)
        while url:
            js = json.loads(net.get(url))
            out += [(parse(r["time"]), float(r[metric])) for r in js["data"] if r.get(metric)]
            url = js.get("next_page_url")
        return sorted(out) or LookupError("no data for this key")
    return each(keys, one, 2)
