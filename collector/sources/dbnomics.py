"""DBnomics, a free mirror of many publishers. Key: PROVIDER/DATASET/SERIES. Check that the mirror is current before use."""
import json

from ..net import each
from ..periods import parse

URL = "https://api.db.nomics.world/v22/series?series_ids={}&observations=1&metadata=0&limit=1000"


def page(key):
    return f"https://db.nomics.world/{key}"


def fetch(keys, net):
    keys = list(keys)
    parts = [tuple(keys[i:i + 20]) for i in range(0, len(keys), 20)]
    out = {k: LookupError("no data for this key") for k in keys}

    def one(part):
        return json.loads(net.get(URL.format(",".join(part))))["series"]["docs"]
    for part, docs in each(parts, one, 3).items():
        if isinstance(docs, Exception):
            out.update(dict.fromkeys(part, docs))
            continue
        for d in docs:
            pts = [(parse(p), float(v)) for p, v in zip(d["period_start_day"], d["value"]) if isinstance(v, (int, float))]
            if pts:
                out[f"{d['provider_code']}/{d['dataset_code']}/{d['series_code']}"] = sorted(pts)
    return out
