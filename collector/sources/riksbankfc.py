"""Sveriges Riksbank, forecasts of the newest monetary policy round. Key: series, for example SEQRATENAYNA (policy rate, quarterly average),
SEDMENAYNA (policy rate that the market expects), SEMCPIFNAYNA (CPIF), SEMCPIFFEXYNA (CPIF without energy), SEQGDPNAYCA (GDP),
SEQLABUEASA (unemployment). The list is at https://api.riksbank.se/monetary_policy_data/v1/forecasts/series_ids"""
import json

from ..net import each
from ..periods import parse

API = "https://api.riksbank.se/monetary_policy_data/v1/forecasts"


def page(key):
    return "https://www.riksbank.se/en-gb/statistics/monetary-policy-data/"


def _data(k, net):
    new = json.loads(net.get(API + "/policy_rounds"))["data"][-1]
    return json.loads(net.get(f"{API}?series={k}&policy_round_name={new}"))["data"][0]["vintages"]


def fetch(keys, net):
    def one(k):
        data = _data(k, net)
        rows = (data[-1] if isinstance(data, list) else data)["observations"]
        return sorted((parse(r["dt"]), float(r["value"])) for r in rows if r["value"] is not None)
    return each(keys, one, 2)


def vintages(keys, net):
    def one(k):
        data = _data(k, net)
        return parse((data[-1] if isinstance(data, list) else data)["metadata"]["policy_round_end_dtm"])
    return {k: d for k, d in each(keys, one, 2).items() if not isinstance(d, Exception)}
