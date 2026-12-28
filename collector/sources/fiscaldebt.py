"""US Treasury Fiscal Data: debt, its interest rate, cash and the monthly deficit. Keys:
debt/tot_pub_debt_out_amt and debt/debt_held_public_amt (daily, USD); rate/Total Marketable (average interest rate, % a year);
cash (closing balance of the Treasury General Account, daily, million USD); deficit (monthly surplus or deficit, USD);
mspd/Bills, mspd/Notes and so on (marketable debt by type of security, million USD)."""
import json
from urllib.parse import quote

from ..net import each
from ..periods import parse

URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/{}?fields=record_date,{}&filter={}&page[size]=10000&sort=-record_date"
TABLES = {     # first part of the key: table, column with the value, column that must be equal to the second part, page
    "debt": ("v2/accounting/od/debt_to_penny", None, "", "debt-to-the-penny"),
    "rate": ("v2/accounting/od/avg_interest_rates", "avg_interest_rate_amt", "security_desc", "average-interest-rates-treasury-securities"),
    "mspd": ("v1/debt/mspd/mspd_table_1", "total_mil_amt", "security_class_desc", "monthly-statement-public-debt"),
    "cash": ("v1/accounting/dts/operating_cash_balance", "open_today_bal", "account_type", "daily-treasury-statement"),      # the closing balance is in this column
    "deficit": ("v1/accounting/mts/mts_table_5", "current_month_net_outly_amt", "line_code_nbr", "monthly-treasury-statement"),
}
ROW = {"cash": "Treasury General Account (TGA) Closing Balance", "deficit": "5694"}


def page(key):
    return f"https://fiscaldata.treasury.gov/datasets/{TABLES[key.split('/')[0]][3]}/"


def fetch(keys, net):
    def one(k):
        kind, _, row = k.partition("/")
        table, column, by, _ = TABLES[kind]
        column, row = column or row, ROW.get(kind, row)
        rows = json.loads(net.get(URL.format(table, column, f"{by}:eq:{quote(row)}" if by else "")))["data"]
        if not rows:
            raise LookupError(f"no rows for {k}")
        return sorted((parse(r["record_date"]), float(r[column])) for r in rows if r[column] != "null")
    return each(keys, one, 4)
