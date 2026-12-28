"""ECB Survey of Monetary Analysts, newest round (eight a year; the results come on the day after the monetary policy decision).
Key: item/measure, for example DFR/MEDIAN and DFR/P25. Items: DFR (deposit facility rate after coming meetings and at the end of coming
quarters), ESTR, EURIBOR_3M, GERMAN_10Y, FRENCH_10Y, ITALIAN_10Y, SPANISH_10Y; for quarters HIC (inflation, change on the year before),
HEF (core inflation), YER (real GDP, change on the quarter before) and URX (unemployment rate). Measures: MEDIAN, P25, P75. All in %."""
import csv
import datetime as dt
import io
import re

from ..net import each

SITE = "https://www.ecb.europa.eu"
LIST = SITE + "/stats/ecb_surveys/sma/html/index_include.en.html"


def page(key):
    return SITE + "/stats/ecb_surveys/sma/html/index.en.html"


def _rows(net):
    files = re.findall(r'href="([^"]*/ecb\.smar(\d{6})_[^"]*\.csv)"', net.text(LIST))
    return list(csv.DictReader(io.StringIO(net.text(SITE + max(files, key=lambda x: x[1])[0]))))


def _date(text):
    """Some rounds write 31/12/2026, others 2026-12-31."""
    return dt.datetime.strptime(text.split()[0], "%d/%m/%Y" if "/" in text else "%Y-%m-%d").date()


def fetch(keys, net):
    rows = [r for r in _rows(net) if r["category"] == "_Z" and r["date_descr"] != "long run"]

    def one(k):
        item, measure = k.split("/")
        return sorted((_date(r["time_stamp"]), float(r["value"])) for r in rows if r["item"] == item and r["measure"] == measure)
    return each(keys, one)


def vintages(keys, net):
    return dict.fromkeys(keys, _date(_rows(net)[0]["vintage_date"]))
