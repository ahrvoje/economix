"""Eurostat: dates of the Euro indicators, the main releases for the euro area and the EU. Eurostat publishes them at 11:00 Luxembourg time."""
import datetime as dt
import re
from zoneinfo import ZoneInfo

from ..model import E

URL = "https://ec.europa.eu/eurostat/o/calendars/eventsIcal?theme=0&category=2"        # category 2: Euro indicators
HIGH = ("Flash estimate inflation", "Preliminary flash estimate GDP")
MEDIUM = ("Inflation (HICP)", "Flash estimate GDP", "GDP main aggregates", "Unemployment", "Industrial production", "Retail trade", "Labour cost index", "International trade")


def events(net):
    text = re.sub(r"\r?\n[ \t]", "", net.text(URL)).replace("\\", "")
    now, out = dt.datetime.now(dt.UTC), []
    for block in text.split("BEGIN:VEVENT")[1:]:
        name, day = re.search(r"SUMMARY[^:]*:(.*)", block)[1].strip(), re.search(r"DTSTART[^:]*:(\d{8})", block)[1]
        time = dt.datetime.strptime(day + "11", "%Y%m%d%H").replace(tzinfo=ZoneInfo("Europe/Luxembourg")).astimezone(dt.UTC)
        if -60 <= (time - now).days <= 70 and "Euro indicators" in block:
            slug = re.sub("[^a-z0-9]+", "_", name.lower()).strip("_")
            out.append(E(f"ea.{slug}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "EA", name, 3 if name.startswith(HIGH) else 2 if name.startswith(MEDIUM) else 1, "eurostatcal"))
    return out
