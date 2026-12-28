"""Banja Luka Stock Exchange (Republika Srpska), value of an index for each trading day from 2004. Key: birs (shares), ors (bonds)"""
import datetime as dt
import json

from ..net import each

URL = "https://www.blberza.com/api/chartdata/index/{}?from=2004-01-01T00:00:00.000Z&to={}T23:59:59.000Z"


def page(key):
    return "https://www.blberza.com/Pages/Default.aspx"


def fetch(keys, net):
    def one(k):          # an item is: days since 1970-01-01, value
        rows = json.loads(net.get(URL.format(k, dt.date.today())))["Items"]
        return sorted((dt.date(1970, 1, 1) + dt.timedelta(days=r[0]), float(r[1])) for r in rows if r[1])
    return each(keys, one, 2)
