"""HM Land Registry, UK House Price Index. Key: REGION/COLUMN, for example united-kingdom/Average price All property types"""
import csv
import io
from urllib.parse import quote

from ..net import each
from ..periods import parse

SITE = "https://landregistry.data.gov.uk/"
URL = SITE + "app/ukhpi/download/new.csv?from=1995-01-01&to=2099-12-01&location="


def page(key):
    return SITE + "app/ukhpi/browse?location=" + quote("http://landregistry.data.gov.uk/id/region/" + key.split("/")[0], safe="")


def fetch(keys, net):
    def one(k):
        region, column = k.split("/")
        rows = csv.DictReader(io.StringIO(net.text(URL + quote("http://landregistry.data.gov.uk/id/region/" + region, safe=""))))
        if column == "House price index All property types" and column not in rows.fieldnames:
            column = "Mynegai prisiau tai Pob math o eiddo"
        return sorted((parse(r["Period"]), float(r[column])) for r in rows if r[column])
    return each(keys, one, 2)
