"""European Energy Exchange, auctions of EU emission allowances. Key: contract, T3PA (EU ETS 1, general allowances), EUR for each tonne of CO2.
One file for each year; the older years are in an archive. There are no auctions from the middle of December to the first week of January."""
import datetime as dt
import io
import re
import zipfile

import pandas

from ..net import each

SITE = "https://www.eex.com"
PAGE = SITE + "/en/markets/environmentals/eu-ets1-eu-ets2-auctions/eu-ets1-auctions"
YEAR = "https://public.eex-group.com/eex/eua-auction-report/emission-spot-primary-market-auction-report-{}-data.xlsx"


def page(key):
    return PAGE


def _auctions(file):
    """(date, contract, price) of each auction in one yearly file. The place of the heading changes from year to year."""
    rows = pandas.read_excel(io.BytesIO(file), header=None).values.tolist()
    top = next(i for i, r in enumerate(rows) if "Date" in r[:3])
    date, contract, price = (next(c for c, v in enumerate(rows[top]) if str(v).startswith(name)) for name in ("Date", "Contract", "Auction Price"))
    return [(r[date].date(), r[contract], float(r[price])) for r in rows[top + 1:] if isinstance(r[date], dt.datetime) and isinstance(r[price], (int, float)) and r[price] > 0]


def fetch(keys, net):
    year = dt.date.today().year
    new = each([YEAR.format(y) for y in (year - 1, year)], lambda u: _auctions(net.get(u)))         # in January one of them can be absent
    found = [x for v in new.values() if not isinstance(v, Exception) for x in v]
    if not found:
        raise next(iter(new.values()))
    with zipfile.ZipFile(io.BytesIO(net.get(SITE + re.search(r'href="(/[^"]+/Archive_Reports/[^"]+\.zip)"', net.text(PAGE))[1]))) as z:
        for name in z.namelist():
            if name.endswith((".xls", ".xlsx")):
                found += _auctions(z.read(name))
    return {k: sorted({d: p for d, c, p in found if c == k}.items()) or LookupError("no data for this key") for k in keys}
