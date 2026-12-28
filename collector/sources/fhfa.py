"""US Federal Housing Finance Agency, House Price Index. Key: hpi_type/hpi_flavor/frequency/place_id/column, for example
traditional/purchase-only/monthly/USA/index_sa (January 1991 = 100) and traditional/all-transactions/quarterly/USA/index_nsa.
The terms want this notice: This product uses FHFA Data but is neither endorsed nor certified by FHFA."""
import csv
import datetime as dt
import io
from collections import defaultdict

URL = "https://www.fhfa.gov/hpi/download/monthly/hpi_master.csv"


def page(key):
    return "https://www.fhfa.gov/data/hpi"


def fetch(keys, net):
    wanted, out = {tuple(k.split("/")[:4]) for k in keys}, defaultdict(list)
    for r in csv.DictReader(io.StringIO(net.text(URL))):
        name = r["hpi_type"], r["hpi_flavor"], r["frequency"], r["place_id"]
        if name in wanted:
            month = int(r["period"]) * (3 if r["frequency"] == "quarterly" else 1)
            for column in ("index_nsa", "index_sa"):
                if r[column]:
                    out["/".join(name + (column,))].append((dt.date(int(r["yr"]), month, 1), float(r[column])))
    return {k: sorted(out[k]) if k in out else LookupError("no data for this key") for k in keys}
