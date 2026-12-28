"""World Semiconductor Trade Statistics, Historical Billings Report: sales of chips in one month, thousand USD, not seasonally adjusted.
Key: region of the buyer: Worldwide, Americas, Europe, Japan, Asia Pacific. The file has a new address each month."""
import datetime as dt
import io
import re

import openpyxl

PAGE = "https://www.wsts.org/67/Historical-Billings-Report"


def page(key):
    return PAGE


def fetch(keys, net):
    link = re.search(r'https://[^"]+Historical-Billings-Report[^"]+\.xlsx', net.text(PAGE))[0]
    rows = openpyxl.load_workbook(io.BytesIO(net.get(link)), read_only=True, data_only=True)["Monthly Data"].iter_rows(max_col=13, values_only=True)
    found, year = {}, None
    for name, *months in rows:
        if isinstance(name, int):
            year = name
        elif year and name:
            found.setdefault(name.strip(), []).extend((dt.date(year, m, 1), float(v)) for m, v in enumerate(months, 1) if v)
    return {k: found.get(k) or LookupError("no such region") for k in keys}
