"""Philippine Statistics Authority, OpenSTAT. Key: PATH.px?variable=code&... with all variables of the table. The year and the month have *,
for example 2M/PI/CPI/2018NEW/0012M4ACP22.px?Geolocation=0&Commodity Description=0&Year=*&Period=* (consumer prices)."""
import datetime as dt
import json
from urllib.parse import parse_qsl

from ..net import each

SITE = "https://openstat.psa.gov.ph/PXWeb/"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def page(key):
    path = key.split("?")[0].split("/")
    return f"{SITE}pxweb/en/DB/DB__{'__'.join(path[:-1])}/{path[-1]}/"


def fetch(keys, net):
    def one(k):
        path, q = k.split("?")
        query = [{"code": c, "selection": {"filter": "all" if v == "*" else "item", "values": [v]}} for c, v in parse_qsl(q)]
        js = json.loads(net.get(SITE + "api/v1/en/DB/" + path, json={"query": query, "response": {"format": "json-stat"}}))["dataset"]
        cats = [js["dimension"][c]["category"] for c, v in parse_qsl(q) if v == "*"]
        years, months = ([c["label"][i] for i in sorted(c["index"], key=c["index"].get)] for c in cats)
        cells = zip(((y, m[:3]) for y in years for m in months), js["value"], strict=True)      # the month variable has also the mean of the year
        return sorted((dt.date(int(y), MONTHS.index(m) + 1, 1), float(v)) for (y, m), v in cells if m in MONTHS and v is not None)
    return each(keys, one, 2)
