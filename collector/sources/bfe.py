"""Swiss Federal Office of Energy, open data. Keys: gas/REGION/COLUMN with REGION EU, Germany, Austria, Italy, France and
COLUMN percent or twh (gas in storage each day, a copy of the AGSI data), and hydro/COLUMN (Swiss reservoirs each week, GWh), for example hydro/TotalCH."""
import csv
import io

from ..net import each
from ..periods import parse

GAS, HYDRO = "https://www.bfe-ogd.ch/ogd102_fuellstand_gasspeicher.csv", "https://www.bfe-ogd.ch/ogd17/ogd17_fuellungsgrad_speicherseen.csv"
COLUMN = {"percent": "Lagerkapazitaet_prozent", "twh": "Speicherstand_TWh"}


def page(key):
    return "https://www.energiedashboard.admin.ch/gas/speicher" if key.startswith("gas") else "https://www.energiedashboard.admin.ch/strom/fuellungsgrad"


def fetch(keys, net):
    def rows(url):
        return list(csv.DictReader(io.StringIO(net.text(url))))

    def one(k):
        if k.startswith("hydro"):
            points = [(parse(r["Datum"]), r[f"{k.split('/')[1]}_speicherinhalt_gwh"]) for r in rows(HYDRO)]
        else:
            _, region, column = k.split("/")
            points = [(parse(r["Datum"]), r[COLUMN[column]]) for r in rows(GAS) if r["Speicherregion"] == region]
        return sorted((d, float(v)) for d, v in points if v) or LookupError("no data for this key")
    return each(keys, one)
