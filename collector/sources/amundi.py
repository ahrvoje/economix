"""Amundi ETF, official net asset value (NAV) of its exchange traded funds, for each trading day. Key: ISIN of the share class,
for example LU1681043672 (MSCI World, USD), or ISIN@date for the values from this date only, if the fund had a different index before.
A fund with "Acc" in its name keeps the dividends, a fund with "Dist" pays them out."""
import datetime as dt
import json

from ..net import each

URL = "https://www.amundietf.co.uk/mapi/ProductAPI/getProductsData"
# The list of funds depends on the country. Germany has all funds of the catalogue.
ASK = {"context": {"countryCode": "DEU", "languageCode": "de", "userProfileName": "RETAIL"}, "characteristics": ["ISIN"],
       "historics": [{"indicator": "officialNav", "startDate": "1990-01-01", "endDate": "2050-01-01"}]}


def page(key):
    return f"https://www.amundietf.co.uk/pdfDocuments/monthly-factsheet/{key.split('@')[0]}/ENG/GBR/INSTITUTIONNEL/ETF"


def _date(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.UTC).date()


def fetch(keys, net):
    isins = sorted({k.split("@")[0] for k in keys})
    parts = [tuple(isins[i:i + 12]) for i in range(0, len(isins), 12)]

    def one(part):
        funds = json.loads(net.get(URL, json={**ASK, "productIds": part}))["products"]
        return {f["productId"]: f["historics"][0]["historicalData"] or [] for f in funds}
    funds = {i: found if isinstance(found, Exception) else found.get(i, []) for part, found in each(parts, one, 4).items() for i in part}
    out = {}
    for k in keys:
        isin, _, start = k.partition("@")
        got = funds[isin]
        out[k] = got if isinstance(got, Exception) else sorted((_date(p["date"]), float(p["data"])) for p in got if p["data"]
                                                              and _date(p["date"]).isoformat() >= start) or LookupError("no such fund")
    return out
