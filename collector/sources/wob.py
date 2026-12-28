"""European Commission, Weekly Oil Bulletin. Key: with/COUNTRY/PRODUCT or without/COUNTRY/PRODUCT (with or without taxes), for example
with/HR/euro95, with/EU/diesel. Prices at the pump each Monday, EUR for 1000 litres. COUNTRY is EUR for the euro area, EU for the Union."""
import datetime as dt
import io
import re

import openpyxl

URL = ("https://energy.ec.europa.eu/document/download/906e60ca-8b6a-44e7-8589-652854d2fd3f_en"
       "?filename=Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx")
SHEET = {"with": "Prices with taxes", "without": "Prices wo taxes"}


def page(key):
    return "https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en"


def fetch(keys, net):
    book = openpyxl.load_workbook(io.BytesIO(net.get(URL)), read_only=True, data_only=True)
    found = {}
    for part in {k.split("/")[0] for k in keys} & SHEET.keys():
        rows = book[SHEET[part]].iter_rows(values_only=True)
        # The first row has codes, for example HR_price_with_tax_euro95
        wanted = {c: k for c, v in enumerate(next(rows)) if (m := re.fullmatch(r"([A-Z]+)_price_(?:with|wo)_tax_(\w+)", str(v))) and (k := f"{part}/{m[1]}/{m[2]}") in keys}
        for row in rows:
            if isinstance(row[0], dt.datetime):
                for c, k in wanted.items():
                    if c < len(row) and isinstance(row[c], (int, float)):
                        found.setdefault(k, []).append((row[0].date(), float(row[c])))
    return {k: sorted(found[k]) if k in found else LookupError("no data for this key") for k in keys}
