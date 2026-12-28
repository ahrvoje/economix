"""Thailand, Trade Policy and Strategy Office, open API of the price indices. Key: KIND/BASE/TYPE/CODE with the base year in the Thai calendar
(2566 = 2023): Cpig/2566/TG/00000 consumer prices, /93000 core, /10000 food, /92000 energy; Ppi/2564/CPA/0000 producer prices.
The codes are in https://index-api.tpso.go.th/OpenApi/Cpig/Month/MasterData"""
import datetime as dt
import json
from collections import defaultdict

from ..net import each

URL = "https://index-api.tpso.go.th/OpenApi/{}/Month"
YEARS = 10


def page(key):
    return "https://index.tpso.go.th/"


def fetch(keys, net):
    codes = defaultdict(set)
    for k in keys:
        *group, code = k.split("/")
        codes[tuple(group)].add(code)
    asked = [(g, y) for g in codes for y in range(dt.date.today().year - YEARS, dt.date.today().year + 1)]

    def one(ask):
        (kind, base, area), year = ask
        body = {"yearBase": int(base), "year": year + 543, "type": area, "commodities": sorted(codes[ask[0]])}
        return json.loads(net.get(URL.format(kind), json=body))
    out = defaultdict(list)
    for (g, year), rows in each(asked, one, 4).items():
        if isinstance(rows, Exception):
            raise rows
        for r in rows:
            out["/".join([*g, r["commodityCode"]])].append((dt.date(year, r["month"], 1), float(r["index"])))
    return {k: sorted(out[k]) if k in out else LookupError("no data for this key") for k in keys}
