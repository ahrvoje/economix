"""IMF PortWatch: ship traffic from satellite signals. Keys: point/<number>/<field> for a strait or canal, for example
point/6/n_tanker (Hormuz); country/<ISO3>/<field> for port calls and trade in tonnes, for example country/HRV/import."""
import csv
import io
import json
from collections import defaultdict
from urllib.parse import urlencode

from ..periods import parse

URL = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/{}/FeatureServer/0/query?"
TABLE = {"point": ("Daily_Chokepoints_Data", "portid"), "country": ("Daily_Trade_Data_REG", "ISO3")}
ITEM = {"point": "3da2b9ca97684916b75c4013f95d18ab", "country": "e5d926daf73844889d670f7adc95b791"}


def page(key):
    return "https://portwatch.imf.org/"


def _bulk(kind, net):
    """Hub can serve an old file after the underlying table changes."""
    url = f"https://hub.arcgis.com/api/v3/datasets/{ITEM[kind]}_0/downloads"
    for file in json.loads(net.get(url))["data"]:
        a = file["attributes"]
        if a["format"] == "csv" and a["featureSet"] == "full" and a["status"] == "ready" and a["contentLastModified"] == a["source"]["lastEditDate"]:
            raw = net.get(url + "/data?format=csv&spatialRefId=4326")
            return csv.DictReader(io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline=""))


def fetch(keys, net):
    fields = defaultdict(lambda: defaultdict(set))
    for k in keys:
        kind, place, field = k.split("/")
        fields[kind][place].add(field)

    def rows(kind):
        table, column = TABLE[kind]
        prefix = "chokepoint" if kind == "point" else ""
        places = [prefix + p for p in sorted(fields[kind])]
        names = sorted(set.union(*fields[kind].values()))
        query = dict(where=column + " IN ('" + "','".join(places) + "')", outFields=",".join([column, "date", *names]),
                     orderByFields=column + ",date", returnGeometry="false", cacheHint="true", resultType="standard", resultRecordCount=10000, f="json")
        offset = 0
        while True:
            js = json.loads(net.get(URL.format(table) + urlencode(dict(query, resultOffset=offset))))
            if js.get("error", {}).get("code") == 429:
                raise RuntimeError("HTTP 429 from PortWatch")
            if "features" not in js:
                raise LookupError(str(js)[:120])
            yield from (item["attributes"] for item in js["features"])
            if not js.get("exceededTransferLimit") or not js["features"]:
                return
            offset += len(js["features"])

    def read(kind, items):
        found = defaultdict(list)
        column = TABLE[kind][1]
        for row in items:
            place = row[column].removeprefix("chokepoint")
            if place not in fields[kind]:
                continue
            day = parse(row["date"].replace("/", "-"))
            for field in fields[kind][place]:
                if row[field] not in (None, ""):
                    found[f"{kind}/{place}/{field}"].append((day, float(row[field])))
        return found

    got, limit = {}, None
    for kind in fields:
        try:
            got[kind] = limit or read(kind, rows(kind))
        except Exception as e:
            got[kind] = e
            if "HTTP 429" in str(e):
                limit = e
        if isinstance(got[kind], Exception):
            try:
                if file := _bulk(kind, net):
                    got[kind] = read(kind, file)
            except Exception:
                pass    # Keep the query error when the alternate file is also unavailable.
    result = {}
    for k in keys:
        data = got[k.split("/")[0]]
        result[k] = data if isinstance(data, Exception) else sorted(data[k]) or LookupError("no data for this key")
    return result
