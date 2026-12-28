"""VanEck, exchange traded funds in the US: net asset value (NAV) of one share for each day, USD. Key: ticker, one of SLUGS.
The file is adjusted for splits. The funds pay their dividends out. robots.txt asks for 25 seconds between two requests,
so this source is for very few funds. The index levels in the same file belong to MarketVector: do not use them."""
import datetime as dt
import io
import time

import openpyxl

SLUGS = {"ESPO": "video-gaming-esports-etf-espo", "MOO": "agribusiness-etf-moo"}
DELAY = 25


def page(key):
    return f"https://www.vaneck.com/us/en/investments/{SLUGS[key]}/overview/"


def _nav(blob):
    rows = openpyxl.load_workbook(io.BytesIO(blob), read_only=True).worksheets[0].iter_rows(max_col=2, values_only=True)
    if (next(rows), next(rows))[1] != ("Date", "NAV"):
        raise LookupError("the columns of the file have changed")
    return sorted((dt.datetime.strptime(d, "%m/%d/%Y").date(), float(v)) for d, v in rows if d and v is not None)


def fetch(keys, net):
    out = {}
    for i, k in enumerate(sorted(keys)):
        time.sleep(DELAY if i else 0)
        try:
            out[k] = _nav(net.get(f"https://www.vaneck.com/us/en/investments/{SLUGS[k]}/downloads/fundhistoprices/"))
        except Exception as e:      # the other fund must continue
            out[k] = e
    return out
