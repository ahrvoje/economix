"""Wikidata query service: national elections of the coming 13 months, for the calendar. It has no series.
Only dates with the precision of a day; the last day of a month is a placeholder in Wikidata, so it is removed."""
import datetime as dt
import json
import re
from urllib.parse import quote

from ..geo import GEO
from ..model import E

URL = "https://query.wikidata.org/sparql?format=json&query="
FIND = """SELECT ?e ?d WHERE {{ ?e wdt:P585 ?d . FILTER(?d >= "{}T00:00:00Z"^^xsd:dateTime && ?d < "{}T00:00:00Z"^^xsd:dateTime)
 ?e wdt:P31/wdt:P279* wd:Q40231 . }}"""
READ = """SELECT ?e ?eLabel ?d ?iso WHERE {{ VALUES ?e {{ {} }} ?e p:P585/psv:P585 [ wikibase:timeValue ?d ; wikibase:timePrecision 11 ] ;
 wdt:P17/wdt:P297 ?iso . SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}"""
NATIONAL = re.compile(r"(general|presidential|parliamentary|legislative|federal) election$")
HIGH = set("US DE FR IT GB JP CA IN BR KR MX TR AU ES PL AR ID ZA UA TW IL HR".split())
CEREMONIAL = set("DE IT GR IN IL".split())                 # the president has little power


def _ask(net, query):
    return json.loads(net.get(URL + quote(query)))["results"]["bindings"]


def events(net):
    today = dt.date.today()
    found = {(r["e"]["value"], r["d"]["value"][:10]) for r in _ask(net, FIND.format(today, today + dt.timedelta(400)))}
    if not found:
        return []
    items = sorted({"wd:" + e.rsplit("/", 1)[1] for e, _ in found})
    out = {}
    for r in _ask(net, READ.format(" ".join(items))):
        day, geo, name = r["d"]["value"][:10], r["iso"]["value"], re.sub(r"^next ", "", r["eLabel"]["value"], flags=re.I)
        placeholder = (dt.date.fromisoformat(day) + dt.timedelta(1)).day == 1
        if (r["e"]["value"], day) in found and NATIONAL.search(name) and geo in GEO and not placeholder:
            near = GEO[geo].regions and {"EU", "Non-EU Europe", "Ex-Yugoslavia"} & set(GEO[geo].regions)
            weight = 1 if geo in CEREMONIAL and "presidential" in name else 3 if geo in HIGH else 2 if near else 1
            out[day, name] = E(f"strat.{geo.lower()}.election", day + "T00:00:00Z", geo, name, weight, "wikidata", period=day[:4], date_only=True)
    return [out[k] for k in sorted(out)]
