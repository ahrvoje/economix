"""World Bank, Global Economic Prospects (January and June): real GDP growth in %. Key: two-letter code of the World Bank, for example BA, KV (Kosovo)
and the groups 1T world, 1E advanced economies, EM emerging markets, Z4 East Asia and Pacific, Z7 Europe and Central Asia,
ZJ Latin America, ZQ Middle East and North Africa, 8S South Asia, ZG Sub-Saharan Africa."""
import json

from ..periods import parse

URL = "https://api.worldbank.org/v2/country/all/indicator/NYGDPMKTPKDZ?format=json&per_page=30000&source=27"


def page(key):
    return "https://databank.worldbank.org/source/global-economic-prospects"


def fetch(keys, net):
    out = {k: [] for k in keys}
    for r in json.loads(net.get(URL))[1]:
        if r["country"]["id"] in out and r["value"] is not None:
            out[r["country"]["id"]].append((parse(r["date"]), float(r["value"])))
    return {k: sorted(v) or LookupError("no data for this key") for k, v in out.items()}


def vintages(keys, net):
    return dict.fromkeys(keys, parse(json.loads(net.get(URL))[0]["lastupdated"]))
