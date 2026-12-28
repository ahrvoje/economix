"""Statistics offices with a PxWeb server. Key: server/path/table.px?variable=code&time variable=*

server: hr = Croatian Bureau of Statistics, mk = State Statistical Office of North Macedonia, xk = Kosovo Agency of Statistics.
Each variable of the table must be in the key. A table can keep the year and the month in two time variables.
"""
import datetime as dt
import json
import re
import time
from collections import defaultdict
from urllib.parse import quote

from ..net import each

SERVERS = {"hr": "https://web.dzs.hr/PXWeb", "mk": "https://makstat.stat.gov.mk/PXWeb", "xk": "https://askdata.rks-gov.net"}
GAP = 1.1       # seconds between two requests to one server: the limit is 10 requests in 10 seconds
MONTHS = {m: i for names in ("I II III IV V VI VII VIII IX X XI XII", "January February March April May June July August September October November December")
          for i, m in enumerate(names.split(), 1)}

UNUSED = r"Total|Annual average|I-XII|P[12]"      # totals and half-years


def page(key):
    server, path = key.split("?")[0].split("/", 1)
    folder, table = path.rsplit("/", 1)
    return f"{SERVERS[server]}/pxweb/en/{quote(folder.split('/')[0])}/{quote(folder.replace('/', '__'))}/{quote(table)}/"


def period(text):
    """Labels of the time variables -> (scale, date), or None for a total. Any other text is an error, so that no month is lost."""
    text = text.replace("\u041c", "M")            # some months of North Macedonia have a Cyrillic letter
    if not (y := re.search(r"(?:19|20)\d\d", text)):
        raise ValueError(f"no year in {text!r}")
    year, rest = int(y[0]), (text[:y.start()] + text[y.end():]).strip(" ./")
    if re.fullmatch(UNUSED, rest):
        return None
    if not rest:
        return "1y", dt.date(year, 1, 1)
    if m := re.fullmatch(r"(?:Q|TM|QM)-?0?([1-4])", rest):
        return "1q", dt.date(year, int(m[1]) * 3 - 2, 1)
    if m := re.fullmatch(r"M?(\d\d)", rest):
        return "1m", dt.date(year, int(m[1]), 1)
    if rest in MONTHS:
        return "1m", dt.date(year, MONTHS[rest], 1)
    raise ValueError(f"unknown period {text!r}")


def fetch(keys, net):
    servers = defaultdict(lambda: defaultdict(dict))
    for k in keys:
        server, rest = k.split("/", 1)
        path, q = rest.split("?")
        servers[server][path][k] = dict(x.split("=", 1) for x in q.split("&"))

    def one(server):
        out = {}
        for path, wanted in servers[server].items():
            try:
                js = _load(net, server, path, wanted.values())
            except Exception as e:
                js = e
            for k, codes in wanted.items():
                try:
                    if isinstance(js, Exception):
                        raise js
                    out[k] = _series(js, codes)
                except Exception as e:
                    out[k] = e
            time.sleep(GAP)
        return out
    return {k: v for s, got in each(servers, one).items() for k, v in (dict.fromkeys((k for t in servers[s].values() for k in t), got) if isinstance(got, Exception) else got).items()}


def _load(net, server, path, wanted):
    """All keys of one table in one request."""
    codes = defaultdict(set)
    for w in wanted:
        for var, code in w.items():
            codes[var].add(code)
    query = [{"code": v, "selection": {"filter": "all", "values": ["*"]} if c == {"*"} else {"filter": "item", "values": sorted(c)}} for v, c in codes.items()]
    return json.loads(net.get(f"{SERVERS[server]}/api/v1/en/{quote(path)}", json={"query": query, "response": {"format": "json-stat2"}}))


def _series(js, codes):
    """The finest scale of the table: months if it has months and quarters."""
    cells = [(0, "")]
    for var, size in zip(js["id"], js["size"]):
        cat = js["dimension"][var]["category"]
        pick = [(i, cat["label"][c]) for c, i in cat["index"].items()] if codes[var] == "*" else [(cat["index"][codes[var]], "")]
        cells = [(n * size + i, f"{t} {label}") for n, t in cells for i, label in pick]
    found = defaultdict(dict)
    for n, text in cells:
        if (p := period(text)) and js["value"][n] is not None:
            found[p[0]][p[1]] = float(js["value"][n])
    if not found:
        raise LookupError("no values")
    return sorted(found[min(found, key=("1m", "1q", "1y").index)].items())
