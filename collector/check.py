"""Test one catalogue module with real requests, without writing data.

  py -m collector.check us                    all series of collector/catalogue/us.py
  py -m collector.check us --only us.cpi      only IDs that start with this text
  py -m collector.check --events forexfactory events and headlines of one source
"""
import argparse
import datetime as dt
import importlib
import os
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, wait

from . import periods, registry
from .net import Net
from .sources import source

LIMIT = 58                                                      # seconds for one check
LATE = {"1d": 10, "1w": 21, "1m": 100, "1q": 220, "1y": 800}    # days after which the last point is suspicious


def fetch_all(refs, net, history=()):
    """Fetch refs ('source:key') from all sources in parallel -> {ref: points or Exception}, {source: seconds}.
    A source that is not ready soon after the deadline counts as failed. It cannot hold the run."""
    by = defaultdict(set)
    for r in refs:
        s, k = r.split(":", 1)
        by[s].add(k)

    def one(s):
        t = time.monotonic()
        try:
            adapter = source(s)
            fetch = getattr(adapter, "fetch_history", adapter.fetch) if s in history else adapter.fetch
            got = fetch(sorted(by[s]), net)
        except Exception as e:      # an adapter must not stop the other sources
            got = dict.fromkeys(by[s], e)
        return s, got, time.monotonic() - t
    out, times = {r: TimeoutError("the source was not ready in time") for r in refs}, {}
    ex = ThreadPoolExecutor(14)     # adapters also issue parallel requests
    jobs = [ex.submit(one, s) for s in sorted(by, key=lambda s: (-len(by[s]), s))]
    for job in wait(jobs, max(0, net.deadline - time.monotonic()) + 30).done:
        s, got, times[s] = job.result()
        for k in by[s]:
            out[f"{s}:{k}"] = got.get(k, LookupError("the adapter returned nothing for this key"))
    ex.shutdown(wait=False, cancel_futures=True)
    return out, times


def compare(series, first, second):
    """Compare the last period both sources publish. Dates within a period can differ."""
    a, b = ({periods.label(series.freq, d): v for d, v in points} for points in (first, second))
    period = max(a.keys() & b.keys(), default=None)
    if period is None:
        return None
    x, y = a[period], b[period]
    return period, x, y, abs(x - y) <= series.tol * max(abs(x), abs(y), 1e-9)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("module", nargs="?")
    a.add_argument("--only", default="")
    a.add_argument("--events")
    a = a.parse_args()
    timer = threading.Timer(LIMIT, lambda: (print("TIME LIMIT: use --only to test a part", flush=True), os._exit(2)))
    timer.daemon = True
    timer.start()
    net, today = Net(LIMIT - 5), dt.date.today()
    if a.events:
        registry.in_use([a.events])
        for kind in ("events", "news"):
            for x in getattr(source(a.events), kind, lambda _: [])(net):
                print(x)
        sys.stdout.flush()
        os._exit(0)
    mod = importlib.import_module(f"collector.catalogue.{a.module}")
    series = [s for s in mod.SERIES if s.id.startswith(a.only)]
    fc = [f for f in getattr(mod, "FORECASTS", []) if f.id.startswith(a.only) or f.series.startswith(a.only)]
    refs = {r for s in series for r in s.refs} | {f.ref for f in fc}
    registry.in_use({r.split(":")[0] for r in refs})
    got, times = fetch_all(refs, net)
    bad = late = differ = 0
    for s in series:
        first = None
        for r in s.refs:
            p = got[r]
            if not isinstance(p, Exception):
                p = [x for x in p if x[0] <= today]
            if isinstance(p, Exception) or not p:
                bad += 1
                print(f"FAIL   {s.id:34} {r}  {p!r}"[:230])
                continue
            if first is None:
                first = p
                old = (today - p[-1][0]).days > LATE[s.freq]
                late += old
                flag = "OLD" if old else "ok" if r == s.refs[0] else "backup"
                print(f"{flag:6} {s.id:34} n={len(p):<6} {p[0][0]} .. {p[-1][0]}  last={p[-1][1]:<12} {s.unit} | {s.name} | {r}")
                continue
            both = compare(s, first, p)
            if not both:
                print(f"  NO COMMON PERIOD with {r}: last={p[-1]}")
                differ += 1
                continue
            period, x, y, agrees = both
            differ += not agrees
            print(f"  {'agrees ' if agrees else 'DIFFERS'} {r}  {period}: {x} / {y}")
    for f in fc:
        p = got[f.ref]
        print(f"FAIL   {f.id}  {f.ref} {p!r}"[:230] if isinstance(p, Exception) else f"fcst   {f.id:34} {f.basis} {f.scale} ... {[(str(d), v) for d, v in p[-3:]]}")
        bad += isinstance(p, Exception)
    print(f"\n{len(series)} series, {len(fc)} forecasts: {bad} failed, {late} old, {differ} differ. {net.count} requests. "
          + ", ".join(f"{s} {t:.0f}s" for s, t in sorted(times.items(), key=lambda x: -x[1])))
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
