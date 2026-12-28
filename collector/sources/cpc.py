"""NOAA Climate Prediction Center. Key WEIGHT.KIND: degree days of the United States for each day, for example UtilityGas.Heating
(weighted with the number of gas customers), Population.Heating, Population.Cooling; unit: degree days in Fahrenheit, base 65.
Key nino34/relative: sea temperature in the central Pacific each week, difference to normal minus the same difference for all tropical seas, °C."""
import datetime as dt
import re

from ..net import each
from ..periods import parse

URL = "https://ftp.cpc.ncep.noaa.gov/htdocs/degree_days/weighted/daily_data/{}/{}.txt"
NINO, SST = "nino34/relative", "https://www.cpc.ncep.noaa.gov/data/indices/rel_wksst9120.txt"


def page(key):
    return "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/" + ("enso_advisory/ensodisc.shtml" if key == NINO else "cdus/degree_days/")


def _nino(net):
    """Each line has the week, then the regions 1+2, 3, 3.4 and 4."""
    rows = re.findall(r"(?m)^ (\d\d[A-Z]{3}\d{4})(?:\s*-?\d+\.\d){2}\s*(-?\d+\.\d)", net.text(SST))
    return [(dt.datetime.strptime(d.title(), "%d%b%Y").date(), float(v)) for d, v in rows]


def fetch(keys, net):
    this = dt.date.today().year

    def one(x):
        if x == NINO:
            return _nino(net)
        rows = {(r := line.split("|"))[0]: r[1:] for line in net.text(URL.format(x[1], x[0])).splitlines() if "|" in line}
        return [(parse(d), float(v)) for d, v in zip(rows["Region"], rows["CONUS"]) if v.strip()]
    days = [k for k in keys if k != NINO]
    files = each([(k, y) for k in days for y in range(this - 9, this + 1)] + [NINO] * (NINO in keys), one, 4)
    out = {NINO: files[NINO]} if NINO in keys else {}
    for k in days:
        years = [files[k, y] for y in range(this - 9, this + 1)]
        points = sorted(p for v in years if not isinstance(v, Exception) for p in v)        # the file of a new year can be absent on its first days
        out[k] = points or years[-1]
    return out
