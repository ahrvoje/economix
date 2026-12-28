"""Bank for International Settlements, official bulk files. Key: DATASET/SERIES, for example WS_CBPOL/D.US"""
import csv
import io
import re
import zipfile
from collections import defaultdict

from ..net import each
from ..periods import parse

URL = "https://data.bis.org/static/bulk/{}_csv_flat.zip"


def page(key):
    data, k = key.split("/")
    return f"https://data.bis.org/topics/{data.removeprefix('WS_')}/BIS,{data},1.0/{k}"


def fetch(keys, net):
    wanted = defaultdict(set)
    for k in keys:
        wanted[k.split("/")[0]].add(k.split("/")[1])

    def one(data):
        found = defaultdict(list)
        with zipfile.ZipFile(io.BytesIO(net.get(URL.format(data)))) as z, z.open(z.namelist()[0]) as f:
            text = io.TextIOWrapper(f, "utf-8", newline="")
            head = next(csv.reader([text.readline()]))
            t, v = (next(i for i, h in enumerate(head) if h.startswith(x)) for x in ("TIME_PERIOD", "OBS_VALUE"))
            # The files are large. Only lines that contain a wanted reference area are parsed.
            area = next(i for i, h in enumerate(head) if h.startswith("REF_AREA") or h.startswith("BORROWERS_CTY")) - 3
            hit = re.compile("|".join(sorted({f",{re.escape(k.split('.')[area])}: " for k in wanted[data]}))).search
            for row in csv.reader(line for line in text if hit(line)):
                key = ".".join(c.split(":")[0] for c in row[3:t])
                if key in wanted[data] and row[v] not in ("", "NaN"):
                    found[key].append((parse(row[t]), float(row[v])))
        return found
    out = {}
    for data, found in each(wanted, one, 3).items():
        for k in wanted[data]:
            out[f"{data}/{k}"] = found if isinstance(found, Exception) else sorted(found[k]) if found.get(k) else LookupError("no data for this key")
    return out
