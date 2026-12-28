"""Oesterreichische Nationalbank, data web service. Key: POSITION/HIERARCHY/FREQUENCY, for example VDBZIUDRB/24/D (average yield of Austrian
government bonds, daily). List: https://www.oenb.at/isadataservice/content?lang=EN, then add &hierid=24"""
import xml.etree.ElementTree as ET

from ..net import each
from ..periods import parse

URL = "https://www.oenb.at/isadataservice/data?pos={}&hierid={}&freq={}&lang=EN"


def page(key):
    return URL.format(*key.split("/"))


def fetch(keys, net):
    def one(k):
        rows = ET.fromstring(net.get(URL.format(*k.split("/")))).iter("obs")
        return sorted((parse(o.get("periode")), float(o.get("value"))) for o in rows if o.get("value") != "NaN") or LookupError("no data for this key")
    return each(keys, one, 4)
