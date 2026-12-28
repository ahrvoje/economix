"""FXMacroData: dates of the coming US releases and Treasury auctions, collected from the publishers' own schedules.

Only the calendar for the US dollar is free without a key. It has no values.
It has no time for the Treasury. An auction of notes or bonds usually closes at 13:00 New York, and the refunding statement comes at 08:30.
"""
import datetime as dt
import json
import re
from zoneinfo import ZoneInfo

from .. import periods
from ..model import E

URL = "https://api.fxmacrodata.com/v1/calendar/usd"
AHEAD = 70                    # days
SKIP = {"cb_assets", "m2", "distillate_inventories", "gasoline_inventories", "business_confidence", "durable_goods_orders_ex_defense"}
IMPORTANCE = {"high": 3, "medium": 2, "low": 1}
QUARTERS = ("First", "Second", "Third", "Fourth")


def period(x):
    """'December 2026', 'Fourth Quarter 2026' or the last day of the period -> the name of the period."""
    t = x.get("reference_period") or ""
    if m := re.fullmatch(r"(\w+) Quarter (\d{4})", t):
        return f"{m[2]}-Q{QUARTERS.index(m[1]) + 1}"
    if re.fullmatch(r"\d{4}-\d\d-\d\d", t):
        return periods.label("1w" if "claims" in x["release"] else "1m", dt.date.fromisoformat(t))
    return dt.datetime.strptime(t, "%B %Y").strftime("%Y-%m") if t else ""


def events(net):
    end = dt.datetime.now(dt.UTC) + dt.timedelta(days=AHEAD)
    out = []
    for x in json.loads(net.text(URL))["data"]:
        time = dt.datetime.fromtimestamp(x["announcement_datetime"], dt.UTC)
        name = re.sub(r" \(announced.*", "", x["name"])
        if time > end or x["release"] in SKIP or "Bill" in name:
            continue
        if x["release"].startswith("treasury_") and not x["time_announced"]:
            hour, minute = (8, 30) if "refunding" in x["release"] else (13, 0)
            time = time.astimezone(ZoneInfo("America/New_York")).replace(hour=hour, minute=minute).astimezone(dt.UTC)
        slug = re.sub("[^a-z0-9]+", "_", name.lower()).strip("_")
        out.append(E(f"us.{slug}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "US", name, IMPORTANCE[x["event_importance"]], "fxmacrodata", period=period(x)))
    return out
