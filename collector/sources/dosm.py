"""Department of Statistics Malaysia, OpenDOSM. Key: DATASET/COLUMN?filter=value&..., for example cpi_headline/index?division=overall.
The filters must select one series. The datasets are in https://open.dosm.gov.my/data-catalogue."""
import json
from urllib.parse import parse_qsl

from ..net import each
from ..periods import parse

URL = "https://api.data.gov.my/opendosm?id={}&limit=5000{}"


def page(key):
    return "https://open.dosm.gov.my/data-catalogue/" + key.split("/")[0]


def fetch(keys, net):
    def one(k):
        path, _, q = k.partition("?")
        data, column = path.split("/")
        rows = json.loads(net.get(URL.format(data, "&filter=" + ",".join(f"{v}@{c}" for c, v in parse_qsl(q)) if q else "")))
        out = {parse(r["date"]): float(r[column]) for r in rows if r[column] is not None}
        return sorted(out.items()) if len(out) == sum(r[column] is not None for r in rows) > 0 else LookupError(f"{len(rows)} rows for {len(out)} periods")
    return each(keys, one, 3)
