"""Belgrade Stock Exchange, closing value of an index for each trading day of the last three years. Key: belex15 (the most traded
shares) or belexline (all important shares). The terms permit personal use that is not commercial."""
import datetime as dt
import json

from ..net import each

URL = "https://www.bgdx.rs/eng/json/indeksi.php?s={}&p=3y"


def page(key):
    return f"https://www.bgdx.rs/eng/trgovanje/indeksi/{key}/istorijski"


def fetch(keys, net):
    def one(k):
        rows = json.loads(net.text(URL.format(k)))["dataProvider"]
        return sorted((dt.datetime.strptime(r["vd"], "%d.%m.%Y.").date(), float(r["v"])) for r in rows if float(r["v"]))
    return each(keys, one, 2)
