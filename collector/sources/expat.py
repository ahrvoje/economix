"""Expat Asset Management (Sofia), exchange traded funds on national share indices of Central and South-East Europe: net asset value
of one unit, EUR. Key: name of the fund page, for example ExpatRomaniaBET. The funds keep the dividends."""
import datetime as dt
import json

from ..net import each

URL = "https://expat.bg/en/funds/{}"


def page(key):
    return URL.format(key)


def fetch(keys, net):
    def one(k):
        text = net.text(URL.format(k))
        i = text.index("{", text.index("window.graphsData"))
        points = json.loads(json.JSONDecoder().raw_decode(text, i)[0]["beginning_navps"]["points"])
        return sorted((dt.datetime.fromtimestamp(ms / 1000, dt.UTC).date(), float(v)) for ms, v in points if v)
    return each(keys, one, 4)
