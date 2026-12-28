"""New York Fed: monthly calendar of US economic releases, with the private ones such as ISM, ADP and Michigan.

The past months and the present month are complete. The coming months have only the New York Fed's own releases until they start.
"""
import datetime as dt
import html
import re
from zoneinfo import ZoneInfo

from ..model import E
from ..net import each

URL = "https://www.newyorkfed.org/research/calendars/i-{}.html"
HIGH = ("Employment Situation", "Consumer Price Index", "Advance Retail Sales", "Personal Income and the PCE", "Gross Domestic Product", "ISM ")
MEDIUM = ("JOLTS", "ADP ", "Initial Claims", "Producer Price Index", "Michigan ", "Consumer Confidence", "Industrial Production", "New Residential",
          "NAR Existing", "Advance Durable Goods", "Trade balance", "Survey of Consumer Expectations", "Empire State", "Philadelphia Fed Manufacturing")
SKIP = ("Reserve Demand Elasticity", "Economic Heterogeneity", "Dallas Fed Texas Retail", "Labor Market Tightness")


def events(net):
    now = dt.date.today()
    months = [dt.date(now.year + (now.month - 1 + k) // 12, (now.month - 1 + k) % 12 + 1, 1) for k in (-2, -1, 0, 1, 2)]
    out = []
    for month, page in each(months, lambda m: net.text(URL.format(m.strftime("%b%y").lower()))).items():
        if isinstance(page, Exception):
            continue
        table = page[page.index("research-table-1col greyborder"):]
        for day, cell in re.findall(r"<div>\s*(\d{2})\b(.*?)</div>", table, re.S):
            for name, hour, minute in re.findall(r"<a [^>]*>(.*?)</a>.*?\((\d{1,2}):(\d{2})\)", cell, re.S):
                name = " ".join(html.unescape(re.sub("<[^>]+>", " ", name)).split())
                if name.startswith(SKIP):
                    continue
                hour = int(hour) + 12 * (int(hour) < 7)                 # 02:00 is an afternoon release
                time = dt.datetime(month.year, month.month, int(day), hour, int(minute), tzinfo=ZoneInfo("America/New_York")).astimezone(dt.UTC)
                slug = re.sub("[^a-z0-9]+", "_", name.lower()).strip("_")
                out.append(E(f"us.{slug}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "US", name, 3 if name.startswith(HIGH) else 2 if name.startswith(MEDIUM) else 1, "nyfedcal"))
    if not out:
        raise LookupError("no month of the calendar could be read")
    return out
