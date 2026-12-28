"""European Commission, DG AGRI, weekly farm prices. Key: TABLE/COLUMN, for example pig/HR, eggs/EU, chicken/DE (EUR for 100 kg),
dairy/BUTTER, milk/EU27_2020 (monthly) and cereals/Feed maize/HR - ZAGREB - DEPSILO (EUR for each tonne; product and market as in the file)."""
import datetime as dt
import io

import openpyxl

from ..net import each
from ..periods import parse

AGRI, CIRCABC = "https://agriculture.ec.europa.eu/document/download/", "https://circabc.europa.eu/rest/download/"
PIG, MILK = AGRI + "8ecf65ae-208f-4630-8958-05bf13f09575_en", AGRI + "62d01488-33a0-4601-a841-ca48fa11d999_en"
# table: file, sheet, rows of the heading, column of the date
TABLES = {
    "pig": (PIG, "Class E Prices", (9,), 0),
    "eggs": (CIRCABC + "0874d9bc-2772-4c8c-8b79-665279a04d01", "Eggs Prices", (9,), 0),
    "chicken": (CIRCABC + "18bac990-e546-414c-9db5-23393c3bd7fc", "Poultry Prices", (9,), 0),
    "dairy": (MILK, "Dairy Products Prices", (5,), 0),
    "milk": (MILK, "Raw Milk Prices", (4,), 0),
    "cereals": (CIRCABC + "2f167193-3c01-46fb-b1da-a951cbb4b0db", "Data", (0, 1), 1),
}


def page(key):
    return TABLES[key.split("/")[0]][0]


def _date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    try:
        return parse(str(v).upper())        # 2026m11
    except ValueError:
        return None


def fetch(keys, net):
    def one(table):
        url, sheet, heading, column = TABLES[table]
        rows = openpyxl.load_workbook(io.BytesIO(net.get(url)), read_only=True, data_only=True)[sheet].iter_rows(values_only=True)
        found, head = {}, []
        for n, row in enumerate(rows):
            if n in heading:
                head.append(row)
            if n == heading[-1]:
                wanted = {c: k for c, x in enumerate(zip(*head)) if (k := "/".join([table, *(str(v).strip() for v in x)])) in keys}
            elif n > heading[-1] and (d := _date(row[column])):
                for c, k in wanted.items():
                    if c < len(row) and isinstance(row[c], (int, float)):
                        found.setdefault(k, []).append((d, float(row[c])))
        return found
    tables = each({k.split("/")[0] for k in keys}, one)
    return {k: t if isinstance(t := tables[k.split("/")[0]], Exception) else sorted(t[k]) if k in t else LookupError("no data for this key") for k in keys}
