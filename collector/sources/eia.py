"""US Energy Information Administration, history files. Key: FILE/SERIES, for example PET_PRI_SPT_S1_D/RWTC
FILE is the name behind the link "Download Series History" of a table; its first part gives the area (PET or NG)."""
import io
from collections import defaultdict

import xlrd

from ..net import each

URL = "https://www.eia.gov/dnav/{}/xls/{}.xls"


def page(key):
    name = key.split("/")[0].lower()
    return f"https://www.eia.gov/dnav/{name.split('_')[0]}/{name}.htm"


def fetch(keys, net):
    files = defaultdict(set)
    for k in keys:
        files[k.split("/")[0]].add(k.split("/")[1])

    def one(name):
        # In each data sheet, row 2 has the series keys, row 3 the names, and column A the dates.
        book, found = xlrd.open_workbook(file_contents=net.get(URL.format(name.split("_")[0].lower(), name))), {}
        for sheet in book.sheets():
            if not sheet.name.startswith("Data"):
                continue
            dates = sheet.col_values(0, 3)
            for c, series in enumerate(sheet.row_values(1)):
                if series in files[name]:
                    found[series] = sorted((xlrd.xldate_as_datetime(d, book.datemode).date(), v)
                                           for d, v in zip(dates, sheet.col_values(c, 3)) if isinstance(d, float) and isinstance(v, float))
        return found
    out = {}
    for name, found in each(files, one, 4).items():
        for s in files[name]:
            out[f"{name}/{s}"] = found if isinstance(found, Exception) else found.get(s) or LookupError("no data for this key")
    return out
