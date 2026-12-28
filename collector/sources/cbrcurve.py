"""Bank of Russia, zero coupon yield curve of rouble government bonds, each trading day. Key: the maturity in years: 0.25, 0.5, 0.75, 1, 2, 3, 5,
7, 10, 15, 20, 30. One request for each year, because the page is slow for a long range."""
import datetime as dt
import re

from ..net import each

URL = "https://www.cbr.ru/eng/hd_base/zcyc_params/?UniDbQuery.Posted=True&UniDbQuery.From=01.01.{0}&UniDbQuery.To=31.12.{0}"
MATURITIES = "0.25 0.5 0.75 1 2 3 5 7 10 15 20 30".split()
YEARS = 8


def page(key):
    return "https://www.cbr.ru/eng/hd_base/zcyc_params/"


def fetch(keys, net):
    this = dt.date.today().year

    def year(y):
        rows = [re.findall(r">\s*([\d.,]+)\s*</", r) for r in re.findall(r"(?s)<tr>(.*?)</tr>", net.text(URL.format(y)))]
        if [c.replace(",", ".") for c in next(r for r in rows if len(r) == len(MATURITIES))] != MATURITIES:
            raise ValueError("the maturities of the table changed")
        return [r for r in rows if len(r) == len(MATURITIES) + 1]
    years = each(range(this - YEARS + 1, this + 1), year, 4)
    if isinstance(years[this], Exception) and isinstance(years[this - 1], Exception):
        raise years[this]
    rows = [r for y in years.values() if not isinstance(y, Exception) for r in y]

    def one(k):
        i = MATURITIES.index(k) + 1
        return sorted((dt.datetime.strptime(r[0], "%d.%m.%Y").date(), float(r[i])) for r in rows)
    return each(keys, one)
