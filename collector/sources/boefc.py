"""Bank of England forecasts and surveys, always the newest. Keys:
mpr/variable/unit: projections of the Monetary Policy Report (February, May, August, November), names as in its databank, for example
  mpr/CPI inflation/Per cent and mpr/Bank Rate/Per cent (the path that markets expect; the projections depend on it);
maps/percentile: Bank Rate after coming meetings in the Market Participants Survey (maps/25, maps/50, maps/75);
dmp/sheet/column: Decision Maker Panel of firms, columns start at 0, for example dmp/CPI expectations/4 (3-month average);
household/n: n-th median in the Inflation Attitudes Survey (0 past year, 1 next 12 months, 3 in five years)."""
import csv
import datetime as dt
import html
import io
import re
import zipfile

import openpyxl

from ..net import each
from ..periods import parse

SITE = "https://www.bankofengland.co.uk/"
FILES = SITE + "-/media/boe/files/"
MPR = SITE + "monetary-policy-report/{0:%Y}/{1}"
MAPS = SITE + "markets/market-intelligence/survey-results/{0:%Y}/market-participants-survey-results-{1}"
DMP = FILES + "decision-maker-panel-survey/{0:%Y}/monthly-dmp-data-{1}.xlsx"
PAGES = {"mpr": "monetary-policy-report/monetary-policy-report", "maps": "markets/market-intelligence", "dmp": "decision-maker-panel", "household": "inflation-attitudes-survey"}


def page(key):
    return SITE + PAGES[key.split("/")[0]]


def _newest(net, pattern):
    """The answer for the newest month that has a page or a file. The address contains the month, and there is no list to read."""
    day = dt.date.today()
    for _ in range(6):
        try:
            return net.get(pattern.format(day, f"{day:%B-%Y}".lower()))
        except RuntimeError as e:
            if "HTTP 404" not in str(e):
                raise
        day = day.replace(day=1) - dt.timedelta(1)
    raise LookupError("nothing in the last six months")


def _databank(net):
    link = re.search(rb'href="[^"]*(/-/media/[^"]*charts-slides-and-data\.zip)"', _newest(net, MPR), re.I)[1].decode()
    return zipfile.ZipFile(io.BytesIO(net.get(SITE + link[1:])))


def _survey(net):
    """(last day of the survey, {percentile: [(day, rate)]})"""
    text = html.unescape(_newest(net, MAPS).decode("utf-8"))
    out = {"25": [], "50": [], "75": []}
    for r in re.findall(r"<tr\b.*?</tr>", re.search(r"<table\b.*?</table>", text, re.S)[0], re.S):
        label, *cells = [" ".join(re.sub(r"<[^>]+>", " ", c).split()) for c in re.findall(r"<t[hd]\b.*?</t[hd]>", r, re.S)]
        if m := re.search(r"\d+ \w+ 20\d\d", label):
            day = dt.datetime.strptime(m[0], "%d %B %Y").date()
        elif m := re.search(r"20\d\d Q[1-4]", label):
            day = parse(m[0].replace(" ", "-")) + dt.timedelta(89)
        elif m := re.search(r"(\w+ 20\d\d)", label):
            day = dt.datetime.strptime("15 " + m[1], "%d %B %Y").date()
        else:
            continue
        for p, c in zip(out, cells):
            out[p].append((day, float(c)))
    end = re.search(r"survey was open from .{0,30}?(\d+ \w+ 20\d\d)", re.sub(r"<[^>]+>", "", text))[1]
    return dt.datetime.strptime(end, "%d %B %Y").date(), out


def _number(x):
    return x is not None and re.fullmatch(r"-?\d+(\.\d+)?", str(x).strip())


def fetch(keys, net):
    def one(k):
        kind, name, *rest = k.split("/", 2)
        if kind == "mpr":
            z = _databank(net)
            rows = list(csv.reader(io.StringIO(z.read(next(n for n in z.namelist() if n.endswith(".csv"))).decode("utf-8-sig"))))[1:]
            out = [(parse(r[1].replace(" ", "-")), float(r[4])) for r in rows if r[0] == rows[-1][0] and r[2:4] == [name, *rest] and r[4]]
        elif kind == "maps":
            out = _survey(net)[1][name]
        elif kind == "dmp":
            rows = openpyxl.load_workbook(io.BytesIO(_newest(net, DMP)), read_only=True, data_only=True)[name].iter_rows(values_only=True)
            out = [(dt.datetime.strptime(r[0], "%b-%y").date(), float(r[int(rest[0])])) for r in rows if re.fullmatch(r"[A-Z][a-z]{2}-\d\d", str(r[0])) and _number(r[int(rest[0])])]
        else:
            book = openpyxl.load_workbook(io.BytesIO(net.get(FILES + "inflation-attitudes-survey/long-run.xlsx")), read_only=True, data_only=True)
            rows = list(book.active.iter_rows(values_only=True))
            days = next(r for r in rows if sum(isinstance(c, dt.datetime) for c in r) > 50)
            medians = [r for r in rows if str(r[0]).strip() == "Median"]
            out = [(d.date(), float(v)) for d, v in zip(days, medians[int(name)]) if isinstance(d, dt.datetime) and _number(v)]
        if not out:
            raise LookupError("no data for this key")
        return sorted(out)
    return each(keys, one)


def vintages(keys, net):
    out = {k: dt.date(*max(i.date_time for i in _databank(net).infolist())[:3]) for k in keys if k.startswith("mpr/")}
    return out | {k: _survey(net)[0] for k in keys if k.startswith("maps/")}
