"""CSO Ireland, PxStat tables with quarters. Key: TABLE/CODE/CODE, one code for each dimension except time, in the order of the table,
for example NAQ05/NAQ05S02/0165"""
import json

from ..net import each
from ..periods import parse

URL = "https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/{}/JSON-stat/2.0/en"


def page(key):
    return f"https://data.cso.ie/table/{key.split('/')[0]}"


def fetch(keys, net):
    def one(k):
        table, *codes = k.split("/")
        js = json.loads(net.get(URL.format(table)))
        start, step = 0, 1
        for d, size in zip(reversed(js["id"]), reversed(js["size"])):
            c = js["dimension"][d]["category"]
            if d.startswith("TLIST"):
                times, width = [c["label"][t] for t in c["index"]], step
            else:
                start += c["index"].index(codes.pop()) * step
            step *= size
        values = js["value"][start::width]
        return sorted((parse(t), float(v)) for t, v in zip(times, values) if v is not None)
    return each(keys, one, 4)
