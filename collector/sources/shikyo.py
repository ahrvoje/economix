"""Shikyo-Kenkyusha, recent Baltic Exchange dry freight closes. Keys BDI, BCI, BPI and BSI."""
import datetime as dt
import re

RECENT_ONLY = True
URL = "https://shikyo.biz/baltic_dry_index.htm"


def page(key):
    return URL


def fetch(keys, net):
    out = {k: [] for k in keys}
    for row in re.findall(r"<p>(.*?)</p>", net.text(URL), re.S):
        date = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日（", row)
        if date and "Baltic Dry Index" in row:
            day = dt.date(*map(int, date.groups()))
            for key, price in re.findall(r"\b(B[DCPS]I)\s+([\d,]+)\s*\(", row):
                if key in out:
                    out[key].append((day, int(price.replace(",", ""))))
    return {k: sorted(v) or LookupError(f"no {k} close") for k, v in out.items()}
