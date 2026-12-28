"""US Customs and Border Protection. Key: a border region in the file, for example Southwest Land Border.
Number of people met at the border in each month. The file has one row for each office and nationality, so this module adds the rows."""
import csv
import datetime as dt
import io
import re
from collections import defaultdict

from ..net import each

SITE = "https://www.cbp.gov"
PAGE = SITE + "/document/stats/nationwide-encounters"


def page(key):
    return PAGE


def fetch(keys, net):
    html, total = net.text(PAGE), defaultdict(lambda: defaultdict(float))
    done = set()
    for path in re.findall(r'href="([^"]*nationwide-encounters-fy[^"]*-aor\.csv)"', html):      # the newest file comes first
        span = re.search(r"fy(\d\d)-fy(\d\d)", path)
        years = set(range(int(span[1]), int(span[2]) + 1)) - done
        if years:
            done |= years
            for r in csv.DictReader(io.StringIO(net.text(SITE + path))):
                fiscal = int(r["Fiscal Year"][:4])
                if fiscal % 100 in years:
                    month = dt.datetime.strptime(r["Month (abbv)"].title(), "%b").month
                    total[r["Land Border Region"]][dt.date(fiscal - (month > 9), month, 1)] += int(r["Encounter Count"])
    return each(keys, lambda k: sorted(total[k].items()) or LookupError("no data for this key"))
