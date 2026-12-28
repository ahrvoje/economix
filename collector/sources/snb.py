"""Swiss National Bank data portal. Key: CUBE/D0 or CUBE/D0,D1, for example snbgwdchfsgw/TG (sight deposits, total)
and snbimfra/T2,T1 (foreign currency reserves, USD mn). The codes are in https://data.snb.ch/api/cube/CUBE/dimensions/en"""
import csv
import io
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://data.snb.ch/api/cube/{}/data/csv/en"


def page(key):
    return f"https://data.snb.ch/en/topics/snb/cube/{key.split('/')[0]}"


def fetch(keys, net):
    def one(cube):
        found = defaultdict(list)
        for r in csv.reader(io.StringIO(net.text(URL.format(cube))), delimiter=";"):
            if len(r) > 2 and r[0][:2] in ("19", "20") and r[-1]:      # the first lines are a header; days without a number are empty
                found[",".join(r[1:-1])].append((parse(r[0]), float(r[-1])))
        return found
    cubes, out = each({k.split("/")[0] for k in keys}, one, 4), {}
    for k in keys:
        cube, code = k.split("/")
        got = cubes[cube]
        out[k] = got if isinstance(got, Exception) else sorted(got[code]) if got.get(code) else LookupError("no data for this key")
    return out
