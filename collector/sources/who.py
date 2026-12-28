"""World Health Organization, Disease Outbreak News. It has headlines only, no series."""
import json
import re

from ..geo import GEO
from ..model import N

URL = "https://www.who.int/api/news/diseaseoutbreaknews?$orderby=PublicationDate%20desc&$top=20&$select=PublicationDate,Title,UrlName"
SITE = "https://www.who.int/emergencies/disease-outbreak-news"


def news(net):
    out = []
    for r in json.loads(net.get(URL))["value"]:
        title = r["Title"].strip().replace("Democratic Republic of the Congo", GEO["CD"].name)
        geo = next((g.code for g in GEO.values() if g.iso3 and re.search(rf"\b{re.escape(g.name)}\b", title)), "WORLD")
        out.append(N(r["PublicationDate"], geo, "who", "Outbreak news: " + title, f"{SITE}/item/{r['UrlName']}"))
    return out
