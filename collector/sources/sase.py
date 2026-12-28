"""Sarajevo Stock Exchange, value of an index for each trading day of the last 12 months. The service gives no longer history.
Key: BIFX (investment funds), SASX-10 (largest companies), SASX-30, SASX-BBI (Islamic index)"""
import datetime as dt
import json

URL = "https://www.sase.ba/FeedServices/HandlerChart.ashx"
FIELDS = {"BIFX": "value1", "SASX-10": "value2", "SASX-30": "value3", "SASX-BBI": "value4"}


def page(key):
    return "https://www.sase.ba/v1/en-us/"


def _date(text):         # "/Date(1766444400000)/" is midnight in Sarajevo, which is before midnight UTC
    return dt.datetime.fromtimestamp(int(text[6:-2]) / 1000 + 6 * 3600, dt.UTC).date()


def fetch(keys, net):
    rows = json.loads(net.get(URL, data={"type": "22", "symbol": "", "lng": "0", "Months": "12"}))
    return {k: sorted((_date(r["datum"]), float(r[FIELDS[k]])) for r in rows if r[FIELDS[k]]) for k in keys}
