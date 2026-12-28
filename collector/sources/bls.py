"""US Bureau of Labor Statistics, public API. Key: a BLS series ID, for example CUSR0000SA0. Add @30 to get 30 years, not 10.
Without a registration key the service permits 25 requests a day, with 25 series and 10 years in each one.
Some months are missing: the government was closed in October 2025, and those surveys were never made."""
import datetime as dt
import json

from ..periods import parse

URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/"


def page(key):
    return "https://data.bls.gov/timeseries/" + key.split("@")[0]


def _date(year, period):
    """M11 -> November, Q03 -> third quarter, A01 -> year. M13 and Q05 are averages of the year."""
    if period in ("M13", "Q05"):
        return None
    return parse(year if period[0] == "A" else f"{year}-{period[1:]}" if period[0] == "M" else f"{year}-Q{period[-1]}")


def fetch(keys, net):
    this, years = dt.date.today().year, {k: int(k.partition("@")[2] or 10) for k in keys}
    parts = []
    for back in range(0, max(years.values()), 10):
        some = sorted(k for k in keys if years[k] > back)
        parts += [(this - back, tuple(some[i:i + 25])) for i in range(0, len(some), 25)]

    def one(part):
        end, some = part
        answer = json.loads(net.get(URL, json={"seriesid": [k.split("@")[0] for k in some], "startyear": str(end - 9), "endyear": str(end)}))
        if answer["status"] != "REQUEST_SUCCEEDED":
            raise RuntimeError(" ".join(answer["message"])[:150])
        return {s["seriesID"]: [(_date(p["year"], p["period"]), float(p["value"].replace(",", ""))) for p in s["data"]
                                if p["value"] != "-" and _date(p["year"], p["period"])] for s in answer["Results"]["series"]}
    out = {k: [] for k in keys}
    limit = None
    for end, some in parts:
        try:
            found = limit or one((end, some))
        except Exception as e:
            found = e
            if "daily threshold" in str(e).lower() or "HTTP 429" in str(e):
                limit = e
        for k in some:
            if isinstance(found, Exception):
                out[k] = found
            elif not isinstance(out[k], Exception):
                out[k] = out[k] + found.get(k.split("@")[0], [])
    return {k: p if isinstance(p, Exception) else sorted(p) or LookupError("no data for this key") for k, p in out.items()}
