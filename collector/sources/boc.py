"""Bank of Canada, Valet service. Key: name of a series, for example AVG.INTWO (CORRA) and V80691303 (3-month treasury bill, auction).
Do not use the bond yield groups: their data belongs to CanDeal, and the Bank does not permit reuse."""
import json

from ..net import each
from ..periods import parse

URL = "https://www.bankofcanada.ca/valet/observations/{}/json"


def page(key):
    return f"https://www.bankofcanada.ca/valet/series/{key}"


def fetch(keys, net):
    def one(k):
        return sorted((parse(r["d"]), float(r[k]["v"])) for r in json.loads(net.get(URL.format(k)))["observations"] if r.get(k, {}).get("v") not in (None, ""))
    return each(keys, one, 4)
