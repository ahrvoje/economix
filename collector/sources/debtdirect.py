"""TreasuryDirect, debt to the penny: a second path to the US federal debt. Keys: totalDebt, publicDebt (held by the public), USD, daily, 2 years.
Another site of the same department, so it protects against an outage but does not confirm the number."""
import datetime as dt
import json

from ..net import each

URL = "https://www.treasurydirect.gov/NP_WS/debt/search?startdate={}&enddate={}&format=json"


def page(key):
    return "https://treasurydirect.gov/government/historical-debt-outstanding/"


def fetch(keys, net):
    today = dt.date.today()
    rows = json.loads(net.get(URL.format(today - dt.timedelta(days=730), today)))["entries"]      # "December 23, 2026 EST"
    return each(keys, lambda k: sorted((dt.datetime.strptime(r["effectiveDate"].rsplit(" ", 1)[0], "%B %d, %Y").date(), float(r[k])) for r in rows))
