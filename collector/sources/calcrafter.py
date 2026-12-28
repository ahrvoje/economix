"""US softwood lumber producer prices. Key: the index on the CalcRafter data page."""
import csv
import io

from ..periods import parse


def page(key):
    return f"https://calcrafter.com/{key}/"


def fetch(keys, net):
    def series(k):
        rows = csv.DictReader(io.StringIO(net.text(page(k) + "data.csv")))
        return [(parse(r["month"]), float(r["ppi_index"])) for r in rows if r["ppi_index"]]
    return {k: series(k) for k in keys}
