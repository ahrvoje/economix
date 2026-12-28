"""Yield curve models of Federal Reserve Board staff. Key: file/column. feds200628: nominal curve, for example SVENF10 (forward rate
10 years ahead) and SVEN1F04 (1-year rate in 4 years). feds200805: inflation-protected curve, for example BKEVEN5F05 (inflation
compensation, 5 years in 5 years) and TIPS5F5. feds200533: Kim-Wright model, for example THREEFYTP1000.B (10-year term premium)."""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://www.federalreserve.gov/data/yield-curve-tables/{}.csv"
PAGE = {"feds200628": "nominal-yield-curve.htm", "feds200805": "tips-yield-curve-and-inflation-compensation.htm",
        "feds200533": "three-factor-nominal-term-structure-model.htm"}


def page(key):
    return "https://www.federalreserve.gov/data/" + PAGE[key.split("/")[0]]


def fetch(keys, net):
    def table(name):
        """Some lines of text come before the line with the column names."""
        text = net.text(URL.format(name))
        rows = csv.reader(io.StringIO(text[text.index("\nDate,") + 1:]))
        head = next(rows)
        return head, list(rows)
    tables = each({k.split("/")[0] for k in keys}, table, 3)

    def one(k):
        name, column = k.split("/")
        if isinstance(tables[name], Exception):
            raise tables[name]
        head, rows = tables[name]
        i = head.index(column)
        return sorted((parse(r[0]), float(r[i])) for r in rows if len(r) > i and r[i] not in ("", "NA", "NaN"))
    return each(keys, one)
