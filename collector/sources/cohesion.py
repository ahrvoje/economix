"""European Commission, cohesion open data platform. Key: DATASET/COLUMN/MS, for example pbbz-hmfu/total_net_payments/HR

Each value is the sum of all programmes of the country in EUR. Payments add up from the start of the period to the end of the year.
pbbz-hmfu = period 2021-2027, gayr-92qh = period 2014-2020.
"""
import datetime as dt
import json
from collections import defaultdict

from ..net import each

SITE = "https://cohesiondata.ec.europa.eu"
URL = SITE + "/resource/{0}.json?$select=ms,year,sum({1})%20as%20amount&$group=ms,year&$order=year&$limit=5000"


def page(key):
    return f"{SITE}/d/{key.split('/')[0]}"


def fetch(keys, net):
    def table(name):
        found = defaultdict(list)
        for r in json.loads(net.get(URL.format(*name))):
            if r.get("amount"):
                found[r.get("ms")].append((dt.date(int(r["year"]), 1, 1), float(r["amount"])))
        return found
    tables = each({tuple(k.split("/")[:2]) for k in keys}, table, 2)

    def one(k):
        *name, ms = k.split("/")
        found = tables[tuple(name)]
        if isinstance(found, Exception):
            raise found
        return sorted(found[ms]) if ms in found else LookupError("no data for this key")
    return each(keys, one)
