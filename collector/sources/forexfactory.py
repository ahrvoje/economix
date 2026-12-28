"""Forex Factory: calendar of the current week with the market consensus and the previous value.

The file has no actual values. It changes at most once an hour, and the site permits two requests in five minutes.
"""
import datetime as dt
import json
import re

from ..model import E

URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
GEO = {"USD": "US", "EUR": "EA", "GBP": "GB", "JPY": "JP", "CAD": "CA", "AUD": "AU", "NZD": "NZ", "CHF": "CH", "CNY": "CN", "All": "WORLD"}
LANDS = {"German ": "DE", "French ": "FR", "Italian ": "IT", "Spanish ": "ES"}      # the title starts with the country in the euro area
IMPORTANCE = {"High": 3, "Medium": 2, "Low": 1, "Holiday": 1}
UNITS = {"%": "%", "K": "thousand", "M": "mn", "B": "bn", "T": "tn", "": ""}


def number(text):
    """'215K' -> (215.0, 'thousand'). Pairs such as '4.36|2.4' and votes such as '5-0-4' are not one number."""
    m = re.fullmatch(r"<?([-+]?[\d,]*\.?\d+)([%KMBT]?)", (text or "").strip())
    return (float(m[1].replace(",", "")), UNITS[m[2]]) if m else (None, "")


def events(net):
    out = []
    for x in json.loads(net.text(URL)):
        geo, name = GEO.get(x["country"]), x["title"]
        if not geo:
            continue
        for word, land in LANDS.items():
            if geo == "EA" and name.startswith(word):
                geo, name = land, name[len(word):]
        (consensus, unit), (previous, unit2) = number(x["forecast"]), number(x["previous"])
        time = dt.datetime.fromisoformat(x["date"]).astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        out.append(E(f"{geo.lower()}.{re.sub('[^a-z0-9]+', '_', name.lower()).strip('_')}", time, geo, name, IMPORTANCE.get(x["impact"], 1),
                     "forexfactory", unit or unit2, consensus=consensus, previous=previous))
    return out
