"""US Bureau of Economic Analysis: release dates of GDP, income and prices (PCE), trade and the external balance."""
import datetime as dt
import html
import re
from dataclasses import replace

from ..model import E, N
from ..net import each

URL = "https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics"
SITE = "https://www.bea.gov"
RELEASES = (SITE + "/news/current-releases", SITE + "/news/archive?field_related_product_target_id=All&created_1=All&title=")
IMPORTANCE = (("GDP (", 3), ("Personal Income and Outlays", 3), ("U.S. International Trade in Goods and Services", 2), ("U.S. International Transactions", 1))


def period(text):
    """', 4th Quarter and Year 2026' -> 2026-Q4; ', December and Annual 2026' -> 2026-12"""
    if m := re.search(r"([1-4])\w\w Quarter.*?(\d{4})", text):
        return f"{m[2]}-Q{m[1]}"
    m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)\b.*?(\d{4})", text)
    return dt.datetime.strptime(f"{m[1]} {m[2]}", "%B %Y").strftime("%Y-%m") if m else ""


def _articles(net, schedule):
    """Match by subject and reference period. A page can be created before its release time."""
    now = dt.datetime.now(dt.UTC)
    times = {(e.name, e.period): e.time for e in schedule if e.period and dt.datetime.fromisoformat(e.time) <= now}
    out = {}
    for page in each(RELEASES, net.text).values():
        if isinstance(page, Exception):
            continue
        for row in re.findall(r"<tr\b.*?</tr>", page, re.S):
            m = re.search(r'<a href="(/news/\d{4}/[^"]+)"[^>]*>(.*?)</a>', row, re.S)
            if m:
                title = html.unescape(m[2])
                name, _, rest = title.removeprefix("U.S. ").partition(",")
                if time := times.get((name, period(rest))):
                    out[time, name] = N(time, "US", "beacal", title, SITE + m[1])
    return out


def news(net):
    found = _articles(net, _schedule(net))
    if not found:
        raise LookupError("no dated news releases")
    return list(found.values())


def values(text):
    """Read the announced changes. Never substitute a quarterly or annual change for a monthly one."""
    out = {}
    if m := re.search(r"Real gross domestic product \(GDP\s*\) (increased|decreased) at an annual rate of ([\d.]+) percent", text):
        out["gdp"] = float(m[2]) * (-1 if m[1] == "decreased" else 1)
    if m := re.search(r"From the preceding month, the PCE price index (?:for \w+ )?(increased|decreased) ([\d.]+) percent", text):
        out["pce"] = float(m[2]) * (-1 if m[1] == "decreased" else 1)
        if core := re.match(r"\s*\.\s*Excluding food and energy, the PCE price index (?:also )?(increased|decreased) ([\d.]+) percent", text[m.end():]):
            out["core"] = float(core[2]) * (-1 if core[1] == "decreased" else 1)
    if m := re.search(r"goods and services (deficit|surplus) was \$([\d.]+) billion", text):
        out["trade"] = float(m[2]) * (-1 if m[1] == "deficit" else 1)
    if m := re.search(r"current-account (deficit|surplus) [^.]+?by \$[\d.]+ billion, or [\d.]+ percent, to \$([\d.]+) billion", text):
        out["account"] = float(m[2]) * (-1 if m[1] == "deficit" else 1)
    return out


def _schedule(net):
    text = re.sub(r"\r?\n[ \t]", "", net.text(URL)).replace("\\", "")
    now, out = dt.datetime.now(dt.UTC), []
    for block in text.split("BEGIN:VEVENT")[1:]:
        title, time = re.search(r"SUMMARY:(.*)", block)[1].strip(), re.search(r"DTSTART[^:]*:(\w+)", block)[1]
        time = dt.datetime.strptime(time, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.UTC)
        weight = next((w for start, w in IMPORTANCE if title.startswith(start)), 0)
        if weight and -60 <= (time - now).days <= 95:
            name, _, rest = title.partition(",")
            slug = re.sub("[^a-z0-9]+", "_", name.lower().replace("u.s. ", "")).strip("_")
            out.append(E(f"us.{slug}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "US", name.replace("U.S. ", ""), weight, "beacal", period=period(rest)))
    return out


def events(net):
    out = _schedule(net)
    articles = _articles(net, out)
    pages = each(articles, lambda k: values(" ".join(html.unescape(re.sub(r"<[^>]*>", " ", net.text(articles[k].url))).split())), 2)
    for e in out.copy():
        data = pages.get((e.time, e.name), {})
        if isinstance(data, Exception):
            data = {}
        if e.name == "Personal Income and Outlays":
            e.name, e.unit, e.actual = "PCE Price Index m/m", "%", data.get("pce")
            out.append(replace(e, id="us.core_pce", name="Core PCE Price Index m/m", actual=data.get("core")))
        elif e.name.startswith("GDP ("):
            e.unit, e.actual = "%", data.get("gdp")
        elif e.name == "International Trade in Goods and Services":
            e.unit, e.actual = "USD bn", data.get("trade")
        elif e.name.startswith("International Transactions"):
            e.name, e.unit, e.actual = "Current account balance", "USD bn", data.get("account")
    return out
