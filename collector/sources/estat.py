"""Japan, e-Stat: files of official statistics. The API of e-Stat needs a key, the files do not.
Consumer prices, base 2025. Key: FILE/COLUMN with the English name of the column. Files: 000040482943 all Japan,
000040482946 all Japan by goods and services, 000040482965 Tokyo (three weeks earlier than Japan), 000040482968 Tokyo by goods and services.
Monthly Labour Survey, base 2020, all workers, companies with 5 persons or more. Key: FILE/TL (all industries).
Files: 000032189720 total cash earnings, 000032189732 scheduled earnings, 000032189738 real total cash earnings."""
import csv
import datetime as dt
import io

import xlrd

from ..net import each
from ..periods import parse

URL = "https://www.e-stat.go.jp/stat-search/file-download?statInfId={}&fileKind={}"


def page(key):
    return "https://www.e-stat.go.jp/en/stat-search/files?toukei=" + ("00450071" if key.endswith("/TL") else "00200573")


def _labour(data):
    """The first table of the sheet: one row for each year, one column for each month. The second table has the yearly changes."""
    out, months, tables = [], (), 0
    for r in xlrd.open_workbook(file_contents=data).sheet_by_name("TL").get_rows():
        r = [c.value for c in r]
        if r[0] == "年":
            months, tables = r, tables + 1
        elif tables == 1 and isinstance(r[0], float):
            out += [(dt.date(int(r[0]), int(m), 1), v) for m, v in zip(months, r) if isinstance(m, float) and isinstance(v, float)]
    return sorted(out)


def fetch(keys, net):
    files = each({k.split("/")[0] for k in keys if not k.endswith("/TL")}, lambda f: list(csv.reader(io.StringIO(net.text(URL.format(f, 1), "cp932")))), 2)

    def one(k):
        name, column = k.split("/")
        if column == "TL":
            return _labour(net.get(URL.format(name, 4)))
        if isinstance(files[name], Exception):
            raise files[name]
        i = files[name][1].index(column)
        return sorted((parse(r[0][:4] + "-" + r[0][4:]), float(r[i])) for r in files[name][6:] if len(r) > i and r[0].isdigit() and r[i] not in ("", "-"))
    return each(keys, one, 3)
