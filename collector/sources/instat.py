"""Institute of Statistics of Albania. Key: PAGE/link text/label, for example
employment-and-unemployment-from-lfs/Labour Force Survey, Unemployment rate/15-64 years

PAGE is a page of the theme 'Labour market and education'. The address of a workbook changes with each release, so it comes from the page.
The label is the English text in the last column. In a table by age it selects the total of men and women.
"""
import datetime as dt
import html
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.instat.gov.al"
QUARTERS = "I II III IV".split()


def page(key):
    return f"{SITE}/en/themes/labour-market-and-education/{key.split('/')[0]}/"


def quarter(cell):
    """'Tr.3.2026 Q3.2026' or 'III/26' -> date, or None"""
    if m := re.search(r"Q([1-4])\.(\d{4})", str(cell)):
        return dt.date(int(m[2]), int(m[1]) * 3 - 2, 1)
    m = re.fullmatch(r"(I|II|III|IV)/(\d\d)", str(cell).strip())
    return dt.date(2000 + int(m[2]), QUARTERS.index(m[1]) * 3 + 1, 1) if m else None


def fetch(keys, net):
    def one(k):
        _, link, label = k.split("/", 2)
        links = re.findall(r'<a[^>]+href="([^"]+\.xlsx)"[^>]*>(.*?)</a>', net.text(page(k)), re.S)
        file = next(url for url, text in links if " ".join(re.sub(r"<[^>]+>", " ", text).split()) == link)
        rows = list(openpyxl.load_workbook(io.BytesIO(net.get(SITE + html.unescape(file))), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
        head = next({j: q for j, c in enumerate(r) if (q := quarter(c))} for r in rows if sum(quarter(c) is not None for c in r) > 1)
        row = next((r for r in rows if next((" ".join(c.split()) for c in reversed(r) if isinstance(c, str)), "") == label), None)
        if row is None:
            raise LookupError(f"no label {label!r}")
        return sorted((q, float(row[j])) for j, q in head.items() if isinstance(row[j], (int, float)))
    return each(keys, one, 4)
