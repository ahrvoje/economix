"""Central Bank of the Republic of Kosovo, monthly time series workbooks. Key: TABLE/heading > heading

TABLE: remittances, or corporations (Depository Corporations Survey, end of month). The headings are in Albanian,
from left to right: first the group, then the column, for example corporations/Kredië > Ekonomitë familjare
"""
import datetime as dt
import re

import xlrd

from ..net import each

URL = "https://bqk-kos.org/repository/docs/time_series/"
TABLES = {"remittances": ("31%20Remittances-by%20channel.xls", "RemittChanels", 1),                   # workbook, sheet, column of the period
          "corporations": ("02%20Depository%20Corporations%20Survey.xls", "DC_S", 2)}
MONTHS = "Janar Shkurt Mars Prill Maj Qershor Korrik Gusht Shtator Tetor Nëntor Dhjetor".split()


def page(key):
    return URL + TABLES[key.split("/")[0]][0]


def fetch(keys, net):
    def load(table):
        file, sheet, _ = TABLES[table]
        s = xlrd.open_workbook(file_contents=net.get(URL + file)).sheet_by_name(sheet)
        return [s.row_values(i) for i in range(s.nrows)]
    sheets = each({k.split("/")[0] for k in keys}, load)

    def one(key):
        table, path = key.split("/", 1)
        if isinstance(sheets[table], Exception):
            raise sheets[table]
        return _series(sheets[table], TABLES[table][2], path.split(" > "))
    return each(keys, one)


def _series(rows, when, path):
    """The year stands only at December and at the last months, so the months are counted from the first December."""
    first = next(i for i, r in enumerate(rows) if re.fullmatch(r"\d{4} Dhjetor", str(r[when]).strip()))
    heads = [(j, " ".join(r[j].split())) for j in range(when + 1, len(rows[0])) for r in rows[3:7] if isinstance(r[j], str) and r[j].strip()]
    i = -1
    for part in path:
        i = next((n for n in range(i + 1, len(heads)) if heads[n][1] == part), None)
        if i is None:
            raise LookupError(f"no heading {part!r}")
    column, month, out = heads[i][0], int(rows[first][when][:4]) * 12 + 11, []
    for r in rows[first:]:
        words = str(r[when]).split()
        if not set(words) & set(MONTHS):
            break
        if MONTHS[month % 12] not in words or any(w.isdigit() and int(w) != month // 12 for w in words):
            raise ValueError(f"the months are not in order at {r[when]!r}")
        if isinstance(r[column], float):
            out.append((dt.date(month // 12, month % 12 + 1, 1), r[column]))
        month += 1
    return out
