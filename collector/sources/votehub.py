"""VoteHub, averages of US opinion polls (CC BY 4.0). Key: average/answer, for example trump_approval/approve: % of the persons asked, daily."""
import json

from ..net import each
from ..periods import parse

URL = "https://polling.votehub.com/averages/{}/values"


def page(key):
    return "https://votehub.com/polls/"


def fetch(keys, net):
    def one(k):
        average, answer = k.split("/")
        return sorted((parse(d), float(v[answer]["average"])) for d, v in json.loads(net.get(URL.format(average))).items() if v.get(answer)) or LookupError("no data for this key")
    return each(keys, one)
