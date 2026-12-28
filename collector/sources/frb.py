"""Federal Reserve Board, complete release files. Key: RELEASE/SERIES, for example H15/RIFLGFCY10_N.B
Releases: H15 rates, H41 balance sheet, H6 money, H8 banks, G17 industry, G19 consumer credit, CP commercial paper, SLOOS lending survey, Z1, CHGDEL.
The Board will close this service on 2027-07-01. After that, read the release pages."""
import io
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://www.federalreserve.gov/datadownload/Output.aspx?rel={}&filetype=zip"


def page(key):
    return f"https://www.federalreserve.gov/releases/{key.split('/')[0].lower()}/"


def fetch(keys, net):
    wanted = defaultdict(set)
    for k in keys:
        wanted[k.split("/")[0]].add(k.split("/")[1])

    def one(rel):
        found, points, name = {}, [], None
        with zipfile.ZipFile(io.BytesIO(net.get(URL.format(rel)))) as z, z.open(next(n for n in z.namelist() if n.endswith("_data.xml"))) as f:
            for event, el in ET.iterparse(f, ("start", "end")):
                tag = el.tag.rsplit("}", 1)[-1]
                if tag == "Series":
                    if event == "start":
                        name, points = el.get("SERIES_NAME"), []
                        points = points if name in wanted[rel] else None
                    else:
                        if points:
                            found[name] = sorted(points)
                        points = None
                        el.clear()
                elif tag == "Obs" and event == "end":
                    if points is not None and el.get("OBS_STATUS") == "A":
                        points.append((parse(el.get("TIME_PERIOD")), float(el.get("OBS_VALUE"))))
                    el.clear()
        return found
    out = {}
    for rel, found in each(wanted, one, 2).items():
        for k in wanted[rel]:
            out[f"{rel}/{k}"] = found if isinstance(found, Exception) else found.get(k) or LookupError("no data for this key")
    return out
