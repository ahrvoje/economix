"""World Bank indicators. Key: XX/INDICATOR with a two-letter country code, for example HR/NY.GDP.MKTP.KD.ZG.
Groups: 1W world, XC euro area, EU. Another database than WDI: XX/INDICATOR@15"""
import json
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://api.worldbank.org/v2/country/{}/indicator/{}?format=json&per_page=30000{}"


def page(key):
    geo, ind = key.split("/")
    return f"https://data.worldbank.org/indicator/{ind.split('@')[0]}?locations={geo}"


def fetch(keys, net):
    groups = defaultdict(dict)
    for k in keys:
        geo, ind = k.split("/")
        groups[ind][geo] = k

    def one(ind):
        code, _, db = ind.partition("@")
        geos = sorted(groups[ind])
        js = json.loads(net.get(URL.format(";".join(geos) if len(geos) <= 40 else "all", code, f"&source={db}" if db else "")))
        if len(js) < 2:
            raise LookupError(str(js)[:120])
        found = defaultdict(list)
        for r in js[1] or []:
            if r["value"] is not None:
                found[r["country"]["id"]].append((parse(r["date"]), float(r["value"])))
        return found
    out = {}
    for ind, found in each(groups, one, 4).items():
        for geo, k in groups[ind].items():
            out[k] = found if isinstance(found, Exception) else sorted(found[geo]) if found.get(geo) else LookupError("no data for this key")
    return out
