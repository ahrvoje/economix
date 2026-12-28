"""B3, the exchange of Brazil: closing values of an index for each trading day of the last ten years. Key: IBOV (Ibovespa).
The terms permit personal use. They do not permit to make an index or a product from the data."""
import base64
import datetime as dt
import json

from ..net import each

URL = "https://sistemaswebb3-listados.b3.com.br/indexStatisticsProxy/IndexCall/GetPortfolioDay/"
YEARS = 10


def page(key):
    return f"https://sistemaswebb3-listados.b3.com.br/indexStatisticsPage/daily-evolution/{key}?language=en-us"


def _year(net, key, year):
    """One table for each year: a row for each day, a column for each month."""
    ask = json.dumps({"index": key, "language": "en-us", "year": str(year)}, separators=(",", ":"))
    rows = json.loads(net.get(URL + base64.b64encode(ask.encode()).decode()))["results"]
    cells = ((r["day"], m, r[f"rateValue{m}"]) for r in rows for m in range(1, 13))
    return [(dt.date(year, m, d), float(v.replace(",", ""))) for d, m, v in cells if v]


def fetch(keys, net):
    this = dt.date.today().year

    def one(k):
        parts = each(range(this - YEARS, this + 1), lambda y: _year(net, k, y), 4)
        for p in parts.values():
            if isinstance(p, Exception):       # a year is missing: do not return a history with a gap
                raise p
        return sorted(x for p in parts.values() for x in p)
    return each(keys, one, 2)
