"""Reserve Bank of India, Weekly Statistical Supplement, table "Ratios and Rates". Key: the start of a row name, for example Policy Repo Rate,
91-Day Treasury Bill, 10-Year G-Sec. One issue shows five weeks, so each fifth issue is enough. The history is about two years."""
import datetime as dt
import html
import re

from ..net import each

LIST = "https://www.rbi.org.in/Scripts/WSSViewDetail.aspx?TYPE=Section&PARAM1=4"
ISSUE = "https://www.rbi.org.in/Scripts/WSSView.aspx?Id={}"
ISSUES = 21


def page(key):
    return "https://www.rbi.org.in/Scripts/BS_ViewWSS.aspx"


def _day(text, issue):
    """Dec. 18 -> the last such day before the issue"""
    month, day = text.replace(".", "").split()
    d = dt.datetime.strptime(f"{month[:3]} {day} {issue.year}", "%b %d %Y").date()
    return d if d <= issue else d.replace(year=d.year - 1)


def _table(text):
    """{row name: [(date, text), ...]} of one issue, without the column of the year before"""
    issue = dt.datetime.strptime(re.search(r"Date\s*:\s*(\w{3})\w* (\d+), (\d{4})", text).expand(r"\1 \2 \3"), "%b %d %Y").date()
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", r)] for r in re.findall(r"(?s)<tr>(.*?)</tr>", text)]
    days = next([_day(c, issue) for c in r[-5:]] for r in rows if len(r) == 6 and re.fullmatch(r"[A-Z][a-z]+\.? \d+", r[-1]))
    return {r[0]: list(zip(days, r[2:])) for r in rows if len(r) == 7}


def fetch(keys, net):
    ids = re.findall(r"WSSView\.aspx\?Id=(\d+)>Ratios and Rates", net.text(LIST))[::5][:ISSUES]
    tables = [t for t in each(ids, lambda i: _table(net.text(ISSUE.format(i))), 4).values() if not isinstance(t, Exception)]

    def one(k):
        return sorted({d: float(v) for t in tables for name, cells in t.items() if name.startswith(k) for d, v in cells if re.fullmatch(r"\d+(\.\d+)?", v)}.items())
    return each(keys, one)
