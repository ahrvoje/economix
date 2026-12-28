"""Stats NZ: dates and times of the coming releases of the main economic indicators."""
import datetime as dt
import re
from zoneinfo import ZoneInfo

from ..model import E

URL = "https://www.stats.govt.nz/release-calendar/calendar-export"
RELEASES = {"Consumers price index": ("Consumer prices", 3), "Gross domestic product": ("GDP", 3), "Labour market statistics": ("Unemployment and wages", 3),
            "Selected price indexes": ("Selected price indexes", 1), "Overseas merchandise trade": ("Trade balance", 1), "Electronic card transactions": ("Card spending", 1),
            "Building consents issued": ("Building consents", 1), "Balance of payments and international investment position": ("Balance of payments", 1), "Retail trade survey": ("Retail sales", 1)}


def events(net):
    text, now, out = re.sub(r"\r?\n[ \t]", "", net.text(URL)), dt.datetime.now(dt.UTC), []
    for block in text.split("BEGIN:VEVENT")[1:]:
        title, start = re.search(r"SUMMARY[^:]*:(.*)", block)[1].strip(), re.search(r"DTSTART[^:]*:(\S+)", block)[1]
        time = dt.datetime.strptime(start, "%Y%m%dT%H%M%S").replace(tzinfo=ZoneInfo("Pacific/Auckland")).astimezone(dt.UTC)
        m = re.fullmatch(r"(.*): (\w+ \d{4})( quarter)?", title)
        if m and m[1] in RELEASES and -60 <= (time - now).days <= 70:
            month, (name, weight) = dt.datetime.strptime(m[2], "%B %Y"), RELEASES[m[1]]
            when = f"{month:%Y}-Q{(month.month + 2) // 3}" if m[3] else f"{month:%Y-%m}"
            out.append(E(f"nz.{re.sub('[^a-z0-9]+', '_', name.lower())}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "NZ", name, weight, "statsnzcal", period=when))
    return out
