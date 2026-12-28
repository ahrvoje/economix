"""Narodowy Bank Polski. Key: ref for the reference rate, by effective date."""
import datetime as dt
from xml.etree import ElementTree

from ..periods import in_force

URL = "https://static.nbp.pl/dane/stopy/stopy_procentowe"


def page(key):
    return URL + "_archiwum.xml"


def fetch(keys, net):
    history = ElementTree.fromstring(net.get(page("ref")))
    current = ElementTree.fromstring(net.get(URL + ".xml"))
    changes = {dt.date.fromisoformat(row.get("obowiazuje_od")): float(row.find("pozycja[@id='ref']").get("oprocentowanie").replace(",", "."))
               for row in history.findall("pozycje")}
    latest = current.find(".//pozycja[@id='ref']")
    changes[dt.date.fromisoformat(latest.get("obowiazuje_od"))] = float(latest.get("oprocentowanie").replace(",", "."))
    return {"ref": in_force(changes, dt.date.today())}
