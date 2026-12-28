"""Destatis (Germany), files of the experimental statistics EXSTAT. Key: FILE/COLUMN, for example lkw-maut-fahrleistungsindex/1"""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://www.destatis.de/DE/Service/EXSTAT/_Interaktiv/Daten/{}.csv?__blob=value"


def page(key):
    return "https://www.destatis.de/DE/Service/EXSTAT/_inhalt.html"


def fetch(keys, net):
    def one(k):
        name, col = k.split("/")
        rows = csv.reader(io.StringIO(net.text(URL.format(name))), delimiter=";")
        return sorted((parse(r[0].replace("/", "-")), float(r[int(col)].replace(",", "."))) for r in rows if r[0][:4].isdigit() and r[int(col)])
    return each(keys, one, 1)
