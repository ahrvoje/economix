"""Bank of Canada, projections of the newest Monetary Policy Report (January, April, July, October), from the Valet service.
Key: end of the series name, for example SQP_CAN_CPI_YOY and SQP_CAN_GDP_YOY (quarters, change on the year before)
and AARGG_CAN_CPI_YOY and AARGG_CAN_GDP_YOY (years)."""
import datetime as dt
import json
import re

from ..net import each
from ..periods import parse

VALET = "https://www.bankofcanada.ca/valet/"


def page(key):
    return "https://www.bankofcanada.ca/publications/mpr/"


def _report(net):
    """For example MPR_2026M10"""
    return max(re.findall(r'"(MPR_20\d\dM\d\d)"', net.text(VALET + "lists/groups/json")))


def fetch(keys, net):
    new = _report(net)

    def one(k):
        rows = json.loads(net.get(f"{VALET}observations/{new}_{k}/json"))["observations"]
        return sorted((parse(r["d"]), float(r[f"{new}_{k}"]["v"])) for r in rows if r.get(f"{new}_{k}", {}).get("v"))
    return each(keys, one, 4)


def vintages(keys, net):
    y, m = _report(net)[4:].split("M")
    return dict.fromkeys(keys, dt.date(int(y), int(m), 15))        # the service gives only the month; the report comes in its second half
