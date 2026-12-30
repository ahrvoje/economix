"""OMIP German baseload electricity futures. Keys w1, m2, q3, y4 etc. count listed deliveries from the front."""
import datetime as dt
import re
from collections import defaultdict

RECENT_ONLY = True
URL = "https://www.omip.pt/en/plazo-hoy"


def page(key):
    return URL


def _prices(text):
    """Front contracts and later deliveries appear in separate lists. Verify the sequence before assigning ranks."""
    groups = defaultdict(list)
    for code, year, price in re.findall(r'get_chart/FDB(WK\d\d|M[A-Z]{3}|Q[1-4]|YR)-(\d\d)"><span [^>]+>[^<]+</span>\s*<span class="price [^"]+">€(-?[\d.]+)</span>', text):
        y = 2000 + int(year)
        if code.startswith("WK"):
            n = dt.date.fromisocalendar(y, int(code[2:]), 1).toordinal() // 7
        elif code.startswith("M"):
            n = y * 12 + "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split().index(code[1:])
        elif code.startswith("Q"):
            n = y * 4 + int(code[1])
        else:
            n = y
        groups[code[0].lower()].append((n, float(price)))
    out = {}
    for kind, prices in groups.items():
        prices.sort()
        if any(b != a + 1 for (a, _), (b, _) in zip(prices, prices[1:])):
            raise ValueError(f"gap or duplicate in German {kind} contracts")
        out[kind] = [v for _, v in prices]
    return out


def fetch(keys, net):
    text = net.text(URL)
    date, = set(re.findall(r"Prices at (\d{4}-\d\d-\d\d)", text))
    day, prices = dt.date.fromisoformat(date), _prices(text)
    out = {}
    for k in keys:
        group = prices.get(k[0], [])
        count = 4 if k[0] == "w" else 6
        out[k] = [(day, group[int(k[1:]) - 1])] if len(group) == count else LookupError(f"incomplete {k[0]} curve")
    return out
