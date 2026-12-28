"""New York Fed markets data. Key: rate/field, for example sofr/percentRate, sofr/volumeInBillions, effr/targetRateTo and
sofrai/average30day (rates: sofr bgcr tgcr sofrai effr obfr). repo/ and reverserepo/totalAmtAccepted are the amounts of all
Federal Reserve operations of a day, in USD. acm/ACMTP10 is a column of the term premium model of Adrian, Crump and Moench."""
import datetime as dt
import json
from collections import defaultdict

import xlrd

from ..net import each
from ..periods import parse

API = "https://markets.newyorkfed.org/api/"
ACM = "https://www.newyorkfed.org/medialibrary/media/research/data_indicators/ACMTermPremium.xls"
OPERATIONS = {"repo": "rp/results/search.json?startDate=2021-07-28&operationTypes=repo",
              "reverserepo": "rp/reverserepo/propositions/search.json?startDate=2013-09-23"}


def page(key):
    kind = key.split("/")[0]
    if kind == "acm":
        return "https://www.newyorkfed.org/research/data_indicators/term-premia-tabs"
    if kind in OPERATIONS:
        return "https://www.newyorkfed.org/markets/desk-operations/" + kind.replace("reverserepo", "reverse-repo")
    return "https://www.newyorkfed.org/markets/reference-rates/" + kind.replace("sofrai", "sofr-averages-and-index")


def fetch(keys, net):
    acm = each(["acm"] if any(k.startswith("acm/") for k in keys) else [], lambda _: xlrd.open_workbook(file_contents=net.get(ACM)).sheet_by_name("ACM Daily")).get("acm")

    def one(k):
        kind, field = k.split("/")
        if kind == "acm":
            if isinstance(acm, Exception):
                raise acm
            column = acm.col_values(acm.row_values(0).index(field), 1)
            return sorted((dt.datetime.strptime(d, "%d-%b-%Y").date(), v) for d, v in zip(acm.col_values(0, 1), column) if v != "")
        if kind in OPERATIONS:
            total = defaultdict(float)
            for r in json.loads(net.get(API + OPERATIONS[kind]))["repo"]["operations"]:
                total[parse(r["operationDate"])] += r["totalAmtAccepted"]
            return sorted(total.items())
        url = f"rates/{'unsecured' if kind in ('effr', 'obfr') else 'secured'}/{kind}/search.json?startDate=2000-01-01&endDate={dt.date.today()}"
        rows = json.loads(net.get(f"{API}{url}&type={'volume' if field == 'volumeInBillions' else 'rate'}"))["refRates"]
        return sorted((parse(r["effectiveDate"]), float(r[field])) for r in rows if r.get(field) not in (None, "", "NA"))
    return each(keys, one)
