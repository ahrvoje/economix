"""US National Oceanic and Atmospheric Administration. Keys: co2/weekly, co2/monthly (Mauna Loa, parts per million),
nino34/weekly (sea temperature in the central Pacific, difference to normal in °C; above 0.5 El Niño, below -0.5 La Niña)."""
import csv
import datetime as dt
import io
import re

from ..net import each

CO2 = "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_{}_mlo.csv"
SST = "https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for"


def page(key):
    return "https://gml.noaa.gov/ccgg/trends/" if key.startswith("co2") else "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml"


def fetch(keys, net):
    def one(k):
        if k == "nino34/weekly":
            # week, then temperature and difference for Nino1+2, Nino3, Nino3.4, Nino4; a minus sign can touch the number before it
            rows = re.findall(r"^ (\d\d[A-Z]{3}\d{4})((?:\s*-?\d+\.\d){8})", net.text(SST), re.M)
            return [(dt.datetime.strptime(d.title(), "%d%b%Y").date(), float(re.findall(r"-?\d+\.\d", v)[5])) for d, v in rows]
        weekly = k == "co2/weekly"
        lines = [x for x in net.text(CO2.format({"co2/weekly": "weekly", "co2/monthly": "mm"}[k])).splitlines() if not x.startswith("#")]
        return [(dt.date(int(r["year"]), int(r["month"]), int(r["day"]) if weekly else 1), float(r["average"]))
                for r in csv.DictReader(lines) if float(r["average"]) > 0]
    return each(keys, one)
