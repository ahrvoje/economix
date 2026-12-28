"""Norges Bank, projections of the newest Monetary Policy Report (March, June, September, December), from its data file. Key: quarter/name
for Policy rate (average of the quarter), Output gap, CPI and CPI-ATE (core; both the change on the year before in %), or year/name for
a row of its Table 3, for example year/Gross domestic product (GDP) and year/Annual wages, accrued (change on the year before in %)."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.norges-bank.no"
LIST = SITE + "/en/news-events/publications/Monetary-Policy-Report/"


def page(key):
    return LIST


def _report(net):
    year, number = max(re.findall(r"/Monetary-Policy-Report/(\d{4})/mpr-(\d)\1/", net.text(LIST)))
    return net.text(f"{LIST}{year}/mpr-{number}{year}/")


def fetch(keys, net):
    file = re.search(r'href="([^"]*/data-mpr[^"]*\.xlsx[^"]*)"', _report(net))[1]
    book = openpyxl.load_workbook(io.BytesIO(net.get(SITE + file)), read_only=True, data_only=True)
    quarters, years = (list(book[name].iter_rows(values_only=True)) for name in ("Data A", "Data D"))

    def one(k):
        kind, name = k.split("/", 1)
        if kind == "quarter":
            names = next(r for r in quarters if r[0] == "Date")
            col = next(i for i, c in enumerate(names) if re.match(re.escape(name) + r"( \(|,|$)", str(c)))
            return [(r[0].date(), float(r[col])) for r in quarters if isinstance(r[0], dt.datetime) and r[col] is not None]
        head = next(r for r in years if str(r[2]).isdigit())
        row = years[next(i for i, r in enumerate(years) if str(r[0]).strip() == name) - 1]      # the numbers are beside the Norwegian name
        return [(dt.date(int(y), 1, 1), float(c.split()[0].replace(",", "."))) for y, c in zip(head, row) if str(y).isdigit()]
    return each(keys, one)


def vintages(keys, net):
    day = re.search(r"<dd>(\d{1,2} [A-Z][a-z]+ \d{4}) \d\d:\d\d</dd>", _report(net))[1]
    return dict.fromkeys(keys, dt.datetime.strptime(day, "%d %B %Y").date())
