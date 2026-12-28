"""DefiLlama, supply of stablecoins. Key: the currency of the peg, for example peggedUSD and peggedEUR.
The value is the supply of all stablecoins with this peg, in USD, at 00:00 UTC."""
import datetime as dt
import json

from ..net import each

URL = "https://stablecoins.llama.fi/stablecoincharts/all"


def page(key):
    return "https://defillama.com/stablecoins"


def fetch(keys, net):
    def one(k):
        rows = json.loads(net.get(URL))
        out = [(dt.datetime.fromtimestamp(int(r["date"]), dt.UTC).date(), float(r["totalCirculatingUSD"][k])) for r in rows if r["totalCirculatingUSD"].get(k)]
        return sorted(out) or LookupError("no data for this key")
    return each(keys, one)
