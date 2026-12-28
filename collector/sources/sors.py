"""Statistical Office of the Republic of Serbia, open data. Key: DATASET?column=code&column=code

The columns are those of the CSV file, for example 1702IND01?IDVrPod=2. The codes must select one series.
"""
import csv
import datetime as dt
import io
from collections import defaultdict

from ..net import each

URL = "https://opendata.stat.gov.rs/data/WcfJsonRestService.Service1.svc/dataset/{}/3/csv"


def page(key):
    return f"https://data.stat.gov.rs/Home/Result/{key.split('IND')[0]}?languageCode=en-US"


def fetch(keys, net):
    sets = defaultdict(list)
    for k in keys:
        sets[k.split("?")[0]].append(k)
    out = {}
    for name, rows in each(sets, lambda s: list(csv.DictReader(io.StringIO(net.text(URL.format(s))))), 4).items():
        for k in sets[name]:
            try:
                if isinstance(rows, Exception):
                    raise rows
                out[k] = _series(rows, dict(x.split("=") for x in k.partition("?")[2].split("&") if x))
            except Exception as e:
                out[k] = e
    return out


def _series(rows, codes):
    """Months (01 to 12), else quarters (K1 to K4). The annual rows (00) are not used."""
    found = defaultdict(dict)
    for r in rows:
        if r["vrednost"] and all(r[c] == v for c, v in codes.items()) and r["mes"] != "00":
            scale, month = ("1q", int(r["mes"][1]) * 3 - 2) if r["mes"][0] == "K" else ("1m", int(r["mes"]))
            day = dt.date(int(r["god"]), month, 1)
            if day in found[scale]:
                raise LookupError("the key selects more than one series")
            found[scale][day] = float(r["vrednost"])
    if not found:
        raise LookupError("no values")
    return sorted(found[min(found)].items())
