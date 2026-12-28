"""National Bureau of Statistics of China, market prices of important means of production (steel, coal, metals, farm goods), one table for each
ten days. Key: start of the product name, for example Rebar or Shanxi Superior Mixed Coal. Unit CNY for each tonne; CNY for each kg for Polysilicon and Live Hog.
The point has the date of the last of the ten days. Read two years at first, then refresh the latest year."""
import datetime as dt
import html
import re

from ..net import each

LIST = "https://www.stats.gov.cn/english/PressRelease/"
PAGES = 13
RECENT_ONLY = True
# The January 2026 translation changed. The grade, unit and previous price agree across the change.
OLD = {"Live Pig (External Triple Crossbreed)": "Live Hog (Three-way Crossbred)", "Soybean": "Soybean (Soy)"}


def page(key):
    return LIST


def _table(text):
    """{product: price} of one release"""
    rows = [[html.unescape(re.sub(r"<[^>]+>|\s+", " ", c)).strip() for c in re.findall(r"(?s)<td.*?</td>", tr)] for tr in re.findall(r"(?s)<tr.*?</tr>", text)]
    return {re.sub(r"\s+", " ", r[0]): float(r[2]) for r in rows if len(r) == 5 and re.fullmatch(r"\d+(\.\d+)?", r[2])}


def fetch_history(keys, net):
    return fetch(keys, net, pages=28)


def fetch(keys, net, pages=PAGES):
    lists = each([LIST + (f"index_{n}.html" if n else "") for n in range(pages)], net.text, 4)
    links = {}
    for t in lists.values():
        if isinstance(t, Exception):
            raise t
        for url, month, day, year in re.findall(r'href="\./([^"]+)"[^>]*>[^<]*Means of Production in Circulation,\s*(\w+)\s+\d+\s*-\s*(\d+),\s*(\d{4})', t):
            links[LIST + url] = dt.datetime.strptime(f"{day} {month} {year}", "%d %B %Y").date()
    tables = each(links, lambda u: _table(net.text(u)), 4)
    out = {}
    for k in keys:
        points = [(links[u], v) for u, t in tables.items() if not isinstance(t, Exception) for name, v in t.items() if OLD.get(name, name).startswith(k)]
        out[k] = sorted(points) if len({d for d, _ in points}) == len(points) > 0 else LookupError("no data, or more than one product has this name")
    return out
