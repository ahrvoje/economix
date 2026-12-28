"""National Bank of Ukraine. Key: an indicator of the key rates list, for example KEY_PolicyRate (daily).
List: https://bank.gov.ua/NBUStatService/v1/statdirectory/key?json&start=20261201&end=20261228"""
import datetime as dt
import json

from ..net import each
from ..periods import parse

URL = "https://bank.gov.ua/NBUStatService/v1/statdirectory/key?json&start=20180101&end={:%Y%m%d}&id_api={}"


def page(key):
    return "https://bank.gov.ua/en/monetary/archive-rish"


def fetch(keys, net):
    def one(k):
        return sorted((parse(r["dt"]), float(r["value"])) for r in json.loads(net.get(URL.format(dt.date.today(), k))) if r["value"] is not None)
    return each(keys, one, 2)
