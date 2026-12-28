"""US Treasury, Treasury International Capital (TIC). Keys:
holders/NAME       Treasury securities held by a country at the end of a month, USD bn, for example holders/Japan (from 2000).
                   Groups: Grand Total, Foreign Official. After 2025, only the largest 20 holders have numbers.
securities/COLUMN  long-term US securities held by all foreigners, USD mn: for_lt_treas_pos, for_lt_agcy_pos, for_lt_corp_pos, for_lt_eqty_pos
flows/NUMBER       net flows of a month, USD mn, by column number of the file npr_history.txt: 30 all, 31 private, 32 official"""
import datetime as dt
import re
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://ticdata.treasury.gov/resource-center/data-chart-center/tic/Documents/"
FILES = {"holders": "slt_table5.txt", "securities": "slt_table1.txt", "flows": "npr_history.txt"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def page(key):
    return URL + FILES[key.split("/")[0]]


def _rows(net, name):
    return [[c.strip().strip('"') for c in line.split("\t")] for line in net.text(URL + name).splitlines()]


def _add(found, name, dates, row):
    """Of two values for a month, the first is the newer estimate."""
    name = re.sub(r" \d/$", "", name).replace("Of Which: ", "").replace("For. ", "Foreign ")
    for d, v in zip(dates, row):
        if d and re.fullmatch(r"-?[\d.,]+", v):
            found[name].setdefault(d, float(v.replace(",", "")))


def _holders(net):
    found, dates = defaultdict(dict), []
    for r in _rows(net, FILES["holders"]):                    # the last 13 months
        if r[0] == "Country":
            dates = [None] + [parse(m) for m in r[1:] if m]
        elif dates:
            _add(found, r[0], dates, r)
    rows, dates = _rows(net, "mfhhis01.txt"), []
    for i, r in enumerate(rows):                              # one block for each year
        if r[0] == "Country":                                 # from 2002 to 2011 the January column is one row too high: not used
            dates = [dt.date(int(y), MONTHS.index(m) + 1, 1) if m in MONTHS and y.isdigit() else None for m, y in zip(rows[i - 1], r)]
        elif dates:
            _add(found, r[0], dates, r)
    return found


def _securities(net):
    found, rows = defaultdict(dict), _rows(net, FILES["securities"])
    head = next(r for r in rows if r[0] == "country")
    for r in rows:
        if r[0] == "Grand Total":
            for name, v in zip(head[3:], r[3:]):
                _add(found, name, [parse(r[2])], [v])
    return found


def _flows(net):
    found = defaultdict(dict)
    for r in _rows(net, FILES["flows"]):
        if re.fullmatch(r"\d{4}-[A-Z][a-z]{2}", r[0]):
            for i, v in enumerate(r[1:], 1):
                _add(found, str(i), [dt.datetime.strptime(r[0], "%Y-%b").date()], [v])
    return found


def fetch(keys, net):
    read = {"holders": _holders, "securities": _securities, "flows": _flows}
    tables = each({k.split("/")[0] for k in keys}, lambda kind: read[kind](net))
    out = {}
    for k in keys:
        got = tables[k.split("/")[0]]
        out[k] = got if isinstance(got, Exception) else sorted(got.get(k.split("/")[1], {}).items()) or LookupError("no data for this key")
    return out
