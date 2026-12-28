"""Budapest Stock Exchange, closing values for each trading day. Key: a name in CODES. Indices from 2000: BUX, BUMIX (smaller companies),
CETOP (large companies of Central Europe). Shares in HUF from 2010: OTP, MOL, RICHTER.
The exchange has the numbers of all other shares in the form "Data download" of PAGE."""
import csv
import datetime as dt
import io
import re

PAGE = "https://www.bse.hu/Prices-and-Markets/Data-download"
CODES = {"BUX": ("INDEX", -1), "BUMIX": ("INDEX", -2), "CETOP": ("INDEX", -4), "OTP": ("PROMPT", 528), "MOL": ("PROMPT", 518), "RICHTER": ("PROMPT", 608)}
GROUP = {"INDEX": "-1", "PROMPT": "W_RESZVENYA"}
FIRST = {"INDEX": "2000.01.01.", "PROMPT": "2010.01.01."}


def page(key):
    return PAGE


def fetch(keys, net):
    form = net.text(PAGE)               # the form gives a token for this session, so all requests are in this thread
    url = "https://www.bse.hu" + re.search(r'historicalgenerator-url="([^"]+)"', form)[1] + "?_csrf=" + re.search(r'name="_csrf" content="([^"]+)"', form)[1]
    found = {k: [] for k in keys}
    for market in sorted({CODES[k][0] for k in keys}):
        ask = {"startingValue": FIRST[market], "endingValue": f"{dt.date.today():%Y.%m.%d.}", "resolution": "DAY_TO_DAY", "market": market,
               "format": "CSV", "type": "CLOSING", "currentCategory": GROUP[market],
               "selectionList": [{"category": GROUP[market], "selectedInstruments": [{"id": CODES[k][1], "code": k} for k in sorted(keys) if CODES[k][0] == market]}]}
        for r in csv.DictReader(io.StringIO(net.text(url, json=ask))):
            if r["Last price"]:
                found[r["Name"]].append((dt.datetime.strptime(r["Date"], "%d.%m.%Y.").date(), float(r["Last price"])))
    return {k: sorted(p) or LookupError("no values") for k, p in found.items()}
