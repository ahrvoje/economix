"""US Consumer Financial Protection Bureau, average prime offer rates for fixed-rate mortgages. Key: the term in years, for example 30 or 15.
Weekly, % a year, with the points that a borrower pays, so a little higher than the rate of the Freddie Mac survey."""
import csv
import datetime as dt
import io

from ..net import each

URL = "https://files.ffiec.cfpb.gov/apor/YieldTableFixed.txt"


def page(key):
    return "https://ffiec.cfpb.gov/tools/rate-spread"


def fetch(keys, net):
    rows = list(csv.DictReader(io.StringIO(net.text(URL)), delimiter="|"))
    return each(keys, lambda k: sorted((dt.datetime.strptime(r["Term of Loan in Years"], "%m/%d/%Y").date(), float(r[k])) for r in rows))
