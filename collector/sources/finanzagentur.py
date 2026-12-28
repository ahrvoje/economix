"""German Finance Agency, results of all auctions of Federal securities since 1999. Key: bond/segment/field, for example Bund/10 Y/ratio
(bid-to-cover ratio), Bobl/5 Y/ratio, Schatz/2 Y/yield (average yield). If a day has two auctions of one segment, the last one counts."""
import io

import openpyxl

from ..net import each

URL = "https://www.deutsche-finanzagentur.de/fileadmin/user_upload/Institutionelle-investoren/auktionen/emissionshistorie_en.xlsx"
HEAD = {"ratio": "Cover-", "yield": "Yield"}      # a part of the column head, which stands in several rows


def page(key):
    return "https://www.deutsche-finanzagentur.de/en/federal-securities/issuances/issuance-results"


def fetch(keys, net):
    rows = list(openpyxl.load_workbook(io.BytesIO(net.get(URL)), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    first = next(i for i, r in enumerate(rows) if r[0] == "No.")
    heads = [" ".join(str(r[j]).strip() for r in rows[first - 1:first + 2] if j < len(r) and r[j]) for j in range(len(rows[first]))]
    segment = next(j for j, h in enumerate(heads) if h.startswith("Maturity-"))

    def one(k):
        bond, years, field = k.split("/")
        column = next(j for j, h in enumerate(heads) if HEAD[field] in h)
        return sorted({r[1].date(): float(r[column]) for r in rows[first + 2:] if len(r) > column and (r[3], r[segment]) == (bond, years) and isinstance(r[column], (int, float))}.items())
    return each(keys, one)
