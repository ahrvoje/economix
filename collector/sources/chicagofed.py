"""Chicago Fed National Financial Conditions Index. Key: a column of the file: NFCI, ANFCI, Risk, Credit, Leverage.
The file with the same name on www.chicagofed.org stopped in April 2026."""
import csv
import datetime as dt
import io

from ..net import each

URL = "https://api.data.chicagofed.org/NFCI/nfci-data-series-csv.csv"


def page(key):
    return "https://www.chicagofed.org/research/data/nfci/current-data"


def fetch(keys, net):
    rows = list(csv.DictReader(io.StringIO(net.text(URL))))
    date = next(iter(rows[0]))
    return each(keys, lambda k: sorted((dt.datetime.strptime(r[date], "%m/%d/%Y").date(), float(r[k])) for r in rows if r[k]))
