"""CFTC commitments of traders, futures only. Key: report/contract code/field, for example
tff/13874A/lev_money_positions_long (financial futures) or disagg/088691/m_money_positions_long_all (commodities)"""
import json
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = ("https://publicreporting.cftc.gov/resource/{}.json?$select=report_date_as_yyyy_mm_dd,cftc_contract_market_code,{}"
       "&$where=cftc_contract_market_code%20in({})&$limit=50000")
REPORT = {"tff": "gpe5-46if", "disagg": "72hh-3qpy"}


def page(key):
    return "https://publicreporting.cftc.gov/d/" + REPORT[key.split("/")[0]]


def fetch(keys, net):
    fields, codes = defaultdict(set), defaultdict(set)
    for k in keys:
        report, code, field = k.split("/")
        fields[report].add(field)
        codes[report].add(code)

    def rows(report):
        found = defaultdict(list)
        cs = sorted(codes[report])
        for i in range(0, len(cs), 12):
            url = URL.format(REPORT[report], ",".join(sorted(fields[report])), ",".join(f"%27{c}%27" for c in cs[i:i + 12]))
            for r in json.loads(net.get(url)):
                d = parse(r["report_date_as_yyyy_mm_dd"])
                for f in fields[report]:
                    if f in r:
                        found[f"{report}/{r['cftc_contract_market_code']}/{f}"].append((d, float(r[f])))
        return found
    got = each(fields, rows)

    def one(k):
        found = got[k.split("/")[0]]
        if isinstance(found, Exception):
            raise found
        if not found.get(k):
            raise LookupError("no data for this key")
        return sorted(found[k])
    return each(keys, one)
