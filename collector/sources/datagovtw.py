"""Taiwan, open data platform. Key: DATASET/NAME, or DATASET/FILE.csv/NAME for a zip file, with the Chinese name of the item or column.
Statistics office: 6019 consumer prices, 8237 core and energy, 148439 producer prices, 6689 GDP seasonally adjusted.
Customs: 8378 trade. Central bank: 10823 balance of payments, 6024 money.
Development council: 6099 business indicators, 6100 purchasing managers' index. The address of a file can change, so the platform gives it."""
import csv
import datetime as dt
import io
import json
import re
import zipfile
from collections import defaultdict

from ..net import each
from ..periods import parse

META = "https://data.gov.tw/api/v2/rest/dataset/{}"
OBS = re.compile(r"<Item>(.*?)</Item><TIME_PERIOD>(.*?)</TIME_PERIOD><FREQ>.</FREQ><TYPE>原始值</TYPE>\s*<Item_VALUE>(.*?)</Item_VALUE>")


def page(key):
    return "https://data.gov.tw/en/datasets/" + key.split("/")[0]


def _day(text):
    """115年 11月, 202611, 2026M11 or 2026Q3. Other texts are totals of a year."""
    if m := re.fullmatch(r"(\d+)年\s*(\d+)月", text):
        return dt.date(int(m[1]) + 1911, int(m[2]), 1)
    if re.fullmatch(r"\d{6}", text):
        return parse(text[:4] + "-" + text[4:])
    return parse(text) if re.fullmatch(r"\d{4}[MQ]\d+", text) else None


def _split(key):
    return re.fullmatch(r"(\d+)/(?:([^/]+\.csv)/)?(.+)", key).groups()


def fetch(keys, net):
    def one(part):
        dataset, member = part
        data = net.get(json.loads(net.get(META.format(dataset)))["result"]["distribution"][0]["resourceDownloadUrl"])
        if member:
            data = zipfile.ZipFile(io.BytesIO(data)).read(member)
        text, found = data.decode("utf-8-sig"), defaultdict(list)
        if text.startswith("<?xml"):
            cells = OBS.findall(text)
        else:
            head, *rows = [r for r in csv.reader(io.StringIO(text)) if len(r) > 1]
            cells = ((name, r[0], v) for r in rows for name, v in zip(head[1:], r[1:]))
        for name, period, v in cells:
            if (d := _day(period)) and re.fullmatch(r"-?[\d.]+", v):
                found[name].append((d, float(v)))
        return found
    tables = each({_split(k)[:2] for k in keys}, one, 4)
    out = {}
    for k in keys:
        *part, name = _split(k)
        got = tables[tuple(part)]
        out[k] = got if isinstance(got, Exception) else sorted(got[name]) if name in got else LookupError("no data for this key")
    return out
