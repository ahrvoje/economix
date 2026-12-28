"""US Treasury Fiscal Data. Keys: dts/customs (daily deposits of customs duties, million USD) and table/row/field of the
Monthly Treasury Statement, for example mts_table_4/Customs Duties/current_month_gross_rcpt_amt (before refunds, USD) and
mts_table_9/National Defense/current_month_rcpt_outly_amt. The row must have a unique name in its table."""
import json
from urllib.parse import quote

from ..net import each
from ..periods import parse

URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/{}?filter={}:eq:{}&fields=record_date,{}&page[size]=10000&sort=record_date"
CUSTOMS = ("Customs and Certain Excise Taxes", "DHS - Customs and Certain Excise Taxes", "DHS - Customs Duties, Taxes, and Fees")     # until May 2020, until November 2025, now


def page(key):
    return "https://fiscaldata.treasury.gov/datasets/" + ("daily-treasury-statement/" if key.startswith("dts") else "monthly-treasury-statement/")


def fetch(keys, net):
    def rows(path, column, value, field):
        return [(parse(r["record_date"]), float(r[field])) for r in json.loads(net.get(URL.format(path, column, quote(value), field)))["data"] if r[field] != "null"]

    def one(k):
        if k == "dts/customs":
            total = {}
            for name in CUSTOMS:
                for d, v in rows("dts/deposits_withdrawals_operating_cash", "transaction_catg", name, "transaction_today_amt"):
                    total[d] = total.get(d, 0) + v
            return sorted(total.items())
        table, row, field = k.split("/")
        return sorted(rows("mts/" + table, "classification_desc", row, field)) or LookupError("no data for this key")
    return each(keys, one)
