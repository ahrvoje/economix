"""Croatian Bureau of Statistics, workbooks 'Statistics in line'. Key: TABLE/label > label

The labels are the English texts of the table: first the block, then the item, from top to bottom.
The start of a text is enough. Leave out the number of a footnote, because it can change.
If a period has several columns, the first one counts: the total, or the number.
The address of a workbook comes from the page with the list, because it can change.
The other tables of this office are in the source pxweb, server hr.
"""
import datetime as dt
import io
import re
from collections import defaultdict
from urllib.parse import urljoin

import openpyxl

from ..net import each

PAGE = "https://podaci.dzs.hr/en/statistics-in-line/"
TABLES = {      # name: (workbook, sheet)
    "basic": ("osnovni-pokazatelji-rh", "Vremenske serije - Time series"),
    "employment": ("zaposlenost-administrativni-izvori", "9.2.3."),
    "permits": ("msi-gradevinarstvo", "3.1.6."),
    "dwellings": ("msi-gradevinarstvo", "3.1.7."),
    "dwelling prices": ("msi-gradevinarstvo", "3.1.8."),
    "electricity": ("msi-energija", "1."),
    "population": ("msi-stanovnistvo", "7.1.3."),
    "trade": ("robna-razmjena-s-inozemstvom", "4.2.1.2."),
    "vehicles": ("transport-registrirana-cestovna-vozila", "5.5.1. "),
    "seaports": ("transport-promet-u-morskim-i-zracnim-lukama", "5.1.1."),
    "airports": ("transport-promet-u-morskim-i-zracnim-lukama", "5.1.2.")}
MONTHS = "I II III IV V VI VII VIII IX X XI XII".split()


def page(key):
    return PAGE


def periods(rows):
    """Column -> (scale, date) from 'XI. 2026. ukupno Total', '2026.' or from two rows: '2026.' above 'I. – VI.'"""
    out, year = {}, {}
    for r in rows[4:9]:
        for j, c in enumerate(r):
            t = c.strip() if isinstance(c, str) else ""
            t = re.sub(r"^(\d{4}\.) ([IVX]+\.)$", r"\2 \1", t)       # one header is '2010. V.'
            if m := re.match(r"(?:([IVX]+)\.\s*)?((?:19|20)\d\d)\.", t):
                out[j] = ("1m", dt.date(int(m[2]), MONTHS.index(m[1]) + 1, 1)) if m[1] else ("1y", dt.date(int(m[2]), 1, 1))
                year[j] = int(m[2])
            elif m := re.fullmatch(r"(I|VII)\. – (VI|XII)\.", t):
                y = year[max(k for k in year if k <= j)]
                out[j] = ("1y", dt.date(y, 1, 1)) if m[0] == "I. – XII." else ("half", dt.date(y, MONTHS.index(m[1]) + 1, 1))
    months = sorted({d.year * 12 + d.month for scale, d in out.values() if scale == "1m"})
    if months and len(months) != months[-1] - months[0] + 1:
        raise ValueError("a month is missing in the header of the table")
    return out


def number(v):
    """Some numbers are text: '1 333' or '0,3'. A text such as '2)' is only a footnote."""
    if isinstance(v, str) and re.fullmatch(r"-?\d[\d\s]*(,\d+)?", v.strip()):
        return float(re.sub(r"\s", "", v).replace(",", "."))
    return float(v) if isinstance(v, (int, float)) else None


def fetch(keys, net):
    tables = defaultdict(list)
    for k in keys:
        tables[k.split("/", 1)[0]].append(k)

    links = {name: urljoin(PAGE, url) for url, name in re.findall(r'href="([^"]*/([\w-]+)\.xlsx)"', net.text(PAGE).replace("\\", "/"))}

    def one(table):
        file, sheet = TABLES[table]
        book = openpyxl.load_workbook(io.BytesIO(net.get(links[file])), read_only=True, data_only=True)
        rows = [list(r) for r in book[sheet].iter_rows(max_row=100, values_only=True)]
        head = periods(rows)
        return [(" ".join(r[1].split()), [(head[j], c) for j, c in enumerate(r) if j in head]) for r in rows[5:] if isinstance(r[1], str)]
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
        i = next((n for n in range(i + 1, len(items)) if items[n][0].startswith(part)), None)
        if i is None:
            raise LookupError(f"no label {part!r}")
    found = defaultdict(dict)
    for (scale, day), v in items[i][1]:
        if (x := number(v)) is not None:
            found[scale].setdefault(day, x)
    if not found:
        raise LookupError("no values")
    return sorted(found[min(found, key=("1m", "half", "1y").index)].items())
