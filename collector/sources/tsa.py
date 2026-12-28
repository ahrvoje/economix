"""US Transportation Security Administration. Key: passengers (people who pass the security checks at US airports, each day, from 2019)."""
import datetime as dt
import re

from ..net import each

URL = "https://www.tsa.gov/travel/passenger-volumes"


def page(key):
    return URL


def fetch(keys, net):
    this = dt.date.today().year
    pages = each([URL] + [f"{URL}/{y}" for y in range(2019, this)], net.text, 4)

    def one(k):
        if k != "passengers":
            raise LookupError("unknown key")
        if isinstance(pages[URL], Exception):
            raise pages[URL]
        out = {}
        for text in pages.values():      # the page of the last year can be late in January; then the main page still has it
            for m in re.finditer(r">(\d{1,2})/(\d{1,2})/(\d{4})</td>\s*<td[^>]*>([\d,]+)</td>", text if isinstance(text, str) else ""):
                out[dt.date(int(m[3]), int(m[1]), int(m[2]))] = float(m[4].replace(",", ""))
        if gone := set(range(2019, max(out).year + 1)) - {d.year for d in out}:
            raise LookupError(f"no data for {sorted(gone)}")
        return sorted(out.items())
    return each(keys, one)
