"""Banco de Portugal, BPstat. Key: DOMAIN/DATASET/SERIES, for example 26/690b7b36fd36c0dbe249c48cbbc39524/12099459 (10-year government bond, daily).
Series 12099454 is 2 years, 12099457 is 5 years. Documents: https://bpstat.bportugal.pt/data/docs"""
import json

from ..net import each
from ..periods import parse

URL = "https://bpstat.bportugal.pt/data/v1/domains/{}/datasets/{}/?lang=EN&obs_last_n=2600"


def page(key):
    return "https://bpstat.bportugal.pt/serie/" + key.split("/")[2]


def fetch(keys, net):
    def one(k):
        domain, dataset, series = k.split("/")
        js = json.loads(net.get(URL.format(domain, dataset)))
        place = {str(c["dimension_id"]): str(c["category_id"]) for s in js["extension"]["series"] if str(s["id"]) == series for c in s["dimension_category"]}
        n = 0
        for dim, size in zip(js["id"][:-1], js["size"]):        # the last dimension is the date
            n = n * size + list(js["dimension"][dim]["category"]["index"]).index(place[dim])
        days = list(js["dimension"]["reference_date"]["category"]["index"])
        cells = ((d, js["value"].get(str(n * len(days) + i))) for i, d in enumerate(days))
        return sorted((parse(d), float(v)) for d, v in cells if v is not None)
    return each(keys, one, 2)
