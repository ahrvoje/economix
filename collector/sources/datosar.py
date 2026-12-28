"""Argentina, time series of the national administration (INDEC and ministries). Key: series ID, for example 148.3_INIVELNAL_DICI_M_26
(consumer prices). To find an ID: https://apis.datos.gob.ar/series/api/search?q=words"""
import json

from ..net import each
from ..periods import parse

URL = "https://apis.datos.gob.ar/series/api/series?ids={}&limit=5000&format=json"


def page(key):
    return f"https://datos.gob.ar/series/api/series/?ids={key}"


def fetch(keys, net):
    return each(keys, lambda k: sorted((parse(d), float(v)) for d, v in json.loads(net.get(URL.format(k)))["data"] if v is not None), 3)
