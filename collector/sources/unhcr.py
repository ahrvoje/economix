"""UN Refugee Agency, population statistics. Key: field/country of origin, for example refugees/UKR, idps/SDN or refugees/World.
Countries have their ISO code of three letters. Fields: refugees (under the mandate of UNHCR), asylum_seekers, idps (displaced in the own country), oip (other people in need of protection)."""
import json

from ..net import each
from ..periods import parse

URL = "https://api.unhcr.org/population/v1/population/?limit=1000&yearFrom=1951&yearTo=2030"


def page(key):
    return "https://www.unhcr.org/refugee-statistics/download"


def fetch(keys, net):
    def one(k):
        field, origin = k.split("/")
        rows = json.loads(net.get(URL + ("" if origin == "World" else "&cf_type=ISO&coo=" + origin)))["items"]
        found = sorted((parse(str(r["year"])), float(r[field])) for r in rows if str(r[field]) not in ("-", "", "None"))
        if not found:
            raise LookupError("no data for this key")
        return found
    return each(keys, one)
