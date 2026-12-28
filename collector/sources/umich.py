"""University of Michigan, Surveys of Consumers. Keys: ICS (consumer sentiment), ICC (current conditions), ICE (expectations), index 1966Q1=100;
PX1 and PX5 (expected change of prices in the next year, and a year in the next 5 to 10 years, median, %).
The terms permit internal use only. If other people get access to the dashboard, remove this source."""
import csv
import datetime as dt
import io

from ..net import each

URL = "https://www.sca.isr.umich.edu/files/{}.csv"
FILES = {"ICS": ("tbmics", "ICS_ALL"), "ICC": ("tbmiccice", "ICC"), "ICE": ("tbmiccice", "ICE"), "PX1": ("tbmpx1px5", "PX_MD"), "PX5": ("tbmpx1px5", "PX5_MD")}


def page(key):
    return "https://www.sca.isr.umich.edu/tables.html"


def fetch(keys, net):
    def one(k):
        file, column = FILES[k]
        rows = csv.DictReader(io.StringIO(net.text(URL.format(file))))
        return sorted((dt.datetime.strptime(f"{r['Month']} {r['YYYY']}", "%B %Y").date(), float(r[column])) for r in rows if r[column].strip())
    return each(keys, one, 3)
