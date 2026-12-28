"""NASA Goddard Institute, surface temperature analysis. Key: GLB (world), NH, SH or ZonAnn. Difference to the average of 1951-1980 in °C."""
import csv
import datetime as dt
import io

from ..net import each

URL = "https://data.giss.nasa.gov/gistemp/tabledata_v4/{}.Ts+dSST.csv"


def page(key):
    return "https://data.giss.nasa.gov/gistemp/"


def fetch(keys, net):
    def one(k):
        rows = list(csv.reader(io.StringIO(net.text(URL.format(k)))))[2:]
        return [(dt.date(int(r[0]), m, 1), float(r[m])) for r in rows if r for m in range(1, 13) if r[m].strip("*")]
    return each(keys, one)
