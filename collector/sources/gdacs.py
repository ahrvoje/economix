"""Global Disaster Alert and Coordination System (European Commission and United Nations): red alerts of the last 120 days.
It has headlines only, no series."""
import datetime as dt
import json

from ..geo import GEO
from ..model import N

URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?alertlevel=red&fromdate={}&todate={}"
ISO2 = {g.iso3: g.code for g in GEO.values() if g.iso3}


def news(net):
    today = dt.date.today()
    rows = [f["properties"] for f in json.loads(net.get(URL.format(today - dt.timedelta(120), today)))["features"]]
    return [N(r["fromdate"] + "Z", ISO2.get(r["iso3"], "WORLD"), "gdacs", "Red alert: " + r["name"] + ("" if r["eventtype"] == "FL" else ", " + r["severitydata"]["severitytext"].strip()), r["url"]["report"])
            for r in sorted(rows, key=lambda r: r["fromdate"], reverse=True)]
