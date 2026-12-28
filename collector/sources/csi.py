"""China Securities Index Company, closing values of each trading day from 2010. Key: CODE/FIELD, for example 000300/close (CSI 300)
and 000300/peg (price to earnings of the last 12 months). Other codes: 000001 SSE Composite, 000905 CSI 500, 000688 STAR 50."""
import datetime as dt
import json

from ..net import each
from ..periods import parse

URL = "https://www.csindex.com.cn/csindex-home/perf/index-perf?indexCode={}&startDate={}0101&endDate={}1231"
FIRST, STEP = 2010, 2          # a request for more years can need a minute


def page(key):
    return f"https://www.csindex.com.cn/en/indices/index-detail/{key.split('/')[0]}"


def fetch(keys, net):
    years = range(FIRST, dt.date.today().year + 1, STEP)

    def load(job):
        code, year = job
        rows = json.loads(net.get(URL.format(code, year, year + STEP - 1)))["data"] or []
        return [r for r in rows if r["tradeDate"][4:] != "0101"]           # this first row repeats the next trading day
    parts = each({(k.split("/")[0], y) for k in keys for y in years}, load, 4)

    def one(k):
        code, field = k.split("/")
        found = [parts[code, y] for y in years]
        for part in found:
            if isinstance(part, Exception):       # do not return a history with a gap
                raise part
        return sorted((parse(r["tradeDate"]), float(r[field])) for part in found for r in part if r[field])
    return each(keys, one, 1)
