"""India, Ministry of Statistics (MoSPI), eSankhyiki API. Key: PATH/COLUMN?query, for example
wpi/getWpiRecords/index_value?base_year=2022-23&major_group_code=1000000000 (wholesale prices). The query must select one series.
The service gives at most 100 rows, the newest first. In the consumer price index a group brings all its items, but its own row is the first of each month.
For these keys add @ and a number of months, for example cpi/getCPIData/index?base_year=2024&state_code=1&sector_code=3&division_code=1@24 (food):
the adapter then sends one request for each month."""
import datetime as dt
import json

from ..net import each

URL = "https://api.mospi.gov.in/api/{}?{}&limit=100&Format=JSON"


def page(key):
    return "https://esankhyiki.mospi.gov.in/"


def fetch(keys, net):
    def ask(path, q):
        return json.loads(net.get(URL.format(path, q)))["data"]

    def monthly(path, q, months):
        now = dt.date.today().year * 12 + dt.date.today().month - 1
        found = each(range(now - months, now + 1), lambda n: ask(path, f"{q}&year={n // 12}&month_code={n % 12 + 1}")[:1], 4)
        for r in found.values():
            if isinstance(r, Exception):
                raise r
        return [r[0] for r in found.values() if r]

    def one(k):
        path, q = k.split("?")
        path, column = path.rsplit("/", 1)
        q, _, months = q.partition("@")
        rows = [r for r in (monthly(path, q, int(months)) if months else ask(path, q)) if r[column] not in ("", None)]
        out = {dt.datetime.strptime(f"{r['year']} {r['month'][:3]}", "%Y %b").date(): float(r[column]) for r in rows}
        return sorted(out.items()) if len(out) == len(rows) > 0 else LookupError(f"{len(rows)} rows for {len(out)} months")
    return each(keys, one, 2)
