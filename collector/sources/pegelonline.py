"""German waterways administration, water levels. Key: station, for example KAUB (Rhine). Unit cm at the local gauge.
The service gives the last 31 days; the point of a day is its last measurement."""
import json

from ..net import each
from ..periods import parse


def page(key):
    return "https://www.pegelonline.wsv.de/gast/stammdaten?pegelnr=" + {"KAUB": "25900700", "DUISBURG-RUHRORT": "2770010"}.get(key, "")


def fetch(keys, net):
    def one(k):
        rows = json.loads(net.get(f"https://www.pegelonline.wsv.de/webservices/rest-api/v2/stations/{k}/W/measurements.json?start=P31D"))
        return sorted({parse(r["timestamp"]): float(r["value"]) for r in rows}.items())
    return each(keys, one)
