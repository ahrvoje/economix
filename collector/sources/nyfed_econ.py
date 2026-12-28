"""New York Fed surveys, household debt, trend inflation and GDP nowcast. Keys:
empire/GACDISA (manufacturers in New York state) and services/BACDINA (service firms): balance of answers, by column of the file;
consumers/SHEET/start of a column name, from the Survey of Consumer Expectations; debt/start of a table title/column, from the Household Debt
and Credit report; mct (multivariate core trend of PCE inflation, %); nowcast (Staff Nowcast of GDP by the day on which it was made: the first
quarter without an official value, % a year); quarter (latest nowcasts, placed at their quarters)."""
import csv
import datetime as dt
import io
import re

import openpyxl

from ..net import each
from ..periods import parse

SITE = "https://www.newyorkfed.org/"
CSV = {"empire": "medialibrary/media/survey/empire/data/esms_seasonallyadjusted_diffusion.csv",
       "services": "medialibrary/media/survey/business_leaders/data/bls_notseasonallyadjusted_diffusion.csv",
       "mct": "medialibrary/Research/Interactives/Data/mct/mct-chart-data.csv"}
CONSUMERS = "medialibrary/interactives/sce/sce/downloads/data/frbny-sce-data.xlsx"
NOWCAST = "medialibrary/Research/Interactives/Data/NowCast/downloads/New-York-Fed-Staff-Nowcast_download_data.xlsx"
PAGE = {"empire": "survey/empire/empiresurvey_overview", "services": "survey/business_leaders/bls_overview", "consumers": "microeconomics/sce",
        "debt": "microeconomics/hhdc", "mct": "research/policy/mct", "nowcast": "research/policy/nowcast", "quarter": "research/policy/nowcast"}


def page(key):
    return SITE + PAGE[key.split("/")[0]]


def _book(net, path):
    return openpyxl.load_workbook(io.BytesIO(net.get(SITE + path)), read_only=True, data_only=True)


def _numbers(rows, column):
    """Rows with a date text such as 202611, 26:Q3 or 2026-12-31, and a number in the column."""
    return sorted((parse(re.sub(r"^(\d\d):", r"20\1", re.sub(r"^(\d{4})(\d\d)$", r"\1-\2", str(r[0])))), float(r[column]))
                  for r in rows if r[0] is not None and isinstance(r[column], int | float))


def _nowcasts(net):
    rows = list(_book(net, NOWCAST)["Forecasts By Quarter"].iter_rows(values_only=True))
    n = next(i for i, r in enumerate(rows) if r[0] == "Forecast Date")
    return [(parse(r[0]), [(parse(q), v) for q, v in zip(rows[n][1:], r[1:]) if isinstance(v, int | float)]) for r in rows[n + 1:] if r[0]]


def fetch(keys, net):
    def one(k):
        kind, _, rest = k.partition("/")
        if kind in ("nowcast", "quarter"):
            found = _nowcasts(net)
            return found[-1][1] if kind == "quarter" else sorted((d, v[0][1]) for d, v in found if v)
        if kind == "mct":      # columns: date, then lower limit, central value and upper limit of the trend
            return sorted((parse(r[1]), float(r[3])) for r in csv.reader(io.StringIO(net.text(SITE + CSV[kind]))) if re.fullmatch(r"\d{4}-\d\d-\d\d", r[1]))
        if kind in CSV:
            rows = csv.DictReader(io.StringIO(net.text(SITE + CSV[kind])))      # dated on the last day of the month, but published before it
            return sorted((parse(r["surveyDate"]).replace(day=1), float(r[rest])) for r in rows if r[rest] not in ("", "ND"))
        table, name = rest.split("/")
        if kind == "consumers":
            rows = list(_book(net, CONSUMERS)[table].iter_rows(values_only=True))
        else:
            link = re.search(r"medialibrary/interactives/householdcredit/data/xls/hhd_c_report_\d{4}q\d\.xlsx", net.text(SITE + "microeconomics/databank.html"))[0]
            book = _book(net, link)      # the newest report is the first link; the titles stay the same, the page numbers do not
            rows = next(r for r in (list(s.iter_rows(values_only=True)) for s in book.worksheets if s.title.endswith("Data")) if str(r[0][0]).startswith(table))
        head = next(r for r in rows if r[0] is None and any(r))
        return _numbers(rows, next(i for i, c in enumerate(head) if str(c).startswith(name)))
    return each(keys, one, 4)


def vintages(keys, net):
    return {k: d for k, d in each([k for k in keys if k == "quarter"], lambda k: _nowcasts(net)[-1][0]).items() if isinstance(d, dt.date)}
