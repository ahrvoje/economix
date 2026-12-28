"""Statistics Sweden (SCB). Key: TABLE/CONTENT, for example TAB6590/000007ZN. Only for tables with no dimension except time."""
import json

from ..net import each
from ..periods import parse

URL = "https://statistikdatabasen.scb.se/api/v2/tables/{}/data?lang=en&outputFormat=json-stat2&valueCodes[ContentsCode]={}&valueCodes[Tid]=*"


def page(key):
    return f"https://statistikdatabasen.scb.se/api/v2/tables/{key.split('/')[0]}?lang=en"


def fetch(keys, net):
    def one(k):
        js = json.loads(net.get(URL.format(*k.split("/"))))
        values = js["value"]
        return sorted((parse(t), float(values[i])) for t, i in js["dimension"]["Tid"]["category"]["index"].items() if values[i] is not None)
    return each(keys, one, 4)
