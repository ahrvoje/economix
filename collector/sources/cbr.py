"""Bank of Russia, web service for daily data. Key: METHOD/FIELD, for example mrrf7DXML/val (international reserves each week, USD bn)
and mrrfXML/p1 (each month, USD mn: p1 all, p2 without gold, p3 currencies, p6 gold; the date is the first day after the month).
The methods are in https://www.cbr.ru/DailyInfoWebServ/DailyInfo.asmx"""
import datetime as dt
import xml.etree.ElementTree as ET

from ..net import each
from ..periods import parse

URL = "https://www.cbr.ru/DailyInfoWebServ/DailyInfo.asmx"
ASK = ('<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>'
       '<{0} xmlns="http://web.cbr.ru/"><fromDate>1998-01-01</fromDate><ToDate>{1}</ToDate></{0}></soap:Body></soap:Envelope>')


def page(key):
    return "https://www.cbr.ru/eng/hd_base/mrrf/" + ("mrrf_7d/" if "7D" in key else "mrrf_m/") if key.startswith("mrrf") else URL


def fetch(keys, net):
    def one(k):
        method, field = k.split("/")
        body = net.get(URL, data=ASK.format(method, dt.date.today()), headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": f"http://web.cbr.ru/{method}"})
        rows = [{c.tag: c.text for c in el} for el in ET.fromstring(body).iter() if el.find(field) is not None]
        return sorted((parse(next(v for v in r.values() if "T" in v)), float(r[field])) for r in rows) or LookupError("no data for this key")
    return each(keys, one, 2)
