"""US Federal Deposit Insurance Corporation. The service gives lists of banks, so this module or the service adds them. Keys:
count       failed banks in each complete month; a month without a failure is 0
assets      total assets of these banks, thousand USD
unrealised  securities of all banks, market value minus cost, thousand USD, each quarter about 50 days after its end. Before 2012
            some banks have no values"""
import datetime as dt
import json
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://api.fdic.gov/banks/"
FAILED = URL + "failures?fields=NAME,FAILDATE,QBFASSET&sort_by=FAILDATE&sort_order=DESC&limit=10000&format=json"
BOOKS = URL + "financials?filters=REPDTE%3A%5B20120101%20TO%2020991231%5D&agg_by=REPDTE&agg_sum_fields=SCHA,SCHF,SCAA,SCAF&agg_limit=1000&limit=0&format=json"
ADD = {"count": lambda bank: 1, "assets": lambda bank: float(bank["QBFASSET"] or 0)}


def page(key):
    return "https://www.fdic.gov/bank-failures/failed-bank-list" if key in ADD else "https://api.fdic.gov/banks/docs/"


def fetch(keys, net):
    def one(k):
        if k == "unrealised":        # held to maturity and available for sale: value F minus cost A
            rows = [r["data"] for r in json.loads(net.get(BOOKS))["data"]]
            return sorted((parse(r["REPDTE"]), float(r["sum_SCHF"] - r["sum_SCHA"] + r["sum_SCAF"] - r["sum_SCAA"])) for r in rows)
        total, add, now = defaultdict(float), ADD[k], dt.date.today()
        for r in json.loads(net.get(FAILED))["data"]:
            total[dt.datetime.strptime(r["data"]["FAILDATE"], "%m/%d/%Y").date().replace(day=1)] += add(r["data"])
        months = [dt.date(y, m, 1) for y in range(1980, now.year + 1) for m in range(1, 13) if dt.date(y, m, 1) < now.replace(day=1)]
        return [(m, total[m]) for m in months]
    return each(keys, one)
