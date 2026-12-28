"""San Francisco Fed, PCE inflation split into supply and demand (Shapiro). Key: a column of the workbook, for example
Demand-driven Inflation (core, y/y) and Supply-driven Inflation (headline, y/y): contributions in percentage points."""
import io

import openpyxl

from ..net import each
from ..periods import parse

URL = "https://www.frbsf.org/wp-content/uploads/supply-demand-pce-inflation.xlsx"


def page(key):
    return "https://www.frbsf.org/research-and-insights/data-and-indicators/supply-and-demand-driven-pce-inflation/"


def fetch(keys, net):
    rows = list(openpyxl.load_workbook(io.BytesIO(net.get(URL)), read_only=True, data_only=True)["Data"].iter_rows(values_only=True))
    return each(keys, lambda k: sorted((parse(r[0].strip().upper()), float(r[i])) for i in [rows[0].index(k)] for r in rows[1:] if r[0] and isinstance(r[i], int | float)))
