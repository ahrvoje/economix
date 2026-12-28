"""US Congressional Budget Office, data files on GitHub. Key: dataset/type of file/variable, always from the newest report, for example
historical_budget/annual_fy/deficit_total_gdp_share, ten_year_budget/annual_fy/proj_deficit_total_timing_adj_gdp_share (projection) and
economic_projections/quarterly/output_gap. A fiscal year ends on 30 September."""
import csv
import datetime as dt
import io
import json

from ..net import each
from ..periods import parse

SITE = "https://raw.githubusercontent.com/US-CBO/cbo-data/main/"


def page(key):
    return "https://github.com/US-CBO/cbo-data"


def _newest(net, key):
    """(month of the report, address of the file)"""
    name, kind, _ = key.split("/")
    files = next(d for d in json.loads(net.text(SITE + "catalog.json"))["datasets"] if d["identifier"] == name)["distribution"]
    return max((f["vintage"], f["downloadURL"]) for f in files if f["file_type"] == kind)


def fetch(keys, net):
    def one(k):
        rows = csv.DictReader(io.StringIO(net.text(SITE + _newest(net, k)[1])))
        out = [(dt.date(int(r["date"][2:]), 9, 30) if r["date"].startswith("FY") else parse(r["date"].upper()), float(r["value"]))
               for r in rows if r["variable"] == k.split("/")[2] and r["value"]]
        if not out:
            raise LookupError("no data for this key")
        return sorted(out)
    return each(keys, one, 4)


def vintages(keys, net):
    return {k: d for k, d in each(keys, lambda k: parse(_newest(net, k)[0]), 4).items() if isinstance(d, dt.date)}
