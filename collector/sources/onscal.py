"""UK Office for National Statistics: dates of the published and coming releases of the main economic indicators."""
import datetime as dt
import json
import re

from ..model import E

URL = "https://api.beta.ons.gov.uk/v1/search/releases?limit=1000&fromDate={}&toDate={}&release-type={}&sort={}"
IMPORTANCE = {"Consumer price inflation, UK": 3, "GDP monthly estimate, UK": 3, "GDP first quarterly estimate, UK": 3, "UK Labour Market": 3,
              "Retail sales, Great Britain": 2, "Public sector finances, UK": 2, "GDP quarterly national accounts, UK": 2, "Producer price inflation, UK": 2, "UK trade": 2,
              "Private rent and house prices, UK": 1, "Index of Production, UK": 1, "Index of Services, UK": 1, "Construction output in Great Britain": 1,
              "Balance of payments, UK": 1, "Business investment in the UK": 1}
NAMED_BY_RELEASE = ("UK Labour Market", "Private rent and house prices, UK")           # the month in their title is not the period of the data


def period(text):
    """'November 2026' -> 2026-11; 'October to December 2026' -> 2026-Q4"""
    if m := re.match(r"[A-Z][a-z]+ \d{4}", text):
        return dt.datetime.strptime(m[0], "%B %Y").strftime("%Y-%m")
    m = re.match(r"(January|April|July|October) to [A-Z][a-z]+ (\d{4})", text)
    return f"{m[2]}-Q{('January', 'April', 'July', 'October').index(m[1]) + 1}" if m else ""


def events(net):
    today, out = dt.date.today(), []
    for kind, first, last, order in (("type-published", -60, 0, "release_date_desc"), ("type-upcoming", 0, 70, "release_date_asc")):
        found = json.loads(net.text(URL.format(today + dt.timedelta(first), today + dt.timedelta(last), kind, order)))
        for x in (r["description"] for r in found["releases"]):
            m = re.fullmatch(r"(.*?):? ((?:[A-Z][a-z]+ to )?[A-Z][a-z]+ \d{4}.*)", x["title"])
            if not m or m[1] not in IMPORTANCE or x.get("cancelled"):
                continue
            time = dt.datetime.fromisoformat(x["release_date"]).astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            slug = re.sub("[^a-z0-9]+", "_", m[1].lower()).strip("_")
            out.append(E(f"gb.{slug}", time, "GB", m[1], IMPORTANCE[m[1]], "onscal", period="" if m[1] in NAMED_BY_RELEASE else period(m[2])))
    return out
