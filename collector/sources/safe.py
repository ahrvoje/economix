"""China, State Administration of Foreign Exchange. Keys:
reserves/fx, reserves/gold, reserves/total   official reserve assets, USD 100 mn (one workbook for each year, from 2020)
settlement/ITEM                              net sales of foreign exchange by customers to their banks (settlement minus sales),
                                             USD 100 mn, for example settlement/Balance, settlement/Trade in goods,
                                             settlement/Capital and Financial Account, settlement/Portfolio investment
parity/USD, parity/EUR                       central parity of the renminbi, set each morning, CNY for 100 units (from 2018)"""
import datetime as dt
import io
import re

import openpyxl
import xlrd

from ..net import each

SITE = "https://www.safe.gov.cn"
LISTS = {"reserves": SITE + "/en/ForexReserves/index.html", "settlement": SITE + "/en/2023/0215/2048.html", "parity": SITE + "/AppStructured/hlw/RMBQuery.do"}
ROWS = {"fx": "外汇储备", "gold": "黄金", "total": "合计"}
CURRENCIES = {"USD": "美元", "EUR": "欧元"}


def page(key):
    return LISTS[key.split("/")[0]]


def _workbook(net, url, sheet):
    """The rows of the first workbook that a page links to."""
    link = SITE + re.search(r'/en/file/file/[^"]+\.xlsx?', net.text(url))[0]
    if link.endswith(".xls"):
        s = xlrd.open_workbook(file_contents=net.get(link)).sheet_by_index(0)
        return [s.row_values(i) for i in range(s.nrows)]
    book = openpyxl.load_workbook(io.BytesIO(net.get(link)), read_only=True, data_only=True)
    return list((book[sheet] if sheet else book.worksheets[0]).iter_rows(values_only=True))


def _reserves(net):
    pages = re.findall(r'href="(/en/[^"]+)"[^>]*>\s*Official Reserve Assets\s*[（(]20[2-9]\d[）)]', net.text(LISTS["reserves"]))
    found = {k: {} for k in ROWS}
    for rows in each(pages, lambda u: _workbook(net, SITE + u, None), 4).values():
        if isinstance(rows, Exception):
            raise rows
        months = next(r for r in rows if "Item" in str(r[0]))
        for k, text in ROWS.items():
            for m, v in zip(months[1:], next(r for r in rows if text in str(r[0]))[1:]):
                m, v = f"{m:.2f}" if isinstance(m, float) else str(m), str(v or "").replace("\xa0", "").strip()
                if re.fullmatch(r"20\d\d\.\d\d", m) and v:
                    found[k][dt.date(int(m[:4]), int(m[5:]), 1)] = float(v)
    return found


def _settlement(net):
    rows = _workbook(net, LISTS["settlement"], "in USD (Monthly)")
    months = next(r for r in rows if r[0] == "Item")
    first, end = (next(i for i, r in enumerate(rows) if str(r[0]).startswith(t)) for t in ("III. Balance", "IV. "))
    return {re.sub(r"^(III\.|[\d.]*|Including:)\s*", "", str(r[0]).strip()): {m.date(): v for m, v in zip(months, r) if isinstance(m, dt.datetime) and v is not None}
            for r in rows[first:end]}


def _parity(net):
    def year(y):         # one query can have a year at most
        text = net.text(LISTS["parity"], data={"startDate": f"{y}-01-01", "endDate": f"{y}-12-31", "queryYN": "true"})
        text = re.sub(r"<!--.*?-->|&nbsp;|\s", "", text[text.index('id="InfoTable"'):], flags=re.S)
        return [re.findall(r"<t[dh][^>]*>([^<]*)</t[dh]>", row) for row in text.split("<tr")]
    found = {k: {} for k in CURRENCIES}
    for rows in each(range(2018, dt.date.today().year + 1), year, 4).values():
        if isinstance(rows, Exception):
            raise rows
        head = next(r for r in rows if r and r[0] == "日期")
        for r in rows:
            if r and re.fullmatch(r"20\d\d-\d\d-\d\d", r[0]):
                for k, text in CURRENCIES.items():
                    found[k][dt.date.fromisoformat(r[0])] = float(r[head.index(text)])
    return found


def fetch(keys, net):
    tables = each({k.split("/")[0] for k in keys}, lambda kind: {"reserves": _reserves, "settlement": _settlement, "parity": _parity}[kind](net))
    out = {}
    for k in keys:
        kind, name = k.split("/")
        got = tables[kind]
        out[k] = got if isinstance(got, Exception) else sorted(got.get(name, {}).items()) or LookupError(f"no data for this key, there are {list(got)}")
    return out
