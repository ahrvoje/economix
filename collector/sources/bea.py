"""US Bureau of Economic Analysis, flat files of the national accounts (NIPA). Key: M, Q or A, then the series code,
for example M/DPCERG (price index of consumer spending) and Q/A191RX (real GDP). Money is in million USD, at an annual rate for M and Q.
The code of a line is in https://apps.bea.gov/national/Release/TXT/SeriesRegister.txt."""
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://apps.bea.gov/national/Release/TXT/NipaData{}.txt"


def page(key):
    return "https://apps.bea.gov/iTable/?reqid=19&step=2&isuri=1&categories=survey"


def fetch(keys, net):
    wanted = defaultdict(set)
    for k in keys:
        wanted[k.split("/")[0]].add(k.split("/")[1])

    def one(freq):
        found = defaultdict(list)
        for line in net.text(URL.format(freq)).splitlines():      # DPCERG,2026M11,"1,234.5"
            code, _, rest = line.partition(",")
            if code in wanted[freq]:
                period, _, value = rest.partition(",")
                found[code].append((parse(period), float(value.strip('"').replace(",", ""))))
        return found
    out = {}
    for freq, found in each(wanted, one, 3).items():
        for c in wanted[freq]:
            out[f"{freq}/{c}"] = found if isinstance(found, Exception) else sorted(found[c]) if c in found else LookupError("no data for this key")
    return out
