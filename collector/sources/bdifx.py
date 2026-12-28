"""Banca d'Italia, exchange rates portal: daily rates of 160 currencies since 1999. Key: BASE/QUOTE, the price of one BASE in QUOTE.
One of the two is USD or EUR, for example USD/NGN, EUR/RSD and GBP/USD. The direction is fixed by the bank: USD/GBP does not exist.
Currencies with a reference rate of the ECB: cross rates from it. All others: indicative rates from institutional or market sources."""
import csv
import datetime as dt

from ..net import each

URL = "https://tassidicambio.bancaditalia.it/terzevalute-wf-web/rest/v1.0/dailyTimeSeries?startDate=1999-01-01&endDate={}&baseCurrencyIsoCode={}&currencyIsoCode={}&lang=en"
# First day with the present unit of the currency in all sources. One unit is a million old ones, so older rates are another series.
NEW_UNIT = {"VES": dt.date(2021, 10, 5), "AOA": dt.date(2000, 1, 3)}


def page(key):
    return "https://tassidicambio.bancaditalia.it/terzevalute-wf-ui-web/"


def fetch(keys, net):
    def one(k):
        base, quote = k.split("/")
        money, foreign = (base, quote) if base in ("USD", "EUR") else (quote, base)
        out = []
        for r in csv.DictReader(x for x in net.text(URL.format(dt.date.today(), foreign, money)).splitlines() if not x.startswith("#")):
            if r["Rate convention"].startswith("Foreign currency amount for 1") != (money == base):
                raise ValueError(f"the bank publishes the opposite direction: {r['Rate convention']}")
            d = dt.date.fromisoformat(r["Reference date (CET)"])
            if r["Rate"] != "N.A." and d >= NEW_UNIT.get(foreign, d):
                out.append((d, float(r["Rate"])))
        return sorted(out)
    return each(keys, one, 4)
