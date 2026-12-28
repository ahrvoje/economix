"""Philadelphia Fed, Survey of Professional Forecasters, medians. Key: path/file/variable for the newest survey (its quarter and the next four),
for example path/Level/UNEMP and path/Growth/RGDP (change on the quarter before, annual rate, %); hist/file/variable for one number
from each survey, for example hist/Level/CPI10 (inflation, average of the next ten years). The sheets of the two files are the variables."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.philadelphiafed.org/"
FILES = SITE + "-/media/FRBP/Assets/Surveys-And-Data/survey-of-professional-forecasters/"


def page(key):
    return SITE + "surveys-and-data/real-time-data-research/survey-of-professional-forecasters"


def _rows(net, name, sheet):
    book = openpyxl.load_workbook(io.BytesIO(net.get(f"{FILES}historical-data/median{name}.xlsx")), read_only=True, data_only=True)
    return [r for r in book[sheet].iter_rows(values_only=True) if isinstance(r[0], (int, float))]


def fetch(keys, net):
    def one(k):
        kind, name, sheet = k.split("/")
        rows = _rows(net, name, sheet)
        if kind == "hist":
            return [(dt.date(int(r[0]), int(r[1]) * 3 - 2, 1), float(r[2])) for r in rows if isinstance(r[2], (int, float))]
        first = int(rows[-1][0]) * 4 + int(rows[-1][1]) - 1
        values = rows[-1][3:8] if name == "Level" else rows[-1][2:7]          # Level has also the quarter before the survey
        return [(dt.date((first + i) // 4, (first + i) % 4 * 3 + 1, 1), float(v)) for i, v in enumerate(values) if isinstance(v, (int, float))]
    return each(keys, one)


def vintages(keys, net):
    """The deadline of the newest survey, from the list of dates."""
    days = re.findall(r"^\s*(?:20\d\d )?\s*Q[1-4]\s+(\d+/\d+/\d\d)", net.text(FILES + "spf-release-dates.txt"), re.M)
    return dict.fromkeys((k for k in keys if k.startswith("path/")), dt.datetime.strptime(days[-1], "%m/%d/%y").date())
