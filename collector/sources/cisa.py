"""US cyber security agency CISA, catalogue of known exploited vulnerabilities. Key: added (new entries in each complete month).
The file is a list, so this module counts the entries."""
import datetime as dt
import json
from collections import Counter

from ..net import each
from ..periods import parse

URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def page(key):
    return "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"


def fetch(keys, net):
    def one(k):
        n = Counter(r[{"added": "dateAdded"}[k]][:7] for r in json.loads(net.get(URL))["vulnerabilities"])
        months = sorted(n)[1:]                                               # the first month is the start of the list
        return [(parse(m), float(n[m])) for m in months if m < dt.date.today().isoformat()[:7]]
    return each(keys, one)
