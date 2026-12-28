"""Swiss National Bank, conditional inflation forecast of the newest monetary policy assessment. Key: quarter or year
(consumer prices, change on the year before in %; the forecast assumes that the policy rate stays as it is)."""
import csv
import datetime as dt
import io

from ..net import each
from ..periods import parse

URL = "https://data.snb.ch/api/cube/{}/data/csv/en"
CUBES = {"quarter": "snbiprogq", "year": "snbiproga"}


def page(key):
    return f"https://data.snb.ch/en/topics/snb/cube/{CUBES[key]}"


def fetch(keys, net):
    def one(k):
        rows = [r for r in csv.reader(io.StringIO(net.text(URL.format(CUBES[k]))), delimiter=";") if len(r) == 4 and r[2] == "P" and r[3]]      # P: forecast
        new = max({r[1] for r in rows}, key=lambda c: (c[1:5], "MJSD".index(c[0])))      # for example D2026POFFP: assessment of December 2026
        return sorted((parse(r[0]), float(r[3])) for r in rows if r[1] == new)
    return each(keys, one)


def vintages(keys, net):
    """The second line of the file: "PublishingDate";"2026-12-16 15:00\""""
    return {k: parse(net.text(URL.format(CUBES[k])).splitlines()[1].split('"')[3]) for k in keys}
