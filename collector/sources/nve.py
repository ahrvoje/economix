"""NVE (Norway), water in the reservoirs of the power plants at the end of each week. Key: AREA/FIELD, for example NO0/fylling_TWh
(energy in the reservoirs of all Norway), EL2/fylling_TWh (price area NO2), NO0/kapasitet_TWh (capacity)."""
import json

from ..periods import parse

URL = "https://biapi.nve.no/magasinstatistikk/api/Magasinstatistikk/HentOffentligData"


def page(key):
    return "https://www.nve.no/energi/analyser-og-statistikk/magasinstatistikk/"


def fetch(keys, net):
    found = {}
    for r in json.loads(net.get(URL)):
        for field in ("fylling_TWh", "kapasitet_TWh"):
            found.setdefault(f"{r['omrType']}{r['omrnr']}/{field}", []).append((parse(r["dato_Id"]), float(r[field])))
    return {k: sorted(found[k]) if k in found else LookupError("no data for this key") for k in keys}
