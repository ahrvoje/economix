"""Bank of Japan, time series data search. Key: DB/CODE, for example FM01/STRDCLUCON (overnight call rate, daily average)
and MD01/MABS1AN11 (monetary base). The databases are in https://www.stat-search.boj.or.jp/info/api_manual_en.pdf"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db={}&code={}&startDate=199001"


def page(key):
    return "https://www.stat-search.boj.or.jp/index_en.html"


def fetch(keys, net):
    def one(k):
        rows = list(csv.reader(io.StringIO(net.text(URL.format(*k.split("/"))))))
        head = next(i for i, r in enumerate(rows) if r and r[0] == "SERIES_CODE")
        day, value = rows[head].index("SURVEY_DATES"), rows[head].index("VALUES")
        return sorted((parse(r[day] if len(r[day]) != 6 else r[day][:4] + "-" + r[day][4:]), float(r[value])) for r in rows[head + 1:] if len(r) > value and r[value] not in ("", "null"))
    return each(keys, one, 2)
