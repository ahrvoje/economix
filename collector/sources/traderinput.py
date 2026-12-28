"""Public BLS files distributed by TraderInput. Key: original BLS series ID, without the history suffix.
Use only files listed on the data page. Download each address at most once an hour."""
import csv
import datetime as dt
import io
import json
from collections import defaultdict
from zoneinfo import ZoneInfo

from ..model import E
from ..net import each
from ..periods import DAY, parse

ROOT = "https://traderinput.com/terminal/macro/"


def page(key):
    return "https://traderinput.com/data/"


def _file(key):
    if key.startswith("CU"):
        if key[8:] in ("SA0L1E", "SACL1E", "SA0E", "SASLE", "SASL2RS", "SAS4"):
            return "cpi/data/bulk/cpi-special-aggregates.csv"
        return "cpi/data/bulk/cpi-items-" + ("sa" if key.startswith("CUSR") else "nsa") + ".csv"
    if key.startswith("WPS"):
        return "ppi/data/series.csv"
    if key.startswith(("CES", "LNS")):
        return "nfp/data/nfp-series.csv"
    return ("jolts" if key.startswith("JTS") else "cpi") + "/data/" + key + ".json"


def fetch(keys, net):
    files = defaultdict(list)
    for k in keys:
        files[_file(k)].append(k)

    def one(path):
        body = net.text(ROOT + path, interval=3600)
        wanted = files[path]
        if path.endswith(".json"):
            data = json.loads(body)
            if data["id"] != wanted[0]:
                raise ValueError("wrong BLS series")
            return {data["id"]: [(parse(d), float(v)) for d, v in data["observations"] if v is not None]}
        rows = csv.reader(io.StringIO(body))
        head = next(rows)
        out = defaultdict(list)
        if head[:3] == ["series_id", "month", "index"]:
            for k, d, v, *_ in rows:
                if k in wanted and v:
                    out[k].append((parse(d), float(v)))
        else:
            columns = [(j, k) for j, k in enumerate(head) if k in wanted]
            for row in rows:
                if row[0] == "label":
                    continue
                day = parse(row[0])
                for j, k in columns:
                    if row[j]:
                        out[k].append((day, float(row[j])))
        return out

    result = {}
    for path, data in each(files, one, 3).items():
        for k in files[path]:
            result[k] = data if isinstance(data, Exception) else sorted(data.get(k, [])) or LookupError("missing BLS series")
    return result


def _releases(net, today):
    """Use only the first print and changes to the previous month announced in that release."""
    def rows(path):
        return csv.DictReader(io.StringIO(net.text(ROOT + path, interval=3600)))

    def previous(month):
        return (parse(month) - DAY).isoformat()[:7]

    def recent(day):
        return 0 <= (today - parse(day)).days <= 60

    out = []
    payrolls = {r["month"]: r for r in rows("nfp/data/payroll-revisions.csv") if r["first_print"]}
    for r in rows("nfp/data/release-dates.csv"):
        month = r["reference_month"]
        if r["status"] != "published" or month not in payrolls or not recent(r["release_date"]):
            continue
        local = dt.datetime.fromisoformat(r["release_date"] + "T" + r["time_et"]).replace(tzinfo=ZoneInfo("America/New_York"))
        prior = payrolls.get(previous(month), {})
        out.append(E("us.nonfarm_payrolls", local.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "US", "Nonfarm Payrolls", 3,
                     "traderinput", "thousand", period=month, actual=float(payrolls[month]["first_print"]),
                     previous=float(prior["first_print"]) if prior else None,
                     revised=float(prior["second_estimate"]) if prior.get("second_estimate") else None))
    prices = {(r["month"], r["printed_in_release_of"]): (r["release_date"], float(r["percent_change"]))
              for r in rows("ppi/data/revisions.csv") if r["measure"] == "fd" and r["percent_change"]}
    for (month, edition), (day, value) in prices.items():
        if month == edition and recent(day):
            prior = previous(month)
            out.append(E("us.producer_price_index", day + "T00:00:00Z", "US", "Producer Price Index", 2, "traderinput", "%",
                         period=month, actual=value, previous=prices.get((prior, prior), (None, None))[1],
                         revised=prices.get((prior, month), (None, None))[1], date_only=True))
    return out


def events(net):
    return _releases(net, dt.date.today())
