"""Eurostat. Key: dataset?dim=code&dim=code&geo=XX. The codes must select exactly one series."""
import json
from collections import defaultdict
from urllib.parse import parse_qsl, urlencode

from ..net import each
from ..periods import parse

URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{}?format=JSON&lang=EN&{}"


def page(key):
    return f"https://ec.europa.eu/eurostat/databrowser/view/{key.split('?')[0]}/default/table?lang=en"


def fetch(keys, net):
    groups = defaultdict(dict)
    for k in keys:
        data, q = k.split("?")
        q = dict(parse_qsl(q))
        groups[data, urlencode(sorted((a, b) for a, b in q.items() if a != "geo"))][q.get("geo", "")] = k

    def one(group):
        data, q = group
        geos = [("geo", g) for g in groups[group] if g]
        return json.loads(net.get(URL.format(data, q + "&" + urlencode(geos))))
    out = {}
    for g, js in each(groups, one, 6).items():
        for geo, k in groups[g].items():
            try:
                if isinstance(js, Exception):
                    raise js
                out[k] = _series(js, geo)
            except Exception as e:
                out[k] = e
    return out


def _series(js, geo):
    ids, size, values = js["id"], js["size"], js["value"]
    offset, step, n = 0, {}, 1
    for d, s in zip(reversed(ids), reversed(size)):
        step[d], n = n, n * s
    for d, s in zip(ids, size):
        index = js["dimension"][d]["category"]["index"]
        if d == "geo" and geo:
            if geo not in index:
                raise LookupError(f"no data for geo={geo}")
            offset += index[geo] * step[d]
        elif d != "time" and s != 1:
            raise LookupError(f"not one series: {d} has {list(index)[:12]}")
    times = js["dimension"]["time"]["category"]["index"]
    out = [(parse(t), float(values[str(offset + i * step["time"])])) for t, i in times.items() if values.get(str(offset + i * step["time"])) is not None]
    if not out:
        raise LookupError("no values")
    return sorted(out)
