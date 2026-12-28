"""ECB website, monthly holdings of the purchase programmes. Key: FILE/COLUMN, columns start at 0, for example PEPP_breakdown_history/18"""
import csv
import datetime as dt
import io
import time

URL = "https://www.ecb.europa.eu/mopo/pdf/{}.csv"
MONTHS = "January February March April May June July August September October November December".split()


def page(key):
    return f"https://www.ecb.europa.eu/mopo/implement/{key[:4].strip('_').lower()}/html/index.en.html"


def fetch(keys, net):
    out = {}
    for i, name in enumerate(sorted({k.split("/")[0] for k in keys})):
        time.sleep(5 if i else 0)      # robots.txt asks for 5 seconds between requests
        mine = [k for k in keys if k.startswith(name + "/")]
        try:
            rows = list(csv.reader(io.StringIO(net.text(URL.format(name)))))
        except Exception as e:
            out.update(dict.fromkeys(mine, e))
            continue
        for k in mine:
            col, year, pts = int(k.split("/")[1]), 0, []
            for r in rows:
                year = int(r[0]) if r and r[0].isdigit() else year      # the year is only in the first row of a year
                if len(r) > col and r[1] in MONTHS:
                    pts.append((dt.date(year, MONTHS.index(r[1]) + 1, 1), float(r[col])))
            out[k] = pts or LookupError("no values")
    return out
