"""US Energy Information Administration, Short-Term Energy Outlook. Key: SERIES for the months before the release,
SERIES/forecast for the later months, for example WTIPUUS and WTIPUUS/forecast. The newest months before the release
can be estimates of the EIA: about one month for US prices, three to four months for US quantities and for the world."""
import io
import json
import zipfile

from ..periods import parse

URL = "https://www.eia.gov/opendata/bulk/STEO.zip"


def page(key):
    return f"https://www.eia.gov/outlooks/steo/data/browser/?v=8&f=M&linechart={key.split('/')[0]}"


def _load(net):
    with zipfile.ZipFile(io.BytesIO(net.get(URL))) as z, z.open("STEO.txt") as f:
        for line in f:
            d = json.loads(line)
            if d.get("series_id", "").endswith(".M"):
                yield d["series_id"].split(".")[1], d


def fetch(keys, net):
    out = {k: LookupError("no data for this key") for k in keys}
    for name, d in _load(net):
        release = parse(d["last_updated"]).replace(day=1)
        points = sorted((parse(f"{p[:4]}-{p[4:]}"), float(v)) for p, v in d["data"] if v is not None)
        for k, part in ((name, [x for x in points if x[0] < release]), (name + "/forecast", [x for x in points if x[0] >= release])):
            if k in out and part:
                out[k] = part
    return out


def vintages(keys, net):
    """The release date of the outlook"""
    made = {name: parse(d["last_updated"]) for name, d in _load(net)}
    return {k: made[n] for k in keys if (n := k.split("/")[0]) in made}
