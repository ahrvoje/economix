"""National Bank of Serbia, workbooks of the Statistical Bulletin. Key: TABLE/heading > heading

The headings are those of the English sheet, from left to right: first the group, then the column,
for example SBMS_ks_3/Cash loans > Total RSD. The start of a heading is enough, because the numbers in it can change.
"""
import datetime as dt
import io
import re
import time
from collections import defaultdict

import openpyxl
import xlrd

URL = "https://www.nbs.rs/export/sites/NBS_site/documents/statistika/"
TABLES = {      # name: (workbook, number of the English sheet)
    "SBMS42": ("monetarni_sektor/SBMS42.xlsx", 1), "SBMS43": ("monetarni_sektor/SBMS43.xlsx", 1),
    "SBMS_ks_3": ("monetarni_sektor/SBMS_ks_3.xls", 2), "SBMS_ks_4": ("monetarni_sektor/SBMS_ks_4.xlsx", 2),
    "SBFS01": ("fiskalni_sektor/SBFS01.xls", 1), "SBRS05": ("realni_sektor/SBRS05.xls", 1)}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
LATIN = str.maketrans("\u0408\u041e\u041c\u0410", "JOMA")       # some month names start with a Cyrillic letter


def page(key):
    return URL + TABLES[key.split("/")[0]][0]


def fetch(keys, net):
    tables = defaultdict(list)
    for k in keys:
        tables[k.split("/", 1)[0]].append(k)
    out = {}
    for table in tables:              # one after the other: the server closes parallel connections
        try:
            columns = _columns(table, net)
        except Exception as e:
            columns = e
        for k in tables[table]:
            try:
                if isinstance(columns, Exception):
                    raise columns
                out[k] = _pick(columns, k.split("/", 1)[1].split(" > "))
            except Exception as e:
                out[k] = e
        time.sleep(0.3)
    return out


def _columns(table, net):
    """[(heading, {date: value})] from left to right. A heading that covers several columns stands before them."""
    file, sheet = TABLES[table]
    data = net.get(URL + file)
    if file.endswith(".xls"):
        s = xlrd.open_workbook(file_contents=data).sheet_by_index(sheet)
        rows = [s.row_values(i) for i in range(s.nrows)]
    else:
        rows = [list(r) for r in openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[sheet].iter_rows(values_only=True)]
    years = [re.fullmatch(r"(\d{4})(\.0)?", str(r[0]).strip()) for r in rows]
    first = next(i for i, y in enumerate(years) if y)
    values, year = defaultdict(dict), None
    for r, y in zip(rows[first:], years[first:]):
        year = int(y[1]) if y else year
        month = str(r[1] or "").strip().translate(LATIN)[:3]
        cells = {j: float(v) for j, v in enumerate(r) if j > 1 and isinstance(v, (int, float))}
        if month and cells and month not in MONTHS:             # notes below the table have no numbers
            raise ValueError(f"unknown month {r[1]!r}")
        for j, v in cells.items() if month else ():
            values[j][dt.date(year, MONTHS.index(month) + 1, 1)] = v
    out = []
    for j in range(2, max(values) + 1):
        cells = [" ".join(r[j].split()) for r in rows[4:first] if j < len(r) and isinstance(r[j], str) and r[j].strip()]
        cells = [c for c in cells if not c.isdigit()]
        out += [(c, {}) for c in cells[:-1]] + [(c, values[j]) for c in cells[-1:]]
    return out


def _pick(columns, path):
    i = -1
    for part in path:
        i = next((n for n in range(i + 1, len(columns)) if columns[n][0].startswith(part)), None)
        if i is None:
            raise LookupError(f"no heading {part!r}")
    if not columns[i][1]:
        raise LookupError("no values")
    return sorted(columns[i][1].items())
