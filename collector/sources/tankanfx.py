"""Bank of Japan, Tankan survey: the exchange rate that large manufacturers assume for the present fiscal year (April to March).
Keys: USD (yen for one dollar) and EUR (yen for one euro). Each survey (March, June, September, December) gives one point, from 2020."""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=CO&code={}"
ITEM = {"USD": "118", "EUR": "119"}
ROUND = {"5": 1, "4": 2, "3": 3, "2": 4}        # a digit of the code names the survey: March, June, September, December


def page(key):
    return "https://www.boj.or.jp/en/statistics/tk/index.htm"


def fetch(keys, net):
    def one(k):
        codes = {f"TK99F1000{ITEM[k]}DFY{digit}1000": quarter for digit, quarter in ROUND.items()}
        rows = csv.reader(io.StringIO(net.text(URL.format(",".join(codes)))))
        head = next(r for r in rows if r and r[0] == "SERIES_CODE")
        year, value = head.index("SURVEY_DATES"), head.index("VALUES")
        return sorted((parse(f"{r[year]}-Q{codes[r[0]]}"), float(r[value])) for r in rows if r and r[0] in codes and r[value] not in ("", "null"))
    return each(keys, one)
