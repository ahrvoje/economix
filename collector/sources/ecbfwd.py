"""ECB yield curve as a path of rates: the instantaneous forward rates of AAA government bonds in the euro area, placed at their target dates.
The only key is path: the newest curve, one point for each of the next 12 quarters. Investors expect a short-term rate near this path,
but the path also contains a term premium and the high price of safe bonds."""
import csv
import datetime as dt
import io

from ..periods import parse

QUARTERS = range(3, 37, 3)          # maturities in months
_NAMES = {"".join(f"{n}{u}" for n, u in ((m // 12, "Y"), (m % 12, "M")) if n): m for m in QUARTERS}
URL = "https://data-api.ecb.europa.eu/service/data/YC/B.U2.EUR.4F.G_N_A.SV_C_YM.{}?format=csvdata&detail=dataonly&lastNObservations=1".format("+".join(f"IF_{n}" for n in _NAMES))


def page(key):
    return "https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/euro_area_yield_curves/html/index.en.html"


def _curve(net):
    """Date of the curve and {maturity in months: rate}"""
    rows = list(csv.DictReader(io.StringIO(net.text(URL))))
    return parse(rows[0]["TIME_PERIOD"]), {_NAMES[r["DATA_TYPE_FM"][3:]]: float(r["OBS_VALUE"]) for r in rows}


def fetch(keys, net):
    day, curve = _curve(net)
    points = []
    for m, v in sorted(curve.items()):
        n = day.year * 12 + day.month - 1 + m
        points.append((dt.date(n // 12, n % 12 + 1, 1), v))
    return {k: points if k == "path" else LookupError("the only key is path") for k in keys}


def vintages(keys, net):
    return dict.fromkeys(keys, _curve(net)[0])
