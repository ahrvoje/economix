"""Centre for Research on Energy and Clean Air, Russia Fossil Tracker (estimates). Keys: day/value_eur (exports of all fossil fuels from
Russia, EUR for each day) and month/region/fuel, for example month/EU/Gas (average for each day of the month, EUR).
Regions: EU, China, India, Türkiye, Others and so on. Fuels: Oil, Gas, Coal."""
import datetime as dt
import json

from ..net import each
from ..periods import parse

URL = "https://api.russiafossiltracker.com/v0/"


def page(key):
    return "https://www.russiafossiltracker.com/"


def fetch(keys, net):
    today = dt.date.today()

    def one(k):
        kind, *rest = k.split("/")
        if kind == "day":
            rows = json.loads(net.get(URL + "counter?format=json&date_from=2021-01-01&aggregate_by=date"))["data"]
            return sorted((parse(r["date"]), float(r[rest[0]])) for r in rows if parse(r["date"]) < today - dt.timedelta(7))      # newer days are not complete
        region, fuel = rest
        rows = json.loads(net.get(URL + "chart/monthly_payments?format=json"))["data"]
        return sorted((parse(r["month"]), float(r[fuel])) for r in rows
                      if r["destination_region"] == region and r["variable"] == "value_eur" and r["month"][:7] < today.isoformat()[:7]) or LookupError("no data for this key")
    return each(keys, one)
