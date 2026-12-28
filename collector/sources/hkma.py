"""Hong Kong Monetary Authority. Key: path/field below market-data-and-statistics, for example
daily-monetary-statistics/daily-figures-interbank-liquidity/closing_balance (aggregate balance, HKD mn).
The fields are in https://apidocs.hkma.gov.hk/documentation/market-data-and-statistics/"""
import json

from ..net import each
from ..periods import parse

URL = "https://api.hkma.gov.hk/public/market-data-and-statistics/{}?pagesize=1000&offset={}"


def page(key):
    return "https://apidocs.hkma.gov.hk/documentation/market-data-and-statistics/" + key.rsplit("/", 1)[0]


def fetch(keys, net):
    def table(path):
        rows = []
        while len(rows) % 1000 == 0 and len(rows) < 4000:
            part = json.loads(net.get(URL.format(path, len(rows))))["result"]["records"]
            rows += part
            if not part:
                break
        return rows
    tables = each({k.rsplit("/", 1)[0] for k in keys}, table, 2)

    def one(k):
        path, field = k.rsplit("/", 1)
        if isinstance(tables[path], Exception):
            raise tables[path]
        day = next(f for f in tables[path][0] if f.startswith("end_of_"))
        return sorted((parse(r[day]), float(r[field])) for r in tables[path] if r.get(field) is not None)
    return each(keys, one)
