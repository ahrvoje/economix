"""German Federal Statistical Office (Destatis): dates of the coming releases. It publishes at 08:00 Berlin time."""
import datetime as dt
import html
import re
from time import sleep
from zoneinfo import ZoneInfo

from ..model import E

URL = "https://www.destatis.de/SiteGlobals/Forms/Suche/Termine/EN/Terminsuche_Formular.html?startDate_dt={}&gtp=1362242_list%253D{}"
RELEASES = {       # words of the published title: (our name, importance)
    "Preliminary consumer price index": ("Consumer prices, preliminary", 3), "Consumer price index": ("Consumer prices, final", 2),
    "Gross domestic product First release": ("GDP, first release", 3), "Gross domestic product Detailed": ("GDP, detailed results", 2),
    "Production index": ("Industrial production", 2), "Manufacturing – Indices of orders": ("Factory orders", 2), "Foreign trade": ("Foreign trade", 2),
    "Turnover in retail trade": ("Retail sales", 2), "Producer price index of industrial": ("Producer prices", 2), "Monthly labour market": ("Employment and unemployment", 1),
    "Indices of wholesale trade prices": ("Wholesale prices", 1), "Indices of foreign trade prices": ("Import and export prices", 1), "Building permits": ("Building permits", 1),
    "Residential property price": ("House prices", 1), "Maastricht deficit": ("Government deficit", 1), "Insolvencies": ("Insolvencies", 1)}


def period(text):
    """'December 2026' -> 2026-12; '4th quarter 2026' -> 2026-Q4; 'Year 2026' -> 2026"""
    if m := re.match(r"([1-4])\w\w quarter (\d{4})", text):
        return f"{m[2]}-Q{m[1]}"
    if m := re.match(r"[A-Z][a-z]+ \d{4}$", text):
        return m[0][5:] if m[0].startswith("Year") else dt.datetime.strptime(m[0], "%B %Y").strftime("%Y-%m")
    return ""


def month(net, first):
    """The releases of the month that starts at the date: (title, period, date), from pages with ten entries."""
    start = dt.datetime.combine(first, dt.time(), ZoneInfo("Europe/Berlin")).astimezone(dt.UTC).strftime("%Y-%m-%dT%H%%3A%M%%3A%SZ")
    for page in range(1, 10):
        if page > 1:
            sleep(4)
        text = re.sub(r"<script.*?</script>|<style.*?</style>", "", net.text(URL.format(start, page)), flags=re.S)
        text = " ".join(html.unescape(re.sub("<[^>]+>", " ", text)).split())
        found = re.findall(r"((?:(?!ICS/iCal).)*?) Reporting period ?: (.*?) Date of issue ?: (\d{4}\.\d\d\.\d\d)", text)
        yield from found
        if len(found) < 10:
            return


def events(net):
    today, out = dt.date.today(), []
    months = [dt.date(today.year + (today.month - 1 + k) // 12, (today.month - 1 + k) % 12 + 1, 1) for k in range(3)]
    # Space out all pages. Consecutive requests without a pause can trigger HTTP 429.
    for first in months:
        if first != months[0]:
            sleep(4)
        for title, when, day in month(net, first):
            name, weight = next((v for words, v in RELEASES.items() if words in title), (None, 0))
            if name:
                time = dt.datetime.strptime(day + " 08", "%Y.%m.%d %H").replace(tzinfo=ZoneInfo("Europe/Berlin")).astimezone(dt.UTC)
                out.append(E(f"de.{re.sub('[^a-z0-9]+', '_', name.lower())}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "DE", name, weight, "destatiscal", period=period(when)))
    return out
