"""Croatian Bureau of Statistics (DZS): official calendar of releases, one PDF for each year.

The file of a year has all releases of the data for that year, also those in the first months of the next year.
It gives the day only, so the time of an event is 00:00 UTC.
"""
import datetime as dt
import io
import re

from pypdf import PdfReader

from ..model import E
from ..net import each

LIST = "https://podaci.dzs.hr/hr/kalendar-objavljivanja-i-program-publiciranja/"
RELEASES = (       # start of the published title, our name, importance
    (r"Consumer Price Indices, \d{4} – Flash", "Consumer prices, flash", 3), (r"Consumer Price Indices, \d{4}$", "Consumer prices", 2),
    (r"First Quarterly Gross Domestic Product Estimate", "GDP, first estimate", 3), (r"Industrial Production Volume Index and", "Industrial production", 2),
    (r"Retail Trade, \d{4}", "Retail sales", 2), (r"Average Monthly Net and Gross Earnings of Persons", "Wages", 2), (r"Industrial Producer Price Index, \d{4}", "Producer prices", 1),
    (r"Persons in Paid Employment, by Activities, \d{4}", "Employment", 1), (r"Labour Force Survey: Employment", "Unemployment rate", 2),
    (r"Foreign Trade in Goods of the Republic of Croatia – Provisional", "Foreign trade", 1), (r"Volume Indices of Construction Works", "Construction output", 1),
    (r"Building Permits Issued, \d{4}", "Building permits", 1))
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
QUARTERS = ("First", "Second", "Third", "Fourth")


def period(text):
    """'December 2026, Republic of Croatia' -> 2026-12; 'Fourth quarter of 2026, Republic of Croatia' -> 2026-Q4"""
    if m := re.search(r"(First|Second|Third|Fourth) quarter of (\d{4})", text):
        return f"{m[2]}-Q{QUARTERS.index(m[1]) + 1}"
    m = re.findall(rf"({'|'.join(MONTHS)}) (\d{{4}})", text)
    return f"{m[-1][1]}-{MONTHS.index(m[-1][0]) + 1:02d}" if m else ""


def events(net):
    today, out, year, month, day = dt.date.today(), {}, 0, 0, 0
    links = {int(y): link for link, y in re.findall(r'href="(https://dzs\.gov\.hr/[^"]*kalendar-objavljivanja-statistickih-podataka-(\d{4})/\d+)"', net.text(LIST))}
    files = each([links[y] for y in (today.year - 1, today.year, today.year + 1) if y in links and (y >= today.year or today.month < 6)], net.get)
    for data in files.values():
        if isinstance(data, Exception):
            raise data
        lines = [x.strip() for p in PdfReader(io.BytesIO(data)).pages for x in p.extract_text().split("\n") if x.strip()]
        for i, line in enumerate(lines):
            if m := re.search(r"/ ([A-Z]{3,9}) (20\d\d)$", line):
                if m[1].title() in MONTHS:
                    year, month = int(m[2]), MONTHS.index(m[1].title()) + 1
            elif m := re.fullmatch(r"(\d{1,2}), \w+day", line):
                day = int(m[1])
            elif day and (found := next(((name, w) for start, name, w in RELEASES if re.match(start, line)), None)):
                when, data_for = dt.date(year, month, day), period(" ".join(lines[i + 1:i + 6]))
                if data_for and -60 <= (when - today).days <= 70:             # the others are tables with a long history
                    slug = re.sub("[^a-z0-9]+", "_", found[0].lower())
                    out.setdefault((slug, when), E(f"hr.{slug}", f"{when}T00:00:00Z", "HR", found[0], found[1], "dzscal", period=data_for, date_only=True))
    return list(out.values())
