"""Deutsche Boerse, delayed data of all trades on Xetra (MiFIR). Key: ISIN, for example US67066G1040 (NVIDIA). The value is the price
of the closing auction, EUR. A file stays online only until the end of the next business day, so one run gives one or two days
and the history must come from the older snapshots. The terms permit use that is not commercial."""
import datetime as dt
import gzip
import json
from zoneinfo import ZoneInfo

from ..net import each

URL = "https://mfs.deutsche-boerse.com/api/"
RECENT_ONLY = True
ZONE = ZoneInfo("Europe/Berlin")
CLOSE = (dt.time(17, 35), dt.time(14, 0))        # the auction starts at 17:35; on the last trading day of the year at 14:00
MINUTES = 5


def page(key):
    return f"https://live.deutsche-boerse.com/equity/{key}"


def _closing(net, day, files):
    """{ISIN: price of the closing auction}. CLOB is the order book; the other trades are of the service for private clients."""
    for start in CLOSE:
        first = dt.datetime.combine(day, start, ZONE).astimezone(dt.UTC)
        names = [f"DETR-posttrade-{first + dt.timedelta(minutes=m):%Y-%m-%dT%H_%M}.json.gz" for m in range(MINUTES)]
        parts = each([n for n in names if n in files], lambda n: gzip.decompress(net.get(URL + "download/" + n)).splitlines(), 3)
        for p in parts.values():
            if isinstance(p, Exception):
                raise p
        trades = sorted((json.loads(line) for p in parts.values() for line in p if line.strip()), key=lambda t: t["tradingDateAndTime"])
        if prices := {t["instrumentIdentificationCode"]: float(t["price"]) for t in trades if t["priceCurrency"] == "EUR" and t["tradingSystem"] == "CLOB"}:
            return prices
    return {}


def fetch(keys, net):
    files = set(json.loads(net.get(URL + "DETR-posttrade"))["CurrentFiles"])
    days = sorted({dt.date.fromisoformat(f[15:25]) for f in files if f[15:19].isdigit()})
    closing = [(d, _closing(net, d, files)) for d in days]
    return {k: [(d, prices[k]) for d, prices in closing if k in prices] or LookupError("no price in the closing auction") for k in keys}
