"""Ember, electricity. Keys: price/HRV (price for the next day, EUR/MWh, average of a UTC day; the code is ISO 3) and
share/HRV/Solar or twh/HRV/Net imports (each month: share of generation in %, or TWh; groups by name, for example share/EU/Wind)"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://files.ember-energy.org/public-downloads/"
PRICE = URL + "price/outputs/european_wholesale_electricity_price_data_daily.csv"
MONTH = URL + "generation/outputs/release_generation_monthly_global.csv"
COLUMN = {"share": "Share of generation (%)", "twh": "Generation (TWh)"}


def page(key):
    return "https://ember-energy.org/data/" + ("european-wholesale-electricity-price-data/" if key.startswith("price") else "monthly-electricity-data/")


def fetch(keys, net):
    def one(url):
        found = {}
        for r in csv.DictReader(io.StringIO(net.text(url))):
            if url == PRICE:
                cells = [(f"price/{r['ISO3 Code']}", r["Price (EUR/MWhe)"])]
            else:
                cells = [(f"{kind}/{r['ISO 3 code'] or r['Area']}/{r['Electricity source']}", r[c]) for kind, c in COLUMN.items()]
            for k, v in cells:
                if k in keys and v:
                    found.setdefault(k, []).append((parse(r["Date"]), float(v)))
        return found
    keys = set(keys)
    files = each({PRICE if k.startswith("price") else MONTH for k in keys}, one)
    return {k: f if isinstance(f := files[PRICE if k.startswith("price") else MONTH], Exception) else sorted(f[k]) if k in f else LookupError("no data for this key") for k in keys}
