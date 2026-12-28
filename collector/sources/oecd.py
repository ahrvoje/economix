"""OECD data API (SDMX). Key: AGENCY,FLOW/SERIES, for example OECD.SDD.STES,DSD_STES@DF_CLI/USA.M.LI.IX._Z.AA.IX._Z.H
Write all dimensions. Group related series to stay within the hourly request limit."""
import csv
import io
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://sdmx.oecd.org/public/rest/data/{}/{}?format=csvfile"


def page(key):
    agency, flow = key.split("/")[0].split(",")[:2]
    return f"https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]={flow}&df[ag]={agency}"


def fetch(keys, net):
    groups = defaultdict(list)
    for k in keys:
        flow, dims = k.split("/")
        parts = dims.split(".")
        # Economic Outlook has area, measure and frequency. The larger flows use frequency and unit.
        group = (parts[-1],) if len(parts) == 3 else (parts[1], parts[3])
        groups[flow, group].append(dims)

    def one(g):
        flow, _ = g
        selection = ".".join("+".join(sorted(set(column))) for column in zip(*(k.split(".") for k in groups[g])))
        requested = set(groups[g])
        found = defaultdict(list)
        rows = csv.reader(io.StringIO(net.text(URL.format(flow, selection))))
        head = next(rows)
        t, v = head.index("TIME_PERIOD"), head.index("OBS_VALUE")
        for r in rows:
            key = ".".join(r[1:t])
            if key in requested and r[v] not in ("", "NaN"):
                found[key].append((parse(r[t]), float(r[v])))
        return found
    out = {}
    for g, found in each(groups, one, 2).items():
        for k in groups[g]:
            out[f"{g[0]}/{k}"] = found if isinstance(found, Exception) else sorted(found[k]) if found.get(k) else LookupError("no data for this key")
    return out
