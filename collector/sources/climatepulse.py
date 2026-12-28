"""Copernicus Climate Pulse (ERA5 reanalysis), daily world averages. Key: file/column: air/2t (air temperature in °C), air/ano_91-20
(difference to 1991-2020), sea/sst (sea surface, 60 south to 60 north), sea/ano_91-20. The newest days are preliminary."""
import csv

from ..net import each
from ..periods import parse

URL = "https://sites.ecmwf.int/data/climatepulse/data/series/era5_daily_series_{}.csv"
FILES = {"air": "2t_global", "sea": "sst_60S-60N_ocean"}


def page(key):
    return "https://pulse.climate.copernicus.eu/"


def fetch(keys, net):
    def one(k):
        name, column = k.split("/")
        lines = [x for x in net.text(URL.format(FILES[name])).splitlines() if x and not x.startswith("#")]
        return [(parse(r["date"]), float(r[column])) for r in csv.DictReader(lines) if r[column]]
    return each(keys, one)
