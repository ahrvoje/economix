"""Ministry of Finance Japan, foreign exchange. All amounts in JPY 100 mn. Keys:
intervention/quarter   amount of foreign exchange intervention in a quarter, without a sign. Since 2022 all of it bought yen.
week/SIDE/ITEM         net purchases of securities in a week: SIDE assets (by Japanese investors abroad) or liabilities (by foreigners
                       in Japan), ITEM equity, bonds (long-term debt), bills (short-term debt) or total"""
import csv
import datetime as dt
import re

from ..net import each
from ..periods import parse

URL = "https://www.mof.go.jp/policy/international_policy/reference/"
FILES = {"intervention": "feio/foreign_exchange_intervention_operations.csv", "week": "itn_transactions_in_securities/week.csv"}
QUARTERS = {"January - March": 1, "April - June": 2, "July - September": 3, "October - December": 4}
COLUMNS = {f"{side}/{item}": first + i for side, first in (("assets", 1), ("liabilities", 12)) for item, i in (("equity", 2), ("bonds", 5), ("bills", 9), ("total", 10))}


def page(key):
    return {"intervention": "https://www.mof.go.jp/english/policy/international_policy/reference/feio/index.html",
            "week": "https://www.mof.go.jp/english/policy/international_policy/reference/itn_transactions_in_securities/index.html"}[key.split("/")[0]]


def _number(text):
    return float(text.replace(",", ""))


def fetch(keys, net):
    def one(k):
        kind, item = k.split("/", 1)
        rows, out = csv.reader(net.text(URL + FILES[kind], "cp932").splitlines()), []
        for r in rows:
            if kind == "intervention" and item == "quarter" and (m := re.fullmatch(r"(\w+ - \w+) (\d{4})", r[3].strip() if len(r) > 6 else "")):
                out.append((parse(f"{m[2]}-Q{QUARTERS[m[1]]}"), _number(r[6])))
            elif kind == "week" and r and re.match(r"(19|20)\d\d\D", r[0]):      # 2026．12．13～12．19, or 2025．12．28～2026．1．3
                n = re.findall(r"\d+", r[0])
                out.append((dt.date(int([x for x in n if len(x) == 4][-1]), int(n[-2]), int(n[-1])), _number(r[COLUMNS[item]])))
        return sorted(out) or LookupError("no data for this key")
    return each(keys, one)
