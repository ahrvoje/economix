"""Taiwan Stock Exchange, OpenAPI. It has only the newest numbers, so the history must come from the older snapshots. Keys:
index/TAIEX     closing value, days of the current month
share/CODE      closing price of the last day, TWD, for example share/2330 (TSMC)
revenue/CODE    sales of the company in one month, thousand TWD: last month, the month before and the same month of the year before"""
import datetime as dt
import json

from ..net import each

URL = "https://openapi.twse.com.tw/v1/"
RECENT_ONLY = True
FILES = {"index": "indicesReport/MI_5MINS_HIST", "share": "exchangeReport/STOCK_DAY_ALL", "revenue": "opendata/t187ap05_L"}
SALES = "營業收入-"


def page(key):
    return "https://openapi.twse.com.tw/"


def _date(text):
    """1151224 or 11511: years since 1911, month, and a day if there is one."""
    return dt.date(int(text[:3]) + 1911, int(text[3:5]), int(text[5:] or 1))


def fetch(keys, net):
    def one(k):
        kind, code = k.split("/")
        rows = json.loads(net.get(URL + FILES[kind]))
        if kind == "index":
            return sorted((_date(r["Date"]), float(r["ClosingIndex"])) for r in rows)
        if kind == "share":
            return [(_date(r["Date"]), float(r["ClosingPrice"])) for r in rows if r["Code"] == code and r["ClosingPrice"]] or LookupError("no trade")
        r = next(r for r in rows if r["公司代號"] == code)
        month = _date(r["資料年月"])
        return [(month.replace(year=month.year - 1), float(r[SALES + "去年當月營收"])),
                ((month - dt.timedelta(days=1)).replace(day=1), float(r[SALES + "上月營收"])), (month, float(r[SALES + "當月營收"]))]
    return each(keys, one, 3)
