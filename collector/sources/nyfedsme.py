"""New York Fed, Survey of Market Expectations (before each FOMC meeting; results about three weeks later). Key: subject/statistic,
for example fed_funds_target_range/pctl50: the most likely middle of the target range after coming meetings and at the end of coming quarters.
Statistics: pctl25, pctl50 (median), pctl75. The file gives rates as fractions with four decimals; the values here are in %."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.newyorkfed.org"
LIST = SITE + "/markets/market-intelligence/survey-of-market-expectations"


def page(key):
    return LIST


def _rows(net):
    path = re.search(r'href="(/medialibrary/media/markets/survey/\d{4}/[a-z]{3}-\d{4}-data\.xlsx)"', net.text(LIST))[1]      # the newest is the first
    rows = openpyxl.load_workbook(io.BytesIO(net.get(SITE + path)), read_only=True).active.iter_rows(values_only=True)
    head = next(rows)
    return [dict(zip(head, r)) for r in rows]


def fetch(keys, net):
    rows = [r for r in _rows(net) if r["question_type"] == "path_of_modes" and r["panel_type"] == "Combined"]      # dealers and other participants together

    def one(k):
        subject, stat = k.split("/")
        return sorted((dt.date.fromisoformat(str(r["horizon_date"])[:10]), round(float(r["aggregation_value"]) * 100, 2)) for r in rows
                      if r["subject"] == subject and r["aggregation"] == stat and str(r["horizon_date"])[:2] == "20")
    return each(keys, one)


def vintages(keys, net):
    return dict.fromkeys(keys, dt.date.fromisoformat(str(_rows(net)[0]["survey_due_date"])[:10]))
