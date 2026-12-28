"""National Bureau of Statistics of China. Key: month/LEAF.INDICATOR or quarter/LEAF.INDICATOR with the codes of the data tree. To find
them, call new/queryIndexTreeAsync?pid=&code=1 (2 for quarters) and new/queryIndicatorsByCid?cid=LEAF in the folder of API.
LEAF.INDICATOR+LEAF.INDICATOR joins the parts of one series that the publisher splits by period.
The end /-100 is for a rate that the publisher writes as 'same month last year = 100': 101.5 becomes 1.5."""
import datetime as dt
import json
from collections import defaultdict

from ..net import each
from ..periods import parse

API = "https://data.stats.gov.cn/dg/website/publicrelease/en/web/external/stream/esData"
TREE = {"month": ("fc982599aa684be7969d7b90b1bd0e84", "MM", "-"), "quarter": ("a94b8b7365a94874968cabbe392cf679", "SS", "-Q")}


def page(key):
    return "https://data.stats.gov.cn/dg/website/page.html"


def _parts(key):
    freq, codes, *shift = key.split("/")
    return freq, [c.split(".") for c in codes.split("+")], float(shift[0]) if shift else 0


def fetch(keys, net):
    wanted = defaultdict(set)
    for k in keys:
        freq, codes, _ = _parts(k)
        for leaf, indicator in codes:
            wanted[freq, leaf].add(indicator)

    def one(g):
        root, end, sign = TREE[g[0]]
        body = {"cid": g[1], "indicatorIds": sorted(wanted[g]), "daCatalogId": "", "das": [{"text": "National", "value": "000000000000"}],
                "showType": "1", "dts": [f"200001{end}-{dt.date.today().year}{12 if end == 'MM' else '04'}{end}"], "rootId": root}
        found = defaultdict(list)
        for p in json.loads(net.get(API, json=body))["data"]:
            for v in p["values"]:
                if v["value"] not in ("", None):
                    found[v["_id"]].append((parse(p["code"][:4] + sign + str(int(p["code"][4:6]))), float(v["value"])))
        return found
    leaves = each(wanted, one, 4)

    def series(k):
        freq, codes, shift = _parts(k)
        out = {}
        for leaf, indicator in codes:
            if isinstance(leaves[freq, leaf], Exception):
                raise leaves[freq, leaf]
            out.update(leaves[freq, leaf].get(indicator, []))
        return [(d, round(v + shift, 6)) for d, v in sorted(out.items())] or LookupError("no data for this key")
    return each(keys, series)
