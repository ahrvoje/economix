"""ACER, prices of liquefied natural gas in the EU. Key: heading of the file without the unit, for example EU PRICE and LNG BENCHMARK (EUR/MWh).
The benchmark is the EU price minus the price of the TTF contract for the next month. So EU PRICE minus LNG BENCHMARK is the TTF price."""
import csv
import io

from ..periods import parse

URL = "https://aegis.acer.europa.eu/terminal/price_assessments/historical_data"


def page(key):
    return "https://aegis.acer.europa.eu/terminal/price_assessments"


def fetch(keys, net):
    rows = list(csv.DictReader(io.StringIO(net.text(URL))))
    return {k: sorted((parse(r["DATE"]), float(v)) for r in rows if (v := r.get(f"{k} (EUR/MWh)"))) or LookupError("no data for this key") for k in keys}
