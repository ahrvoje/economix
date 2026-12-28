"""Share prices of the exchange gettex (Munich), from the archive of trades that Sparcero keeps. Exchanges must publish each trade free of charge
after 15 minutes (MiFIR, article 13). One file for each day from 2025-10-06, 1 to 5 MB, ready after midnight UTC. No key.

Key: ISIN/xetra   last trade until 17:35 in Frankfurt, when Xetra closes
     ISIN/ny      last trade until 16:00 in New York, when the exchanges there close

A file never changes. So the few prices that we need stay in a file in the temporary folder of the PC: the first run loads about 150 files
(400 MB, one minute), later runs load one or two. If that file is lost, the next run makes it again."""
import datetime as dt
import gzip
import io
import json
import re
import tempfile
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from ..net import each

ROOT = "https://fileservice.sparcero.com/postTrade/gettex/"
STORE = Path(tempfile.gettempdir()) / "economix_gettex.json"
CLOSE = {"xetra": (dt.time(17, 35), ZoneInfo("Europe/Berlin")), "ny": (dt.time(16), ZoneInfo("America/New_York"))}
SPARE = 12                     # seconds that must be left in the run for the other work
# Published prices are not adjusted for splits. ISIN: (first day of the new shares, new shares for one old share, old ISIN if it was different).
# Each line comes from a notice of the company.
CHANGES = {
    "US64110L1061": (dt.date(2025, 11, 17), 10),                       # Netflix
    "GB00BVZK7T90": (dt.date(2025, 12, 9), 8 / 9, "GB00B10RZP78"),     # Unilever
    "US81762P1021": (dt.date(2025, 12, 18), 5),                        # ServiceNow
    "JP3436100006": (dt.date(2025, 12, 29), 4),                        # SoftBank Group
    "CH1499059983": (dt.date(2026, 3, 17), 1, "CH0012032048"),         # Roche
    "US09857L1089": (dt.date(2026, 4, 6), 25),                         # Booking
    "US4824801009": (dt.date(2026, 6, 12), 10),                        # KLA
    "US30233Q1085": (dt.date(2026, 7, 1), 1, "US30231G1022"),          # ExxonMobil
    "US22788C1053": (dt.date(2026, 7, 2), 4),                          # CrowdStrike
    "JP3236330001": (dt.date(2026, 9, 29), 3),                         # Kioxia
    "JP3571400005": (dt.date(2026, 9, 29), 5),                         # Tokyo Electron
    "US29082A1079": (dt.date(2026, 11, 16), 4),                        # Embraer
    "US80004C2008": (dt.date(2026, 11, 20), 8),                        # Sandisk
}


def page(key):
    return f"https://www.gettex.de/aktie/{key.split('/')[0]}/"


def closes(archive, day, isins):
    """{ISIN: [price at the close of Xetra, price at the close in New York]} from the trades of one day."""
    ends = [dt.datetime.combine(day, t, zone).timestamp() for t, zone in CLOSE.values()]
    best = {}
    for line in io.BytesIO(gzip.decompress(archive)):     # a tar of text files with one trade in each line, and file names between them
        at = line.find(b'"isin":"') + 8
        if line[at:at + 12] not in isins:
            continue
        x = json.loads(line[line.index(b"{"):])
        when = float(x["tradingDateTime"])
        for i, end in enumerate(ends):
            if x["currency"] == "EUR" and best.get((x["isin"], i), (0,))[0] <= when <= end:
                best[x["isin"], i] = when, float(x["price"])
    return {k: [best[k, i][1] if (k, i) in best else None for i in range(len(ends))] for k in {k for k, _ in best}}


def needed(days):
    """The last 100 trading days, and the last day of each week and each month before them."""
    ends = {**{d.isocalendar()[:2]: d for d in days}, **{(d.year, d.month, 0): d for d in days}}
    return set(days[-100:]) | set(ends.values())


def history(isins, net):
    """{date: {ISIN: prices}} from the store, after the missing days are loaded, the newest first."""
    try:
        store = json.loads(STORE.read_text())
    except (OSError, ValueError):
        store = {"isins": [], "days": {}}
    if not isins <= set(store["isins"]):                  # a new company: its past is not in the store
        store = {"isins": sorted(isins | set(store["isins"])), "days": {}}
    wanted = {i.encode() for i in store["isins"]}
    days = sorted({dt.date.fromisoformat(d) for d in re.findall(r"gettex-([\d-]{10})\.tar\.gz", net.text(ROOT + "SHA256SUMS"))})

    def load(day):
        if net.deadline - time.monotonic() > SPARE:       # without enough time the next run continues here
            store["days"][day.isoformat()] = closes(net.get(f"{ROOT}gettex-{day}.tar.gz"), day, wanted)
    missing = [d for d in sorted(needed(days), reverse=True) if d.isoformat() not in store["days"]]
    failed = [e for e in each(missing, load, 4).values() if e]
    if len(failed) < len(missing):
        new = STORE.with_suffix(".new")
        new.write_text(json.dumps(store))
        new.replace(STORE)
    if not store["days"]:
        raise failed[0] if failed else TimeoutError("no time for a first file")
    return {dt.date.fromisoformat(d): v for d, v in sorted(store["days"].items())}


def fetch(keys, net):
    old = {isin: c[2] for isin, c in CHANGES.items() if len(c) > 2}
    isins = {k.split("/")[0] for k in keys}
    days = history(isins | {old[i] for i in isins if i in old}, net)

    def one(key):
        isin, close = key.split("/")
        first, ratio = CHANGES.get(isin, (dt.date.min, 1))[:2]
        i, out = list(CLOSE).index(close), []
        for day, prices in days.items():
            price = prices.get(old.get(isin, isin) if day < first else isin, [None, None])[i]
            if price:
                out.append((day, price / ratio if day < first else price))
        for (_, a), (day, b) in zip(out, out[1:]):
            if not 0.5 < b / a < 2:                       # better no price than a wrong crash
                raise ValueError(f"{a} to {b} on {day}: a share split? Add it to CHANGES in sparcero.py")
        if not out:
            raise LookupError("no trades")
        return out
    return each(keys, one, 1)
