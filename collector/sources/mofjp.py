"""Ministry of Finance Japan, daily yields of government bonds. Key: a maturity of the files: 1Y to 10Y, 15Y, 20Y, 25Y, 30Y, 40Y"""
import csv
import datetime as dt

from ..net import each

URL = "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
FILES = ("historical/jgbcme_all.csv", "jgbcme.csv")      # the history ends with the last month; the second file has the present month


def page(key):
    return URL + "index.htm"


def fetch(keys, net):
    def table(name):
        rows = csv.reader(net.text(URL + name, "ascii").splitlines()[1:])
        head = next(rows)
        return [dict(zip(head, r)) for r in rows if r and r[0][:2] in ("19", "20")]
    parts = each(FILES, table, 2)

    def one(k):
        out = {}
        for name in FILES:
            if isinstance(parts[name], Exception):
                raise parts[name]
            out.update({dt.datetime.strptime(r["Date"], "%Y/%m/%d").date(): float(r[k]) for r in parts[name] if r[k] not in ("-", "")})
        return sorted(out.items())
    return each(keys, one)
