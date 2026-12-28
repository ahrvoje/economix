"""Eurostat Comext: EU trade by product. Key: reporter/partner/HS code/flow, for example EU27_2020/CN/850511/imports or
NL/CN/8486/exports. Values in EUR. Other indicator than the value: add /QUANTITY_IN_100KG."""
import json
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = ("https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/ds-045409?format=JSON&lang=EN&freq=M"
       "&reporter={}&{}&product={}&flow={}&indicators={}&sinceTimePeriod=2018-01")


def page(key):
    return "https://ec.europa.eu/eurostat/databrowser/view/ds-045409/legacyMultiFreq/table?lang=en"


def fetch(keys, net):
    groups = defaultdict(dict)
    for k in keys:
        reporter, partner, product, flow, *what = k.split("/")
        groups[reporter, product, {"imports": 1, "exports": 2}[flow], (what or ["VALUE_IN_EUROS"])[0]][partner] = k

    def one(g):
        reporter, product, flow, what = g
        partners = sorted(groups[g])
        return json.loads(net.get(URL.format(reporter, "&".join("partner=" + p for p in partners), product, flow, what)))
    out = {}
    for g, js in each(groups, one, 4).items():
        for partner, k in groups[g].items():
            if isinstance(js, Exception):
                out[k] = js
                continue
            place, times = js["dimension"]["partner"]["category"]["index"], js["dimension"]["time"]["category"]["index"]
            points = [(parse(t), float(v)) for t, i in times.items() if (v := js["value"].get(str(place.get(partner, -99) * len(times) + i))) is not None]
            out[k] = sorted(points) or LookupError("no data for this key")
    return out
