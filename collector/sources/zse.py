"""Zagreb Stock Exchange and its subsidiary in Ljubljana. Keys:
zagreb/index/ISIN     closing value, for example zagreb/index/HRZB00ICBEX6 (CROBEX), from 2016
ljubljana/index/ISIN  for example ljubljana/index/SI0026109882 (SBITOP), from 2018
zagreb/share/ISIN     last price of the day in EUR, for example zagreb/share/HRPODRRA0004 (Podravka), five years.
                      The exchange converts the prices before 2023 from kuna.
ljubljana/share/ISIN  the same, for example ljubljana/share/SI0031102120 (Krka)"""
import datetime as dt
import json

from ..net import each
from ..periods import parse

SITES = {"zagreb": ("https://zse.hr", "https://rest.zse.hr", "2016-01-01"), "ljubljana": ("https://ljse.si", "https://rest.ljse.si", "2018-01-01")}
INDEX = "{}/json/indexHistory/{}/{}/{}/en?restAPI={}/web/Bvt9fe2peQ7pwpyYqODM/"


def page(key):
    site, kind, isin = key.split("/")
    return f"{SITES[site][0]}/en/{'indeks/365' if kind == 'index' else 'papir/310'}?isin={isin}"


def fetch(keys, net):
    def one(k):
        site, kind, isin = k.split("/")
        if kind == "share":
            days = json.loads(net.get(page(k) + "&range=5y"))["moves"]
            return sorted((parse(d), float(v.replace(",", ""))) for d, v in zip(days["date"], days["price"], strict=True) if v)
        home, rest, first = SITES[site]
        rows = json.loads(net.get(INDEX.format(home, isin, first, dt.date.today(), rest)))["rows"]
        return sorted((dt.datetime.strptime(r["date"], "%m/%d/%Y").date(), float(r["last_value"].replace(",", ""))) for r in rows if r["last_value"])
    return each(keys, one, 4)
