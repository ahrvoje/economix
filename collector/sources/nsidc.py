"""US National Snow and Ice Data Center, Sea Ice Index. Key: north (Arctic) or south (Antarctic). Daily extent in million square km."""
import csv
import datetime as dt
import io

from ..net import each

URL = "https://noaadata.apps.nsidc.org/NOAA/G02135/{}/daily/data/{}_seaice_extent_daily_v4.0.csv"


def page(key):
    return "https://nsidc.org/sea-ice-today"


def fetch(keys, net):
    def one(k):
        rows = csv.reader(io.StringIO(net.text(URL.format(k, k[0].upper()))))
        return [(dt.date(int(r[0]), int(r[1]), int(r[2])), float(r[3])) for r in rows if r and r[0].strip().isdigit()]
    return each(keys, one)
