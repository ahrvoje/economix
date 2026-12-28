"""IMF data API (SDMX). Key: AGENCY,FLOW/SERIES, for example IMF.RES,WEO/HRV.NGDP_RPCH.A (three-letter country codes).
WEO groups: G001 world, G110 advanced, G200 emerging, G163 euro area. Future periods are IMF projections."""
import csv
import datetime as dt
import io
from collections import defaultdict

from ..model import Vintage
from ..net import each
from ..periods import parse

URL = "https://api.imf.org/external/sdmx/2.1/data/{}/{}"


def page(key):
    return "https://data.imf.org/en/Data-Explorer?datasetUrn=" + key.split("/")[0].replace(",", ":")


def _groups(keys):
    g = defaultdict(list)
    for k in keys:
        flow, dims = k.split("/")
        area, rest = dims.split(".", 1)
        g[flow, rest].append(area)
    return [(f, r, tuple(sorted(a)[i:i + 60])) for (f, r), a in g.items() for i in range(0, len(a), 60)]


def _rows(net, flow, rest, areas):
    text = net.text(URL.format(flow, "+".join(areas) + "." + rest), headers={"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"})
    return csv.DictReader(io.StringIO(text))


def fetch(keys, net):
    def one(g):
        flow, rest, areas = g
        if "detail=" not in rest:
            rest += ("&" if "?" in rest else "?") + "detail=dataonly"
        found = defaultdict(list)
        for row in _rows(net, flow, rest, areas):
            if row["OBS_VALUE"] not in ("", "NaN"):
                found[row.get("COUNTRY") or row.get("REF_AREA")].append((parse(row["TIME_PERIOD"]), float(row["OBS_VALUE"])))
        return found
    out = {}
    for (flow, rest, areas), found in each(_groups(keys), one, 4).items():
        for a in areas:
            out[f"{flow}/{a}.{rest}"] = found if isinstance(found, Exception) else sorted(found[a]) if found.get(a) else LookupError("no data for this key")
    return out


def vintages(keys, net):
    """The WEO publication date and the last actual year are separate metadata fields."""
    # The latest row of each indicator contains the metadata for its full history.
    measures = "+".join(sorted({k.rsplit(".", 2)[1] for k in keys}))
    rows = _rows(net, "IMF.RES,WEO", measures + ".A?lastNObservations=1", ())
    meta = {f"IMF.RES,WEO/{r['COUNTRY']}.{r['INDICATOR']}.A": r for r in rows}
    out = {}
    for key in keys:
        if key not in meta:
            out[key] = LookupError("missing WEO metadata")
            continue
        row = meta[key]
        published = dt.date.fromisoformat(row["PUBLICATION_DATE"][:10])
        actual = row["LATEST_ACTUAL_ANNUAL_DATA"]
        if actual.startswith("FY"):
            # Some indicators omit the fiscal calendar. Use the same country's GDP calendar.
            gdp = meta.get(key.rsplit(".", 2)[0] + ".NGDP_RPCH.A", {})
            months = row.get("START_END_MONTHS_OF_REPORTING_YEAR") or gdp.get("START_END_MONTHS_OF_REPORTING_YEAR")
            year = int(actual[2:6]) + (months in ("July/June", "August/July", "October/September"))
        else:
            year = int(actual) if actual else published.year - 1
        out[key] = Vintage(published, dt.date(year, 12, 31) if year else dt.date.min)
    return out
