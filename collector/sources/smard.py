"""SMARD, electricity market data of the German regulator (Bundesnetzagentur). Key: number of the filter in the address of a chart,
with daily values. Prices for the next day, EUR/MWh: 4169 Germany, 4170 Austria, 254 France, 255 Italy North, 256 Netherlands,
257 Poland, 259 Switzerland, 260 Slovenia, 261 Czechia, 262 Hungary, 4996 Belgium.
Germany, MWh for each day: 410 use, 4359 residual load (use without wind and solar power). A day is a local day."""
import datetime as dt
import json
from zoneinfo import ZoneInfo

from ..net import each

URL = "https://www.smard.de/app/chart_data/{0}/DE/"


def page(key):
    return "https://www.smard.de/en/marktdaten"


def _date(ms):
    return dt.datetime.fromtimestamp(ms / 1000, ZoneInfo("Europe/Berlin")).date()


def fetch(keys, net):
    starts = each(keys, lambda k: json.loads(net.get(URL.format(k) + "index_day.json"))["timestamps"])
    parts = [(k, t) for k, v in starts.items() if not isinstance(v, Exception) for t in v]      # one file for each year
    files = each(parts, lambda x: json.loads(net.get(URL.format(x[0]) + f"{x[0]}_DE_day_{x[1]}.json"))["series"])
    out = {k: v if isinstance(v, Exception) else [] for k, v in starts.items()}
    for (k, _), v in files.items():
        if isinstance(v, Exception) or isinstance(out[k], Exception):
            out[k] = v if isinstance(v, Exception) else out[k]
        else:
            out[k] += [(_date(ms), float(x)) for ms, x in v if x is not None]
    return {k: v if isinstance(v, Exception) else sorted(v) for k, v in out.items()}
