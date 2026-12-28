"""ECB Data Portal. Key: FLOW/SERIES, for example EXR/D.USD.EUR.SP00.A"""
import csv
import io
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://data-api.ecb.europa.eu/service/data/{}/{}?format=csvdata&detail=dataonly"


def page(key):
    flow, k = key.split("/")
    return f"https://data.ecb.europa.eu/data/datasets/{flow}/{flow}.{k}"


def groups(keys):
    """Join keys that differ in one dimension only: one request gives them all."""
    out = []
    flows = defaultdict(list)
    for k in keys:
        flow, dims = k.split("/")
        flows[flow, dims.count(".")].append(dims.split("."))
    for (flow, n), rows in flows.items():
        best = None
        for p in range(n + 1):
            g = defaultdict(list)
            for r in rows:
                g[tuple(r[:p] + r[p + 1:])].append(r[p])
            if best is None or len(g) < len(best[1]):
                best = p, g
        for rest, vals in best[1].items():
            for i in range(0, len(vals), 25):
                part = vals[i:i + 25]
                dims = list(rest[:best[0]]) + ["+".join(part)] + list(rest[best[0]:])
                out.append((flow, ".".join(dims), [f"{flow}/" + ".".join(list(rest[:best[0]]) + [v] + list(rest[best[0]:])) for v in part]))
    return out


def fetch(keys, net):
    def one(group):
        flow, dims, _ = group
        found = defaultdict(list)
        for row in csv.DictReader(io.StringIO(net.text(URL.format(flow, dims)))):
            if row["OBS_VALUE"] not in ("", "NaN"):
                found[row["KEY"].replace(".", "/", 1)].append((parse(row["TIME_PERIOD"]), float(row["OBS_VALUE"])))
        return found
    gs = [(f, d, tuple(ks)) for f, d, ks in groups(keys)]
    out = {}
    for g, found in each(gs, one, 6).items():
        for k in g[2]:
            out[k] = found if isinstance(found, Exception) else sorted(found[k]) if found.get(k) else LookupError("no data for this key")
    return out
