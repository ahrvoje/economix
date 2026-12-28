"""ECB: monetary policy meetings, main statistical releases, and the public events of this week.

The decision comes at 14:15 and the press conference starts at 14:45 Frankfurt time.
"""
import datetime as dt
import html
import re
from zoneinfo import ZoneInfo

from ..model import E

URL = "https://www.ecb.europa.eu/press/calendars/{}/html/index.en.html"
STATISTICS = {"Monetary developments in the euro area": 2, "Euro area Bank Lending Survey": 2, "Euro Area Indicator of Negotiated Wage Rates": 2, "ECB Wage Tracker": 2,
              "Euro area bank interest rate statistics": 1, "Euro area monthly balance of payments": 1, "Survey on the access to finance of enterprises": 1,
              "Euro area economic and financial developments by institutional sector": 1, "Euro money market statistics": 1}


def entries(net, page):
    """The (date text, lines of the entry) pairs of one calendar page."""
    text = re.sub(r"<script.*?</script>", "", net.text(URL.format(page)), flags=re.S)
    for day, body in re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", text, re.S):
        yield " ".join(day.split()), [" ".join(x.split()) for x in re.sub("<[^>]+>", "\n", html.unescape(body)).split("\n") if x.strip()]


def event(day, clock, name, weight, period=""):
    time = dt.datetime.combine(day, dt.time.fromisoformat(clock), ZoneInfo("Europe/Berlin")).astimezone(dt.UTC)
    return E(f"ea.{re.sub('[^a-z0-9]+', '_', name.lower()).strip('_')}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "EA", name, weight, "ecbcal", period=period)


def period(text):
    """'Reference period: Nov-2026' -> 2026-11; 'Reference period: Q4 2026 / Q1 2027' -> 2026-Q4"""
    if m := re.search(r"(Q[1-4]) (\d{4})", text):
        return f"{m[2]}-{m[1]}"
    m = re.search(r": ([A-Z][a-z]{2}-\d{4})", text)
    return dt.datetime.strptime(m[1], "%b-%Y").strftime("%Y-%m") if m else ""


def events(net):
    out, today = [], dt.date.today()
    for day, lines in entries(net, "mgcgc"):
        d = dt.datetime.strptime(day, "%d/%m/%Y").date()
        if "followed by press conference" in lines[0] and (d - today).days <= 370:
            out += [event(d, "14:15", "ECB interest rate decision", 3), event(d, "14:45", "ECB press conference", 3)]
    for day, lines in entries(net, "statscal"):
        name = re.sub(r" *\(Dataset.*", "", lines[0])
        d = dt.datetime.strptime(day[:16], "%d/%m/%Y %H:%M")
        if name in STATISTICS and (d.date() - today).days <= 70:
            out.append(event(d.date(), f"{d:%H:%M}", name, STATISTICS[name], period(lines[1])))
    for day, lines in entries(net, "weekly"):
        text = " ".join(lines)
        clock = re.search(r"Time: (\d\d:\d\d)", text)
        if clock and "Dataset" not in text and (m := re.search(r"Event: (.*?) Time:", text)):
            out.append(event(dt.datetime.strptime(day, "%A, %d %B %Y").date(), clock[1], m[1][:160], 2 if "President" in text and "Vice-President" not in text else 1))
    return out
