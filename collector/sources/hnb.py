"""Croatian National Bank, statistical tables (Excel). Key: TABLE/label > label

The labels are the texts of the table without their numbers. The search goes from top to bottom (or from left to right,
if the periods are in rows): first the block, then the item, for example G1/Households > Time deposits
"""
import datetime as dt
import io
import re
from collections import defaultdict

import openpyxl

from ..net import each

URL = "https://www.hnb.hr/documents/20182/"
TABLES = {
    "A1": "df4ba0fa-10ff-44db-f62a-a1e0ccd9f7dc", "D1": "f9d0944c-9bb7-9ca1-ea71-15dd5621a4da", "D5c": "46190212-9934-658e-8605-cd460762b7e8",
    "D6": "3ab0d8ca-377d-b0e5-a185-78e424fedb2e", "G1": "272ea259-378d-a9e9-2a86-06cbe0cec814", "G2": "5fa7e75c-7961-a2db-81d6-463049afbb71",
    "G3": "08759f3d-56b3-ce1d-e00d-7db611a8420f", "H1": "52dde26b-b128-8c1d-7c6d-d4f300ec1811", "H2": "60df249f-4fd3-ffc6-070a-9c0365722b74",
    "H8": "13f91bf2-3bf0-ca93-0a0f-c8be0252367f", "H12": "739ee53e-3260-b866-d8e7-42f149c3afcb", "H16": "126df65a-e4b1-14ce-e4ab-561d4987cb9c",
    "I1": "6a57ec60-d215-4f54-89ab-a66999580171", "I3": "80efd9b4-1b2d-4191-b490-bc4c4cfb81ca", "J1": "b4d2a2ee-d514-ee57-dd18-0cd5c398a670",
    "J2": "0bf7ee58-c22a-a31a-a9d8-cd5afd511de0", "J3": "840f0cd0-8480-4b7b-aeaf-40042a456ff9", "J4": "6e2b5912-c3b6-4009-8db6-cdc5d2ee3616",
    "SV2": "eec882e6-19ae-b7cc-a988-05bf7fb571e1"}
MONTHS = "January February March April May June July August September October November December".split()


def page(key):
    return URL + TABLES[key.split("/")[0]]


def period(cell):
    """Heading of a column, or 'year month' of a row -> (scale, date) or None. In SV2 '2024*' is the audited end of the year."""
    if isinstance(cell, dt.datetime):
        return "1m", dt.date(cell.year, cell.month, 1)
    t = str(cell).strip().removesuffix(".0")
    if m := re.fullmatch(r"Q([1-4])\.(\d\d)", t):
        return "1q", dt.date(2000 + int(m[2]) - 100 * (int(m[2]) > 80), int(m[1]) * 3 - 2, 1)
    if m := re.fullmatch(r"(\d{4}) Q([1-4])", t):
        return "1q", dt.date(int(m[1]), int(m[2]) * 3 - 2, 1)
    if m := re.fullmatch(r"(?:(\w+) )?(\d{4})(\*?)", t):
        if m[1] in MONTHS or m[3]:
            return "1m", dt.date(int(m[2]), MONTHS.index(m[1]) + 1 if m[1] else 12, 1)
        return ("1y", dt.date(int(m[2]), 1, 1)) if not m[1] else None
    return None


def text(cell):
    """A label without its number: ' 1.2\\tTime deposits' -> 'Time deposits'"""
    return " ".join(re.sub(r"^\s*[\w().]{1,6}\s*\t", "", cell).split()) if isinstance(cell, str) else ""


def across(rows):
    """Periods in the columns -> [(label, {period: value})] from top to bottom."""
    out, head = [], {}
    for r in rows:
        found = {j: p for j, c in enumerate(r) if j > 1 and (p := period(c))}
        if len(found) > 5:
            head = found
        elif label := text(r[1]):
            out.append((label, {p: r[j] for j, p in head.items()}))
    return out


def down(rows):
    """Periods in the rows -> the same form, from left to right. A heading that covers several columns stands before them."""
    first = next(i for i, r in enumerate(rows) if re.fullmatch(r"\d{4}", str(r[1]).strip()))
    values, year = defaultdict(dict), ""
    for r in rows[first:]:
        year = str(r[1]).strip() if re.fullmatch(r"\d{4}", str(r[1]).strip()) else year
        when = str(r[2] or "").strip()
        if p := when and period(f"{year} {when}" if when[0] == "Q" else f"{when} {year}"):
            for j, c in enumerate(r):
                values[j][p] = c
    out = []
    for j in range(3, len(rows[first])):
        cells = [t for r in rows[:first] if j < len(r) and (t := text(r[j]))]
        out += [(t, {}) for t in cells[:-1]] + [(t, values[j]) for t in cells[-1:]]
    return out


def fetch(keys, net):
    tables = defaultdict(list)
    for k in keys:
        tables[k.split("/", 1)[0]].append(k)

    def one(table):
        book = openpyxl.load_workbook(io.BytesIO(net.get(URL + TABLES[table])), read_only=True, data_only=True)
        rows = [list(r) for r in book.worksheets[0].iter_rows(values_only=True)]
        width = max(map(len, rows))
        rows = [r + [None] * (width - len(r)) for r in rows]
        return down(rows) if any(str(r[1]).strip() == "Year" for r in rows) else across(rows)
    out = {}
    for table, items in each(tables, one, 4).items():
        for k in tables[table]:
            try:
                if isinstance(items, Exception):
                    raise items
                out[k] = _pick(items, k.split("/", 1)[1].split(" > "))
            except Exception as e:
                out[k] = e
    return out


def _pick(items, path):
    i = -1
    for part in path:
        i = next((n for n in range(i + 1, len(items)) if items[n][0] == part or items[n][0][:-1] == part and items[n][0][-1] in "abc*"), None)
        if i is None:
            raise LookupError(f"no label {part!r}")
    found = defaultdict(dict)
    for (scale, day), v in items[i][1].items():
        if isinstance(v, (int, float)):
            found[scale][day] = float(v)
    if not found:
        raise LookupError("no values")
    return sorted(found[min(found, key=("1m", "1q", "1y").index)].items())
