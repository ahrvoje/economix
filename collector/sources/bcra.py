"""Central Bank of Argentina, monetary statistics. Key: the number of a variable, for example 44 (TAMAR rate of private banks) and 150 (repo between
banks, 1 day). List: https://api.bcra.gob.ar/estadisticas/v4.0/Monetarias"""
import json

from ..net import each
from ..periods import parse

URL = "https://api.bcra.gob.ar/estadisticas/v4.0/Monetarias/{}?limit=3000"


def page(key):
    return "https://www.bcra.gob.ar/en/statistics/"


def fetch(keys, net):
    def one(k):
        rows = json.loads(net.get(URL.format(k)))["results"][0]["detalle"]
        return sorted((parse(r["fecha"]), float(r["valor"])) for r in rows)
    return each(keys, one, 2)
