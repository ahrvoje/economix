"""RWI/ISL Container Throughput Index of more than 60 ports. Key: column number in the sheet Output, for example 2
(1 original, 2 seasonally adjusted, 3 trend; 4 to 6 the same for the ports from Le Havre to Hamburg).
The name of the file contains the date of the press release, so the newest release gives the link."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each

SITE = "https://www.rwi-essen.de"
LIST = SITE + "/presse/wissenschaftskommunikation/pressemitteilungen"


def page(key):
    return SITE + "/containerindex"


def fetch(keys, net):
    release = re.search(r'href="([^"]*containerumschlag-index[^"]*)"', net.text(LIST), re.I)[1]
    file = re.search(r'href="([^"]*containerumschlag-index[^"]*\.xlsx)"', net.text(release if release.startswith("http") else SITE + release), re.I)[1]
    raw = net.get(file if file.startswith("http") else SITE + file)
    rows = [r for r in openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)["Output"].iter_rows(values_only=True) if isinstance(r[0], dt.datetime)]
    return each(keys, lambda k: sorted((r[0].date(), float(r[int(k)])) for r in rows if isinstance(r[int(k)], (int, float))))
