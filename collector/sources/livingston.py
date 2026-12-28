"""Livingston Survey of the Philadelphia Fed: economists forecast the US economy twice a year, in June and December. Median values.
Key: a sheet with values for the last day of a month, for example SPIF (S&P 500). It gives the newest survey: the end of its month,
of the months 6 and 12 months later, and of a later year."""
import datetime as dt
import io

import openpyxl

from ..net import each

SITE = "https://www.philadelphiafed.org/"
FILES = SITE + "-/media/FRBP/Assets/Surveys-And-Data/livingston-survey/"


def page(key):
    return SITE + "surveys-and-data/real-time-data-research/livingston-survey"


def _rows(net, file, sheet):
    return list(openpyxl.load_workbook(io.BytesIO(net.get(FILES + file)), data_only=True)[sheet].iter_rows(values_only=True))


def fetch(keys, net):
    def one(k):
        head, *rows = _rows(net, "historical-data/medians.xlsx", k)
        r = dict(zip(head, [r for r in rows if isinstance(r[0], dt.datetime)][-1]))
        year, month = r["Date"].year * 12, r["Date"].year * 12 + r["Date"].month - 1
        targets = {"ZM": month, "6M": month + 6, "12M": month + 12, "1Y": year + 23, "2Y": year + 35}      # 1Y and 2Y are a December
        return sorted((dt.date(m // 12, m % 12 + 1, 1), float(r[f"{k}_{c}"])) for c, m in targets.items() if isinstance(r[f"{k}_{c}"], (int, float)))
    return each(keys, one, 1)


def vintages(keys, net):
    """The day on which the newest survey was published."""
    return dict.fromkeys(keys, max(r[1] for r in _rows(net, "livingston-release-dates.xlsx", "Dates") if isinstance(r[1], dt.datetime)).date())
