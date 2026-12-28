"""ENTSOG Transparency Platform, gas flows measured by the network operators, kWh for each gas day (06:00 to 06:00), last two years.
Key: OPERATOR/DIRECTION/SYSTEM, for example HR-TSO-0001/entry/LNG Terminals. In Croatia the systems are LNG Terminals, Production,
Storage, Final Consumers, TransmissionHU--------- and TransmissionSI---------; entry is into the network, exit is out of it."""
import datetime as dt
import json

from ..net import each
from ..periods import DAY, parse

URL = ("https://transparency.entsog.eu/api/v1/aggregatedData.json?from={}&to={}&countryKey={}"
       "&indicator=Physical%20Flow&periodType=day&timezone=CET&limit=-1")
PART = DAY * 184                    # a longer range in one request runs into a time limit


def page(key):
    return "https://transparency.entsog.eu/#/map"


def fetch(keys, net):
    today, now = dt.date.today(), dt.datetime.now(dt.UTC)
    ranges = [(country, today - PART * (n + 1) + DAY, today - PART * n) for country in {k[:2] for k in keys} for n in range(4)]
    parts = each(ranges, lambda x: json.loads(net.get(URL.format(x[1], x[2], x[0])))["aggregatedData"], 4)
    found = {}
    for rows in parts.values():
        if isinstance(rows, Exception):         # a missing half year would look like a stop of the flow
            raise rows
        for r in rows:
            if dt.datetime.fromisoformat(r["periodTo"]) <= now and isinstance(r["value"], (int, float)):
                found.setdefault(f"{r['operatorKey']}/{r['directionKey']}/{r['adjacentSystemsKey']}", {})[parse(r["periodFrom"])] = float(r["value"])
    return {k: sorted(found[k].items()) if k in found else LookupError("no data for this key") for k in keys}
