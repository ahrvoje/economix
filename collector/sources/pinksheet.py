"""World Bank, Commodity Price Data (Pink Sheet), monthly averages. Key: prices/COLUMN or indices/COLUMN, for example prices/Copper
COLUMN is the published heading without stars. The address of the file changes, so it is read from the page."""
import io
import re

import openpyxl

from ..periods import parse

PAGE = "https://www.worldbank.org/en/research/commodity-markets"


def page(key):
    return PAGE


def fetch(keys, net):
    url = re.search(r'https://[^"\s]+/CMO-Historical-Data-Monthly\.xlsx', net.text(PAGE))[0]
    book = openpyxl.load_workbook(io.BytesIO(net.get(url)), read_only=True, data_only=True)
    found = {}
    for part, sheet in (("prices", "Monthly Prices"), ("indices", "Monthly Indices")):
        names = {}
        for row in book[sheet].iter_rows(values_only=True):
            if re.fullmatch(r"\d{4}M\d\d", str(row[0])):
                for c, n in names.items():
                    if isinstance(row[c], (int, float)):
                        found.setdefault(f"{part}/{n}", []).append((parse(row[0]), float(row[c])))
            else:       # rows above the data: the headings, on several levels in the sheet of indices
                names.update({c: re.sub(r"[\s*]+", " ", v).strip() for c, v in enumerate(row) if c and isinstance(v, str) and v.strip() and not v.startswith("(")})
    return {k: found.get(k) or LookupError("no data for this key") for k in keys}
