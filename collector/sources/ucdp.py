"""Uppsala Conflict Data Program: deaths in organised violence, best estimate. Key: month/place or year/place. The place is World or
a country or region name of the files, for example month/Ukraine, year/World. The files are lists, so this module adds the deaths.
Months come from candidate events: preliminary, revised each month. Years are final data, published in June."""
import csv
import io
import re
import zipfile
from collections import defaultdict

from ..net import each
from ..periods import parse

PAGE = "https://ucdp.uu.se/downloads/"
DEATHS = ("sb_total_deaths_best", "ns_total_deaths_best", "os_total_deaths_best")     # states, other groups, one-sided violence


def page(key):
    return PAGE


def _rows(kind, html, net):
    """(date, places, deaths)"""
    if kind == "year":
        link = re.search(r'https://[^"]+/organizedviolencecy-\d+-csv\.zip', html)[0]
        z = zipfile.ZipFile(io.BytesIO(net.get(link)))
        for r in csv.DictReader(io.StringIO(z.read(next(n for n in z.namelist() if n.endswith(".csv"))).decode("utf-8-sig"))):
            yield parse(r["year"]), [re.sub(r" \(.*", "", r["country"]), r["region"]], sum(float(r[c] or 0) for c in DEATHS)
        return
    names = set(re.findall(r"candidateged/(GEDEvent_v\d\d_[\d_]+\.csv)", html))           # one file for the first months, then one for each month
    first = max(names, key=len)
    year = int(first[10:12])
    names = {n for n in names if n == first or int(n[:-4].split("_")[-1]) > int(first[:-4].split("_")[-1])}
    names.add(f"GEDEvent_v{year - 1}_01_{year - 1}_12.csv")
    for text in each(names, lambda n: net.text(PAGE + "candidateged/" + n), 4).values():
        if isinstance(text, Exception):
            raise text
        for r in csv.DictReader(io.StringIO(text)):
            places = [re.sub(r" \(.*", "", r["country"]), r["region"]]
            if r["adm_1"] in ("Gaza Strip", "West Bank"):
                places.append("Gaza and West Bank")
            yield parse(r["date_start"]).replace(day=1), places, float(r["best"])


def fetch(keys, net):
    html = net.text(PAGE)

    def totals(kind):
        total = defaultdict(lambda: defaultdict(float))
        for d, places, deaths in _rows(kind, html, net):
            for place in ("World", *places):
                total[place][d] += deaths
        return total
    tables = each({k.split("/")[0] for k in keys}, totals)

    def one(k):
        kind, place = k.split("/", 1)
        if isinstance(tables[kind], Exception):
            raise tables[kind]
        if place not in tables[kind]:
            raise LookupError("no data for this key")
        return [(d, tables[kind][place].get(d, 0.0)) for d in sorted(tables[kind]["World"])]
    return each(keys, one)
