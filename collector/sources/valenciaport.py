"""Port of Valencia, monthly export container freight indices. Key: the market in the chart URL."""
import datetime as dt
import json

from ..net import each


def page(key):
    return f"https://www.valenciaport.com/datos/indices/vcfi-{key}-ajax/"


def _history(text):
    for block in text.split("render_data:")[1:]:
        chart = json.JSONDecoder().raw_decode(block.lstrip())[0]["options"]
        series = chart["series"][0]
        if "VCFI" in series["name"]:
            return [(dt.datetime.strptime(p, "%m/%Y").date(), float(v))
                    for p, v in zip(chart["xAxis"]["categories"], series["data"], strict=True) if v is not None]
    raise LookupError("no VCFI chart")


def fetch(keys, net):
    return each(keys, lambda k: _history(net.text(page(k))))
