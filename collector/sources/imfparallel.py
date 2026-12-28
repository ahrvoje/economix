"""IMF working paper data, exchange rates from the trade in crypto assets. Key: CURRENCY.COUNTRY.INDICATOR.M, for example
ARS.ARG.BIT_SHD_PT.M (premium of the parallel rate over the official rate, %) and ARS.ARG.BIT_SHD_RT.M (parallel rate, for USD).
The dataset is IMF.STA,WPCPER. Its first dimension is not the country, so the adapter imf cannot read it."""
import csv
import io
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,WPCPER/{}"


def page(key):
    return "https://data.imf.org/en/Data-Explorer?datasetUrn=IMF.STA:WPCPER"


def fetch(keys, net):
    def table(_):
        dims = ["+".join(sorted(set(d))) for d in zip(*(k.split(".") for k in keys))]
        found = defaultdict(list)
        for r in csv.DictReader(io.StringIO(net.text(URL.format(".".join(dims)), headers={"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}))):
            if r["OBS_VALUE"] not in ("", "NaN"):
                found[".".join((r["CURRENCY"], r["COUNTRY"], r["INDICATOR"], r["FREQUENCY"]))].append((parse(r["TIME_PERIOD"]), float(r["OBS_VALUE"])))
        return found
    found = each([0], table)[0]
    return {k: found if isinstance(found, Exception) else sorted(found.get(k, [])) or LookupError("no data for this key") for k in keys}
