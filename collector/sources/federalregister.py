"""Federal Register of the United States: headlines on tariffs, export controls and sanctions. It has no series.
Documents of the export control agency (BIS), the trade representative (USTR) and the sanctions office (OFAC)."""
import datetime as dt
import json
import re

from ..model import N

URL = ("https://www.federalregister.gov/api/v1/documents.json?order=newest&per_page=100&fields[]=title&fields[]=publication_date&fields[]=html_url"
       "&conditions[agencies][]=industry-and-security-bureau&conditions[agencies][]=trade-representative-office-of-united-states"
       "&conditions[agencies][]=foreign-assets-control-office&conditions[publication_date][gte]={}")
WANT = re.compile(r"tariff|dut(y|ies)\b|imports?\b|exports?\b|sanction|critical mineral|semiconductor|section (232|301)|entity list|"
                  r"petroleum|artificial intelligence|defense production|general license|safeguard", re.I)
SKIP = re.compile(r"Information Collection|Notice of OFAC Sanctions Actions?$|Technical Corrections|Correction$")


def news(net):
    groups = {}
    for r in json.loads(net.get(URL.format(dt.date.today() - dt.timedelta(60)))).get("results", []):
        if WANT.search(r["title"]) and not SKIP.search(r["title"]):
            groups.setdefault((r["publication_date"], r["title"][:90]), []).append(r)       # equal decisions about many countries
    out = [N(day + "T00:00:00Z", "US", "federalregister", rs[0]["title"] + (f" (and {len(rs) - 1} similar documents)" if rs[1:] else ""), rs[0]["html_url"])
           for (day, _), rs in groups.items()]
    return sorted(out, key=lambda n: n.time, reverse=True)
