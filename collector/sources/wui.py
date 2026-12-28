"""World Uncertainty Index (Ahir, Bloom and Furceri). Keys: month/F1 (world), month/F2 (world, trade), month/F3 (world, policy),
month/<ISO3> (71 countries), quarter/<ISO3> (143 countries). The file names contain the date of the update."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each
from ..periods import parse

PAGE = "https://worlduncertaintyindex.com/data/"


def page(key):
    return PAGE


def fetch(keys, net):
    html = net.text(PAGE)
    links = {"month": r"https://[^\"]+/WUI_M_dataset[^\"]*\.xlsx", "quarter": r"https://[^\"]+/WUI_Data\.xlsx"}

    def book(name):
        raw = net.get(re.search(links[name], html)[0])
        return {s.title: list(s.iter_rows(values_only=True)) for s in openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
                if s.title in ("F1", "F2", "F3", "T1" if name == "month" else "T2")}
    books = each({k.split("/")[0] for k in keys}, book)

    def one(k):
        name, column = k.split("/")
        if isinstance(books[name], Exception):
            raise books[name]
        if column in ("F1", "F2", "F3"):
            rows, i = books[name][column], 1
        else:
            rows = books[name]["T1" if name == "month" else "T2"]
            i = rows[0].index(column)
        rows = [(r[0].date() if isinstance(r[0], dt.datetime) else parse(r[0].upper()), float(r[i]))
                for r in rows[1:] if r[0] and len(r) > i and isinstance(r[i], (int, float))]
        return sorted(rows)
    return each(keys, one)
