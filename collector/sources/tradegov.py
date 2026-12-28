"""US Consolidated Screening List (Department of Commerce). Key: entitylist/<country|World>, for example entitylist/CN:
number of names on the export control Entity List. The file is the list of today, so this module counts the names by the date on
which they were added. Names that were removed later are not in the history."""
import csv
import datetime as dt
import io
import re

from ..net import each

URL = "https://data.trade.gov/downloadable_consolidated_screening_list/v1/consolidated.csv"


def page(key):
    return "https://www.trade.gov/consolidated-screening-list"


def fetch(keys, net):
    csv.field_size_limit(10 ** 8)
    today = dt.date.today()
    rows = [(r["start_date"][:7], set(re.findall(r", ([A-Z]{2})(?:;|$)", r["addresses"]))) for r in csv.DictReader(io.StringIO(net.text(URL)))
            if r["source"].startswith("Entity List") and r["start_date"]]
    months = [f"{y}-{m:02d}" for y in range(2008, today.year + 1) for m in range(1, 13) if (y, m) <= (today.year, today.month)]

    def one(k):
        place = k.split("/")[1]
        added = [d for d, countries in rows if place == "World" or place in countries]
        return [(dt.date(int(m[:4]), int(m[5:]), 1), float(sum(d <= m for d in added))) for m in months]
    return each(keys, one)
