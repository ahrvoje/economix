"""Central Bank of Nigeria, inflation rates of the National Bureau of Statistics. Key: a field, for example allItemsYearOn (headline),
foodYearOn and allItemsLessFrmProdAndEnergyYearOn (core): change in % from the same month of the year before."""
import datetime as dt
import json

from ..net import each

URL = "https://www.cbn.gov.ng/api/GetAllInflationRates"


def page(key):
    return "https://www.cbn.gov.ng/rates/inflrates.html"


def fetch(keys, net):
    def one(k):
        return sorted((dt.date(int(r["tyear"]), int(r["tmonth"]), 1), float(r[k])) for r in json.loads(net.get(URL)) if r[k] not in ("", None))
    return each(keys, one)
