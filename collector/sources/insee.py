"""INSEE (France), macroeconomic database BDM. Key: number of the series (idbank), for example 001565530"""
import xml.etree.ElementTree as ET

from ..periods import parse

URL = "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/{}"


def page(key):
    return f"https://www.insee.fr/en/statistiques/serie/{key}"


def fetch(keys, net):
    out = {k: LookupError("no data for this key") for k in keys}
    for s in ET.fromstring(net.get(URL.format("+".join(sorted(keys))))).iter("Series"):
        pts = [(parse(o.get("TIME_PERIOD")), float(o.get("OBS_VALUE"))) for o in s.iter("Obs") if o.get("OBS_VALUE") not in (None, "", "NaN")]
        if pts:
            out[s.get("IDBANK")] = sorted(pts)
    return out
