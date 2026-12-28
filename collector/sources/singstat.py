"""Singapore Department of Statistics. Key: table/series number, for example M651101/4 (container throughput of the port)"""
import datetime as dt
import json

from ..net import each

URL = "https://tablebuilder.singstat.gov.sg/api/table/tabledata/{}?seriesNoORrowNo={}&limit=5000"


def page(key):
    return "https://tablebuilder.singstat.gov.sg/table/TS/" + key.split("/")[0]


def fetch(keys, net):
    def one(k):
        row = json.loads(net.get(URL.format(*k.split("/"))))["Data"]["row"][0]
        return sorted((dt.datetime.strptime(c["key"], "%Y %b").date(), float(c["value"])) for c in row["columns"] if c["value"] not in ("", "na", "-"))
    return each(keys, one, 3)
