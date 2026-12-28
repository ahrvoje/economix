"""US Department of Labor, weekly unemployment insurance claims (press release, PDF). Keys: initial (new claims in the week)
and insured (people who receive benefits, one week later), thousands, seasonally adjusted. The release has the last 54 weeks."""
import datetime as dt
import io
import re
from zoneinfo import ZoneInfo

from pypdf import PdfReader

from ..model import E
from ..net import each
from ..periods import label

URL = "https://www.dol.gov/ui/data.pdf"
WEEK = re.compile(r"([A-Z][a-z]+ \d{1,2}, \d{4}) ([\d,]+) -?[\d,]+ [\d,.]+(?: +([\d,]+) -?[\d,]+ [\d,.]+ +[\d.]+)?")      # date, claims, change, average, insured ...


def page(key):
    return "https://www.dol.gov/ui/data.pdf"


def fetch(keys, net):
    text = next(t for t in (p.extract_text() for p in PdfReader(io.BytesIO(net.get(URL))).pages) if "Seasonally Adjusted US Weekly UI Claims" in t)
    rows = [(dt.datetime.strptime(m[1], "%B %d, %Y").date(), m[2], m[3]) for m in WEEK.finditer(text)]
    if len(rows) < 50:
        raise ValueError(f"the table has only {len(rows)} readable weeks")
    column = {"initial": 1, "insured": 2}
    return each(keys, lambda k: sorted((r[0], float(r[column[k]].replace(",", ""))) for r in rows if r[column[k]]))


def _release(text):
    """Keep the original figures and revisions. The table in the same report gives only revised history."""
    text = " ".join(text.split())
    m = re.search(r"(\d+:\d+ [AP]M) \(Eastern\) \w+, (\w+ \d+, \d{4})", text.replace(".", ""))
    local = dt.datetime.strptime(m[2] + " " + m[1], "%B %d, %Y %I:%M %p").replace(tzinfo=ZoneInfo("America/New_York"))
    when = local.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    initial, insured = text.split("The advance number for seasonally adjusted insured unemployment", 1)

    def thousands(value):
        return int(value.replace(",", "")) / 1000

    def event(name, part):
        m = re.search(r"week ending (\w+ \d+)(?:, the advance figure for seasonally adjusted initial claims)? was ([\d,]+)", part)
        end = dt.datetime.strptime(f"{m[1]} {local.year}", "%B %d %Y").date()
        if end > local.date():
            end = end.replace(year=end.year - 1)
        revision = re.search(r"level was revised (?:up|down) by [\d,]+ from ([\d,]+) to ([\d,]+)", part)
        prior = re.search(r"unrevised level of ([\d,]+)", part)
        previous = thousands(revision[1]) if revision else thousands(prior[1]) if prior else None
        return E("us." + name.lower().replace(" ", "_"), when, "US", name, 2, "dol", "thousand", period=label("1w", end),
                 actual=thousands(m[2]), previous=previous, revised=thousands(revision[2]) if revision else None)
    return [event("Initial Claims", initial), event("Insured Unemployment", insured)]


def events(net):
    return _release(PdfReader(io.BytesIO(net.get(URL))).pages[0].extract_text())
