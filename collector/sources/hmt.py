"""HM Treasury, Forecasts for the UK economy: a monthly comparison of independent forecasts. Key: text in the head of a column,
for example CPI (Q4 on Q4, GDP, Official Bank rate, LFS unemployment. The value is the average of the forecasts made in the month of the
newest edition, for this year and the next. A column with Q4 in its head is about the fourth quarter, the others are about the year."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.gov.uk"
LIST = SITE + "/government/collections/data-forecasts"


def page(key):
    return LIST


def _book(net):
    edition = re.search(r'href="(/government/statistics/forecasts-for-the-uk-economy-[a-z]+-20\d\d)"', net.text(LIST))[1]      # the newest is the first
    return openpyxl.load_workbook(io.BytesIO(net.get(re.search(r'https://assets\.[^"]+\.xlsx', net.text(SITE + edition))[0])), read_only=True, data_only=True)


def fetch(keys, net):
    tables = [list(s.iter_rows(values_only=True)) for s in _book(net).worksheets]

    def one(k):
        out = []
        for rows in tables:
            title = next(str(c) for r in rows for c in r if c)                  # for example Table 2 - 2026: Growth in prices ...
            year = re.search(r"- (20\d\d)", title)
            head = next((r for r in rows if any(str(c).strip().casefold().startswith(k.casefold()) for c in r if c)), None)
            if year and head:
                i = next(i for i, c in enumerate(head) if c and str(c).strip().casefold().startswith(k.casefold()))
                mean = next(r[i] for r in rows if any("Received this month" in str(c) for c in r[:3]))
                out.append((dt.date(int(year[1]), 10 if "Q4" in head[i] else 1, 1), float(mean)))
        if not out:
            raise LookupError("no such column")
        return sorted(out)
    return each(keys, one)


def vintages(keys, net):
    return dict.fromkeys(keys, _book(net).properties.modified.date())
