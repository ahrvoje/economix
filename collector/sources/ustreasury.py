"""US Treasury, daily par yield curves and bill rates. Key: file/column, for example yield_curve/10 Yr (nominal),
real_yield_curve/10 YR and bill_rates/13 WEEKS COUPON EQUIVALENT. One file has the complete history.
hqm/10 Years is the monthly average par yield of high quality corporate bonds (AAA, AA and A; 2, 5, 10 and 30 years)."""
import csv
import datetime as dt
import io

import xlrd

from ..net import each

SITE = "https://home.treasury.gov/"
DAILY = SITE + "resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/all/all?type=daily_treasury_{}&field_tdr_date_value=all&page&_format=csv"
HQM = SITE + "system/files/226/hqm_qh_pars.xls"


def page(key):
    kind = key.split("/")[0]
    if kind == "hqm":
        return SITE + "data/treasury-coupon-issues-and-corporate-bond-yield-curve/corporate-bond-yield-curve"
    return SITE + f"resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_{kind}"


def _hqm(net, column):
    sheet = xlrd.open_workbook(file_contents=net.get(HQM)).sheet_by_index(0)
    rows = [sheet.row_values(i) for i in range(sheet.nrows)]
    i = next(r for r in rows if column in r).index(column)
    return [(dt.datetime.strptime(r[0], "%b %Y").date(), float(r[i])) for r in rows if str(r[0])[-4:].isdigit() and r[i] != ""]


def fetch(keys, net):
    def one(k):
        kind, column = k.split("/")
        if kind == "hqm":
            return sorted(_hqm(net, column))
        rows = csv.DictReader(io.StringIO(net.text(DAILY.format(kind))))
        return sorted((dt.datetime.strptime(r["Date"], "%m/%d/%Y").date(), float(r[column])) for r in rows if r[column])
    return each(keys, one)
