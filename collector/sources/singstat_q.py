"""Singapore Department of Statistics, quarterly tables (singstat reads the monthly ones). Key: TABLE/SERIES, for example M015662/1 (real GDP)"""
import json

from ..net import each
from ..periods import parse
from .singstat import URL, page  # noqa: F401  the same publisher and pages


def fetch(keys, net):
    def one(k):
        row = json.loads(net.get(URL.format(*k.split("/"))))["Data"]["row"][0]
        return sorted((parse(f"{c['key'][:4]}-Q{c['key'][5]}"), float(c["value"])) for c in row["columns"] if c["value"] not in ("", "na", "-"))
    return each(keys, one, 3)
