"""Central Bank of Nigeria, money market indicators of each month. Key: a field, for example mpr (policy rate), interBankCallRate, treasuryBill,
primeLending, maxLending. The bank writes 0.00 for a month before the rate existed."""
import datetime as dt
import json

from ..net import each

URL = "https://www.cbn.gov.ng/api/GetAllMoneyMarketIndicators"


def page(key):
    return "https://www.cbn.gov.ng/rates/mnymktind.html"


def fetch(keys, net):
    def one(k):
        return sorted((dt.date(r["tyear"], r["tmonth"], 1), float(r[k])) for r in json.loads(net.get(URL)) if r[k] not in ("", "0.00", None))
    return each(keys, one)
