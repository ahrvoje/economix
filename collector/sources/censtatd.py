"""Hong Kong Census and Statistics Department. Key: TABLE?dimension=code&... with the fields of the answer, for example
510-60001?freq=M&sv=CC_CM_1920&svDesc=Index (consumer prices). Give an empty code for a total: SEX= . The fields must select one series.
The guide is https://www.censtatd.gov.hk/en/API_Guide.html. A quarter has the number of its last month."""
import json
from urllib.parse import parse_qsl

from ..net import each
from ..periods import parse

URL = "https://www.censtatd.gov.hk/api/get.php?id={}&lang=en&full_series=1"


def page(key):
    return f"https://www.censtatd.gov.hk/en/web_table.html?id={key.split('?')[0]}"


def fetch(keys, net):
    tables = each({k.split("?")[0] for k in keys}, lambda t: json.loads(net.get(URL.format(t)))["dataSet"], 3)

    def one(k):
        table, q = k.split("?")
        if isinstance(tables[table], Exception):
            raise tables[table]
        rows = [r for r in tables[table] if all(r.get(a, "") == b for a, b in parse_qsl(q, True)) and isinstance(r["figure"], (int, float))]
        month = (lambda m: f"Q{int(m) // 3}") if "freq=Q" in q else str
        out = {parse(r["period"][:4] + "-" + month(r["period"][4:])): float(r["figure"]) for r in rows}
        return sorted(out.items()) if len(out) == len(rows) > 0 else LookupError(f"{len(rows)} values for {len(out)} periods")
    return each(keys, one)
