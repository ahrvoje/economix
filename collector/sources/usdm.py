"""US Drought Monitor (National Drought Mitigation Center). Key: AREA/CLASS, for example conus/D1: part of the area in % that is in
this class or a worse one. D0 abnormally dry, D1 moderate, D2 severe, D3 extreme, D4 exceptional drought. Each Tuesday."""
import csv
import datetime as dt
import io

from ..net import each
from ..periods import parse

URL = ("https://usdmdataservices.unl.edu/api/USStatistics/GetDroughtSeverityStatisticsByAreaPercent"
       "?aoi={}&startdate=1/1/2000&enddate={}&statisticsType=1")


def page(key):
    return "https://droughtmonitor.unl.edu/DmData/DataTables.aspx"


def fetch(keys, net):
    today = dt.date.today()

    def one(k):
        area, column = k.split("/")
        rows = csv.DictReader(io.StringIO(net.text(URL.format(area, f"{today.month}/{today.day}/{today.year}"), headers={"Accept": "text/csv"})))
        return sorted((parse(r["MapDate"]), float(r[column])) for r in rows)
    return each(keys, one)
