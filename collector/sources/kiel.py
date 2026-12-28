"""Kiel Institute, Ukraine Support Tracker. Key: a column of the sheet "Fig 1. Allocated over time" without the unit, for example
Europe, allocated or United States, allocated or Military aid, allocated. Billion EUR in each month."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.kielinstitut.de"
PAGE = SITE + "/research/topics/war-against-ukraine/ukraine-support-tracker/"


def page(key):
    return PAGE


def fetch(keys, net):
    link = re.search(r'href="([^"]*Ukraine_Support_Tracker[^"]*\.xlsx)"', net.text(PAGE))[1]
    rows = [r for r in openpyxl.load_workbook(io.BytesIO(net.get(SITE + link)), read_only=True, data_only=True)["Fig 1. Allocated over time"].iter_rows(values_only=True)]
    head = next(r for r in rows if "Month" in r)
    names = [re.sub(r" \(€ billion\)$", "", str(c)) for c in head]
    rows = [(next(c for c in r if isinstance(c, dt.datetime)).date(), r) for r in rows if any(isinstance(c, dt.datetime) for c in r)]
    return each(keys, lambda k: sorted((d, float(r[names.index(k)])) for d, r in rows if isinstance(r[names.index(k)], (int, float))))
