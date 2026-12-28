"""National Bank of Ukraine, price statistics (data of the State Statistics Service). Key: INDICATOR/CHANGE, for example prices_price_ci_/PCCM_
(core inflation). PCCM_ is the change in % from the same month of the year before, PCPM_ from the month before.
The bank gives the first day after the month; the adapter gives the last day of the month. Only indicators without regions: the headline index has 27 regions and is too large for one request."""
import datetime as dt
import json

from ..net import each
from ..periods import DAY, parse

URL = "https://bank.gov.ua/NBUStatService/v1/statdirectory/inflation?id_api={}&start=20100101&end={:%Y%m%d}&json"


def page(key):
    return "https://bank.gov.ua/en/statistic/macro-indicators"


def fetch(keys, net):
    def one(k):
        indicator, change = k.split("/")
        rows = json.loads(net.get(URL.format(indicator, dt.date.today())))
        return sorted((parse(r["dt"]) - DAY, float(r["value"])) for r in rows if r["tzep"] == change and r["value"] is not None) or LookupError("no data for this key")
    return each(keys, one, 2)
