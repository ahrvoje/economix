"""Federal Reserve Board: calendar of FOMC meetings and minutes, Beige Book, surveys, main statistics, speeches and holidays."""
import datetime as dt
import html
import json
import re
from zoneinfo import ZoneInfo

from ..model import E

URL = "https://www.federalreserve.gov/json/calendar.json"
IMPORTANCE = (("FOMC", 3), ("Beige Book", 2), ("Senior Loan Officer", 2), ("G.17", 2), ("G.19", 1), ("Z.1", 1), ("Senior Credit Officer", 1), ("Holiday", 1),
              ("Testimony - Chair", 3), ("Speech - Chair", 3), ("Testimony", 1), ("Speech", 1), ("Discussion", 1), ("Panel Discussion", 1))


def events(net):
    now, out = dt.datetime.now(dt.UTC), []
    for x in json.loads(net.text(URL))["events"]:
        name = " ".join(html.unescape(x.get("title", "")).split())
        weight = next((w for start, w in IMPORTANCE if name.startswith(start)), 0)
        if not weight or not re.fullmatch(r"\d{4}-\d\d", x.get("month", "")):
            continue
        clock = re.match(r"(\d+):(\d\d) ([ap])", x.get("time", ""))
        hour, minute = (int(clock[1]) % 12 + 12 * (clock[3] == "p"), int(clock[2])) if clock else (0, 0)
        for day in re.findall(r"\d+", str(x.get("days", ""))):
            time = dt.datetime(int(x["month"][:4]), int(x["month"][5:]), int(day), hour, minute, tzinfo=ZoneInfo("America/New_York")).astimezone(dt.UTC)
            if -60 <= (time - now).days <= 70:
                slug = "bank_holiday" if name.startswith("Holiday") else re.sub("[^a-z0-9]+", "_", name.lower()).strip("_")
                out.append(E(f"us.{slug}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "US", name, weight, "fedcal"))
    return out
