"""Atlanta Fed Market Probability Tracker: the distribution of the average SOFR in coming 3-month windows, from options on SOFR futures.
Key: statistic/window, for example Rate: mean/path, Rate: 25th percentile/path, Rate: mean/4, Prob: hike/1.
path is the newest estimate for all windows; its date is the middle of the window. A number is the history of the 1st, 2nd ...
window of each day. Rates are in %: the file has basis points. Prob: hike and Prob: cut are the probabilities, in %, of an
average SOFR above and below the target range of that day."""
import datetime as dt
import html
import io
import re
import zipfile
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/data/market-probability-tracker/mpt_histdata.xlsx"
ROW = re.compile(r"<row [^>]*>" + r"<c [^>]*><v>(\d+)</v></c>" * 5 + "</row>")     # openpyxl needs too much time for 300,000 rows


def page(key):
    return "https://www.atlantafed.org/research-and-data/data/market-probability-tracker"


def _data(net):
    """{statistic: {day: [(first day of the window, value), ...]}}"""
    with zipfile.ZipFile(io.BytesIO(net.get(URL))) as z:
        text = [html.unescape(re.sub("<[^>]+>", "", s)) for s in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
        rows = ROW.findall(z.read("xl/worksheets/sheet3.xml").decode())[1:]
    out = defaultdict(lambda: defaultdict(list))
    for day, start, _, field, value in rows:
        out[text[int(field)]][text[int(day)]].append((dt.date(1899, 12, 30) + dt.timedelta(int(start)), float(text[int(value)])))
    return out


def fetch(keys, net):
    data = _data(net)

    def one(k):
        field, window = k.split("/")
        days, unit = data[field], 100 if field.startswith("Rate") else 1
        if window == "path":
            return [(d + dt.timedelta(45), v / unit) for d, v in sorted(days[max(days)])]
        return [(parse(d), sorted(w)[int(window) - 1][1] / unit) for d, w in sorted(days.items()) if len(w) >= int(window)]
    return each(keys, one)


def vintages(keys, net):
    data = _data(net)
    return {k: parse(max(data[k.split("/")[0]])) for k in keys if k.endswith("/path")}
