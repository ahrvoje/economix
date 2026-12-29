"""Cboe daily settlement files. Key: rank of a standard monthly VX contract by expiry, starting at 1."""
import csv
import datetime as dt
import io
from zoneinfo import ZoneInfo

from ..net import each
from ..periods import DAY, parse

URL = "https://www-api.cboe.com/us/futures/market_statistics/settlement/csv?dt="
RECENT_ONLY = True


def page(key):
    return "https://www.cboe.com/markets/us/futures/market-statistics/settlement/futures/daily"


def _monthly(text, day):
    rows = csv.DictReader(io.StringIO(text))
    contracts = sorted((expiry, float(r["Price"])) for r in rows
                       if r["Product"] == "VX" and r["Symbol"].startswith("VX/") and (expiry := parse(r["Expiration Date"])) > day)
    if any((b.year - a.year) * 12 + b.month - a.month != 1 for (a, _), (b, _) in zip(contracts, contracts[1:])):
        raise ValueError("missing or duplicate VX month")
    return [v for _, v in contracts]


def fetch(keys, net):
    today = dt.datetime.now(ZoneInfo("America/Chicago")).date()
    days = [today - DAY * i for i in range(7, -1, -1)]
    prices = each([d for d in days if d.weekday() < 5], lambda d: _monthly(net.text(URL + d.isoformat()), d), 2)
    for values in prices.values():
        if isinstance(values, Exception):
            raise values
    return {k: [(d, v[int(k) - 1]) for d, v in prices.items() if len(v) >= int(k)] or LookupError("no VX settlement") for k in keys}
