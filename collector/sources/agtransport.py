"""US Department of Agriculture, AgTransport platform. Key: table/column, for example ehs5-yac3/gulf_to_japan (ocean rate for grain),
shh3-9ecm/percent_idle (share of the container fleet without work), 4v3x-mj86/marine_gas_oil (ship fuel)"""
import json
from collections import defaultdict

from ..net import each
from ..periods import parse

DATE = {"ehs5-yac3": "date", "shh3-9ecm": "month", "4v3x-mj86": "day"}


def page(key):
    return "https://agtransport.usda.gov/d/" + key.split("/")[0]


def fetch(keys, net):
    columns = defaultdict(set)
    for k in keys:
        columns[k.split("/")[0]].add(k.split("/")[1])

    def one(k):
        table, column = k.split("/")
        url = f"https://agtransport.usda.gov/resource/{table}.json?$select={DATE[table]},{','.join(sorted(columns[table]))}&$limit=50000"
        return sorted((parse(r[DATE[table]]), float(r[column])) for r in json.loads(net.get(url)) if r.get(column))
    return each(keys, one)
