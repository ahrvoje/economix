"""Statistics Canada, web data service. Key: number of a vector, for example 41690973 (consumer prices, all items). All keys share one request."""
import json

from ..periods import parse

URL = "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods"


def page(key):
    return f"https://www150.statcan.gc.ca/t1/tbl1/en/sbv.action?vectorNumbers=v{key}"


def fetch(keys, net):
    out = {k: LookupError("no data for this key") for k in keys}
    for r in json.loads(net.get(URL, json=[{"vectorId": int(k), "latestN": 1300} for k in sorted(keys)])):
        if r["status"] == "SUCCESS" and r["object"]["vectorDataPoint"]:
            out[str(r["object"]["vectorId"])] = sorted((parse(p["refPer"]), float(p["value"])) for p in r["object"]["vectorDataPoint"] if p["value"] is not None)
    return out
