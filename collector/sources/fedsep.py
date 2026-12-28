"""Federal Reserve, Summary of Economic Projections (four times a year). Key: variable/statistic of the newest projections.
Variables: gdp, unemployment, pce, corepce, funds. Statistics: median, low and high (central tendency), min and max (range).
gdp, pce and corepce are the change from the fourth quarter to the fourth quarter, unemployment is the average of the fourth quarter,
funds is the middle of the target range at the end of the year. So the date of each value is the end of the year.
funds/longrun is the median estimate of the longer-run rate, for each round of the last years."""
import datetime as dt
import html
import re

from ..net import each

SITE = "https://www.federalreserve.gov"
CALENDAR = SITE + "/monetarypolicy/fomccalendars.htm"
ROWS = {"gdp": "Change in real GDP", "unemployment": "Unemployment rate", "pce": "PCE inflation", "corepce": "Core PCE inflation", "funds": "Federal funds rate"}
STATS = {"median": (0, 0), "low": (1, 0), "high": (1, -1), "min": (2, 0), "max": (2, -1)}      # block of columns, end of a cell such as 2.2–2.5


def page(key):
    return CALENDAR


def _rounds(net):
    """Addresses of the projections, oldest first; the name has the date."""
    return sorted(set(re.findall(r"/monetarypolicy/fomcprojtabl\d{8}\.htm", net.text(CALENDAR))))


def _table(path, net):
    """{variable: [median cells, central tendency cells, range cells]} and the years, from the first table"""
    rows = [[" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[hd]\b.*?</t[hd]>", r, re.S)]
            for r in re.findall(r"<tr\b.*?</tr>", re.search(r"<table\b.*?</table>", net.text(SITE + path), re.S)[0], re.S)]
    years = [int(c) for c in rows[1] if c.isdigit()]
    years = years[:len(years) // 3]
    n = len(years) + 1                                      # the last column of each block is the longer run
    return years, {k: [r[1 + i * n:1 + i * n + n] for i in range(3)] for k, name in ROWS.items() for r in rows if re.fullmatch(name + r"( \d)?", r[0])}


def fetch(keys, net):
    paths = _rounds(net)
    old = each(paths if "funds/longrun" in keys else [], lambda p: _table(p, net), 4)

    def one(k):
        name, stat = k.split("/")
        if stat == "longrun":
            return [(dt.datetime.strptime(p[-12:-4], "%Y%m%d").date(), float(t[1][name][0][-1])) for p, t in sorted(old.items()) if not isinstance(t, Exception)]
        years, table = _table(paths[-1], net)
        block, end = STATS[stat]
        return [(dt.date(y, 12, 31), float(re.split("[–-]", c)[end])) for y, c in zip(years, table[name][block])]
    return each(keys, one)


def vintages(keys, net):
    return dict.fromkeys((k for k in keys if not k.endswith("longrun")), dt.datetime.strptime(_rounds(net)[-1][-12:-4], "%Y%m%d").date())
