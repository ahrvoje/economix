"""Our World in Data charts. Key: chart/place or chart/place/column. The place is the code of the file, or the name if there is no code,
for example nuclear-warhead-stockpiles/USA and minerals?measure=share_of_global&metric=production&mineral=cobalt&type=mine/COD"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://ourworldindata.org/grapher/{}.csv{}csvType=full&useColumnShortNames=true"
TIME = ("year", "quarter", "month", "week", "day", "date")


def page(key):
    return "https://ourworldindata.org/grapher/" + key.split("/")[0]


def fetch(keys, net):
    def table(chart):
        name, _, view = chart.partition("?")
        return list(csv.DictReader(io.StringIO(net.text(URL.format(name, f"?{view}&" if view else "?")))))
    tables = each({k.split("/")[0] for k in keys}, table)

    def one(k):
        chart, place, *column = k.split("/")
        rows = tables[chart]
        if isinstance(rows, Exception):
            raise rows
        time = next(c for c in rows[0] if c in TIME)
        value = column[0] if column else list(rows[0])[list(rows[0]).index(time) + 1]
        found = sorted((parse(r[time]), float(r[value])) for r in rows if place in (r.get("code"), r["entity"]) and r[value])
        if not found:
            raise LookupError("no data for this key")
        return found
    return each(keys, one)
