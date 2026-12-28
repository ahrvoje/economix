"""USDA Agricultural Marketing Service, livestock price reports (Mandatory Price Reporting), USD for 100 pounds. Keys:
pork_cutout, beef_choice (value of the meat of one carcass, each trading day) and cattle (live steers, average of a week, dated by its report)."""
import datetime as dt
import json

from ..net import each

URL = "https://mpr.datamart.ams.usda.gov/services/v1.1/reports/{}/{}?q=report_date={}:{}"
# key: report, section, field with the price, conditions
REPORTS = {
    "pork_cutout": (2498, "Cutout and Primal Values", "pork_carcass", {}),
    "beef_choice": (2453, "Current Cutout Values", "choice_600_900_current", {}),
    "cattle": (2477, "History", "weighted_avg_price", {"current_period": "WEEKLY WEIGHTED AVERAGES", "selling_basis_desc": "Live", "class_description": "Steer"}),
}


def page(key):
    return f"https://mpr.datamart.ams.usda.gov/services/v1.1/reports/{REPORTS[key][0]}"


def fetch(keys, net):
    today = dt.date.today()

    def one(k):
        report, section, field, only = REPORTS[k]
        rows = json.loads(net.get(URL.format(report, section, f"01/01/{today.year - 9}", f"{today:%m/%d/%Y}")))["results"]
        return sorted({dt.datetime.strptime(r["report_date"], "%m/%d/%Y").date(): float(r[field].replace(",", ""))
                       for r in rows if r.get(field) and all(r[a] == b for a, b in only.items())}.items())
    return each(keys, one)
