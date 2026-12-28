"""State Street Investment Management, SPDR exchange traded funds in the US, for each trading day. Key: TICKER/COLUMN of the file with
the history, for example SPY/NAV (net asset value of one share, USD) and SPY/Shares Outstanding. The funds pay their dividends out.
The file does not adjust for splits. Here, all values are for the present number of shares: this is the only calculation."""
import datetime as dt
import io
import math
import re
import zipfile

from ..net import each

URL = "https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-{}.xlsx"
CELL = re.compile(r'<c r="([A-D])(\d+)" t="([sn])"[^>]*><v>([^<]*)</v>')


def page(key):
    return URL.format(key.split("/")[0].lower())


def _rows(blob):
    """The table in the sheet: [{column letter: text}]. A normal reader needs seconds for the thousands of styles in the file."""
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        words = [re.sub(r"<[^>]+>", "", s) for s in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
        rows = {}
        for col, row, kind, v in CELL.findall(z.read("xl/worksheets/sheet1.xml").decode()):
            rows.setdefault(int(row), {})[col] = words[int(v)] if kind == "s" else v
    return list(rows.values())


def _split(old, new):
    """New shares for one old share between two days: a whole number, or one divided by it, that explains the step in the value
    of a share and, where the file has it, the step in the number of shares."""
    r = old[0] / new[0]
    n = round(r) if r > 1 else 1 / round(1 / r)
    steps = [r] + ([new[1] / old[1]] if old[1] and new[1] else [])
    return n if all(abs(math.log(s / n)) < 0.2 for s in steps) else 1


def fetch(keys, net):
    def one(ticker):
        rows = _rows(net.get(URL.format(ticker.lower())))
        if not any([r.get(c) for c in "ABC"] == ["Date", "NAV", "Shares Outstanding"] for r in rows):
            raise LookupError("the columns of the file have changed")
        days = {dt.datetime.strptime(r["A"], "%d-%b-%Y").date(): [None if r.get(c, "-") == "-" else float(r[c]) for c in "BC"]
                for r in rows if re.fullmatch(r"\d\d-[A-Z][a-z]{2}-\d{4}", r.get("A", ""))}
        nav, shares, n, later = [], [], 1, None
        for d, row in sorted(days.items(), reverse=True):
            if row[0]:
                n, later = n * _split(row, later or row), row
                nav.append((d, row[0] / n))
                shares += [(d, row[1] * n)] if row[1] else []
        return {"NAV": nav[::-1], "Shares Outstanding": shares[::-1]}
    funds = each({k.split("/")[0] for k in keys}, one, 4)
    out = {}
    for k in keys:
        got = funds[k.split("/")[0]]
        out[k] = got if isinstance(got, Exception) else got.get(k.split("/")[1]) or LookupError("no such column")
    return out
