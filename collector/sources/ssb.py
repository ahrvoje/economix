"""Statistics Norway. Key: TABLE?variable=code&... with all variables of the table except the time, for example
14706?KPIavledetSerie=KPI-JAE&ContentsCode=KPIJustIndMnd (CPI-ATE). The codes are in https://data.ssb.no/api/v0/en/table/TABLE"""
import json
from urllib.parse import parse_qsl

from ..net import each
from ..periods import parse

URL = "https://data.ssb.no/api/v0/en/table/"


def page(key):
    return "https://www.ssb.no/en/statbank/table/" + key.split("?")[0]


def fetch(keys, net):
    def one(k):
        table, q = k.split("?")
        query = [{"code": c, "selection": {"filter": "item", "values": [v]}} for c, v in parse_qsl(q)]
        js = json.loads(net.get(URL + table, json={"query": query, "response": {"format": "json-stat2"}}))
        times = js["dimension"]["Tid"]["category"]["index"]
        return sorted((parse(t.replace("K", "Q")), float(js["value"][i])) for t, i in times.items() if js["value"][i] is not None)
    return each(keys, one, 3)
