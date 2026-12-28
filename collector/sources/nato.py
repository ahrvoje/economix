"""NATO defence expenditure. Key: table/country, for example 3/Croatia. Tables: 2 million USD at current prices, 3 share of real GDP in %,
7 military personnel in thousands. The last two years are NATO estimates. The address contains the year of the report."""
import io
import re

import openpyxl

from ..net import each
from ..periods import parse

URL = "https://www.nato.int/content/dam/nato/webready/documents/finance/def-exp-2026-en.xlsx"


def page(key):
    return URL


def fetch(keys, net):
    book = openpyxl.load_workbook(io.BytesIO(net.get(URL)), read_only=True, data_only=True)
    tables = {n: [[c for c in r if c is not None] for r in book[f"Table {n}"].iter_rows(values_only=True)] for n in {k.split("/")[0] for k in keys}}

    def one(k):
        n, country = k.split("/", 1)
        years = next(r for r in tables[n] if len(r) > 10 and str(r[0]) == "2014")
        row = next(r for r in tables[n] if r and re.sub(r"[\s*]+$", "", str(r[0])) == country)       # the first block of the table
        return [(parse(str(y)[:4]), float(v)) for y, v in zip(years, row[1:]) if isinstance(v, (int, float))]
    return each(keys, one)
