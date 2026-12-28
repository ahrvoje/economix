"""Bank of Japan, Tankan survey, in the same API as boj. Here 202604 is the fourth quarter of 2026, not April.
Key: CODE of database CO, for example TK99F1000601GCQ01000 (large manufacturers, business conditions) and TK99F1000601GCQ11000
(their forecast: the date is the quarter to which the forecast belongs)."""
import csv
import io

from ..periods import parse

URL = "https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=CO&code={}"


def page(key):
    return "https://www.boj.or.jp/en/statistics/tk/index.htm"


def fetch(keys, net):
    rows = list(csv.reader(io.StringIO(net.text(URL.format(",".join(sorted(keys)))))))
    head = next(i for i, r in enumerate(rows) if r and r[0] == "SERIES_CODE")
    day, value = rows[head].index("SURVEY_DATES"), rows[head].index("VALUES")
    out = {k: [] for k in keys}
    for r in rows[head + 1:]:
        if len(r) > value and r[0] in out and r[value] not in ("", "null"):
            out[r[0]].append((parse(f"{r[day][:4]}-Q{int(r[day][4:])}"), float(r[value])))
    return {k: sorted(v) or LookupError("no data for this key") for k, v in out.items()}
