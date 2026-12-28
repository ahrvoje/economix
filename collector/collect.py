"""One update: fetch all series, check them, and write one snapshot.

  py -m collector.collect                 writes to data/
  py -m collector.collect --out folder    writes to another folder (for tests)
"""
import argparse
import datetime as dt
import math
import os
import sys
import threading
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from . import periods, registry, snapshot
from .catalogue import load
from .check import compare, fetch_all
from .geo import GEO
from .model import Vintage
from .net import Net, each
from .sources import NAMES, source

LIMIT = 600                                   # seconds for the complete run
REST = 60                                     # of these: to finish the last requests, and to check and write the snapshot
KEEP = dt.timedelta(days=60)                  # past events stay this long
ROOT = Path(__file__).parent.parent


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def short(v):
    """Seven significant digits: more than any source is exact to, and small files."""
    v = float(f"{v:.7g}")
    return int(v) if v.is_integer() else v


def good(points, today, recent_only=False):
    """The usable points of a fetch: finite, sorted, one for each date, not in the future."""
    if isinstance(points, Exception):
        raise points
    clean = {d: float(v) for d, v in points if d <= today and math.isfinite(v)}
    if not clean:
        raise ValueError("no usable points")
    if len(clean) < 2 and not recent_only:
        raise ValueError("fewer than two usable points")
    return sorted(clean.items())


def plausible(points):
    """Reject a jump far beyond all past moves."""
    v = [x for _, x in points]
    if len(v) > 30 and min(v) > 0:
        moves = [abs(math.log(b / a)) for a, b in zip(v, v[1:])]
        if moves[-1] > math.log(3) and moves[-1] > 3 * max(moves[:-1]):
            raise ValueError(f"implausible jump from {v[-2]} to {v[-1]}")
    return points


def realign(values, old_axis, new_axis, fresh=()):
    """Keep earlier observations by period. The publisher's new values take precedence."""
    by = dict(zip(old_axis[-len(values):], values))
    by.update((d, v) for d, v in zip(new_axis[-len(fresh):], fresh) if v is not None)
    out = [by.get(name) for name in new_axis]
    while out and out[0] is None:
        out.pop(0)
    return out


def vintages(got, refs, net, today):
    """The publication and observation cutoff of each forecast. Without a date use the day of collection.
    A source that has such dates but cannot give them now fails for these refs: values and estimates could not be told apart."""
    out = dict.fromkeys(refs, Vintage(today, today))
    for i in {r.split(":")[0] for r in refs}:
        if hasattr(source(i), "vintages"):
            keys = sorted(r.split(":", 1)[1] for r in refs if r.startswith(i + ":"))
            try:
                dates = source(i).vintages(keys, net)
                for k in keys:
                    d = dates.get(k) or LookupError("missing forecast publication date")
                    if isinstance(d, Exception):
                        got[f"{i}:{k}"] = d
                    else:
                        out[f"{i}:{k}"] = d if isinstance(d, Vintage) else Vintage(d, d)
            except Exception as e:           # one source must not stop the others
                got.update({f"{i}:{k}": e for k in keys})
    return out


def one_series(s, got, vintages, old, old_axes, axes, today, now):
    """The snapshot record of one series, or None if there is no data now and before."""
    usable, errors = {}, []
    for ref in s.refs:
        try:
            p = got[ref]
            if not isinstance(p, Exception) and vintages.get(ref):       # the later periods are forecasts
                p = [x for x in p if periods.end_of(s.freq, x[0]) <= vintages[ref].through]
            recent = getattr(source(ref.split(":")[0]), "RECENT_ONLY", False)
            usable[ref] = plausible(good(p, today, recent))
        except Exception as e:           # any error makes this source unusable for this series only
            errors.append(f"{ref.split(':')[0]}: {e}")
    base = {"name": s.name, "unit": s.unit, "freq": s.freq, "agg": s.agg, "topic": s.topic, "geo": s.geo}
    base.update({k: v for k, v in (("adj", s.adj), ("note", s.note)) if v})
    # Compare slower sources at the latest common period. Only the chosen source can replace the last value.
    ref = max(usable, key=lambda r: periods.label(s.freq, usable[r][-1][0]), default=None)
    if ref and old and periods.label(s.freq, usable[ref][-1][0]) < periods.label(s.freq, periods.parse(old["last"][0])):
        if not errors:
            errors.append(f"{ref.split(':')[0]}: ends at {usable[ref][-1][0]}, but the last snapshot already has {old['last'][0]}")
        ref = None
    if not ref:
        if not old:
            return None, errors
        pts = {k: realign(v, old_axes[k], axes[k]) for k, v in old["points"].items()}
        return {**old, **base, "status": "stale", "error": "; ".join(errors)[:200], "points": {k: v for k, v in pts.items() if v}}, errors
    points = usable.pop(ref)
    src, key = ref.split(":", 1)
    rec = {**base, "source": src, "page": source(src).page(key), "retrieved": iso(now), "status": "ok" if ref == s.refs[0] else "backup",
           "last": [points[-1][0].isoformat(), short(points[-1][1])],
           "points": {k: [None if v is None else short(v) for v in vs] for k, vs in periods.resample(points, s.freq, s.agg, axes).items()}}
    if old and old["source"] == src and getattr(source(src), "RECENT_ONLY", False):
        for scale, values in old["points"].items():
            merged = realign(values, old_axes[scale], axes[scale], rec["points"].get(scale, []))
            if merged:
                rec["points"][scale] = merged
    if errors:
        rec["error"] = "; ".join(errors)[:200]
    for other, q in usable.items():
        if both := compare(s, points, q):
            period, x, y, agrees = both
            rec["check"] = {"source": other.split(":")[0], "period": period, "ours": short(x), "theirs": short(y), "agrees": agrees}
            if not agrees:
                break
    return rec, errors


def previous(folder):
    """Keep the most recent readable update as the fallback for failed feeds."""
    empty = {"series": {}, "axes": {}, "events": [], "forecasts": {}, "news": []}
    for name in reversed(snapshot.names(folder)):
        try:
            old = snapshot.read(folder, name)
            if not isinstance(old, dict) or not old.get("series") or not old.get("axes"):
                raise ValueError("missing series or time axes")
            return {**empty, **old}
        except (ValueError, FileNotFoundError) as e:
            print(f"Skipping {name}: {e}")
    return empty


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=str(ROOT / "data"))
    out = a.parse_args().out
    timer = threading.Timer(LIMIT, lambda: (print("TIME LIMIT: no snapshot written", flush=True), os._exit(2)))
    timer.daemon = True
    timer.start()
    start = time.monotonic()
    series, forecasts, patterns = load()
    refs = {r for s in series.values() for r in s.refs} | {f.ref for f in forecasts.values()}
    table = {i: r for i, r in registry.sources().items() if i in NAMES and r["Status"] in ("active", "failed")}
    registry.in_use({r.split(":")[0] for r in refs})
    old = previous(out)
    net = Net(LIMIT - REST)

    # Sources with short daily downloads can supply the two-year history once. Later runs merge by period.
    covered = {s["source"] for s in old["series"].values() if len(s["points"].get("1m", ())) >= 25}
    got, seconds = fetch_all(refs, net, history=table.keys() - covered)
    records, report = {}, {i: {"name": r["Name"].split("](")[0].lstrip("["), "ok": 0, "failed": 0} for i, r in table.items()}
    zone = ZoneInfo("Europe/Zagreb")
    made = vintages(got, {f.ref for f in forecasts.values()}, net, dt.datetime.now(zone).date())
    events, news = calendar(table, net, patterns, old, dt.datetime.now(dt.UTC), report, series)
    now = dt.datetime.now(dt.UTC).replace(microsecond=0)
    today = now.astimezone(zone).date()
    axes = periods.axes(today)
    for s in series.values():
        rec, errors = one_series(s, got, made, old["series"].get(s.id), old["axes"], axes, today, now)
        if rec:
            records[s.id] = rec
        for e in errors:
            report[e.split(":")[0]].setdefault("error", f"{s.id}: {e}"[:200])
    for ref, p in got.items():
        report[ref.split(":")[0]]["failed" if isinstance(p, Exception) else "ok"] += 1

    fc = {}
    for f in forecasts.values():
        p = got[f.ref]
        if isinstance(p, Exception):
            report[f.ref.split(":")[0]].setdefault("error", f"{f.id}: {p}"[:200])
            if f.id in old["forecasts"]:
                fc[f.id] = old["forecasts"][f.id]
            continue
        vintage = made[f.ref]
        pts = [[periods.label(f.scale, d), short(v)] for d, v in p if periods.end_of(f.scale, d) > vintage.through and math.isfinite(v)]
        if pts:
            fc[f.id] = {"series": f.series, "basis": f.basis, "scale": f.scale, "method": f.method, "author": f.author, "source": f.ref.split(":")[0], "made": vintage.made.isoformat(), "points": pts}

    for i, t in seconds.items():
        report[i]["seconds"] = round(t, 1)
    used = {r["geo"] for r in records.values()} | {e["geo"] for e in events}
    snap = {"format": snapshot.FORMAT, "time": iso(now), "axes": axes, "sources": report,
            "geo": {g: {"name": GEO[g].name, "regions": list(GEO[g].regions)} for g in sorted(used) if g in GEO},
            "series": records, "forecasts": fc, "events": events, "news": news}
    validate(snap, old)
    path = snapshot.write(out, snap)
    stale = [i for i, r in records.items() if r["status"] == "stale"]
    conflict = [i for i, r in records.items() if not r.get("check", {}).get("agrees", True)]
    print(f"{path.name}: {path.stat().st_size / 1e6:.2f} MB, {len(records)} of {len(series)} series ({len(stale)} stale, "
          f"{sum(r['status'] == 'backup' for r in records.values())} from a backup source, {len(conflict)} in conflict), "
          f"{len(fc)} forecasts, {len(events)} events, {len(news)} headlines, {net.count} requests, {time.monotonic() - start:.0f} s")
    for i, r in sorted(report.items(), key=lambda x: -x[1]["failed"]):
        if r["failed"] or "error" in r:
            print(f"  {i:16} {r['ok']} ok, {r['failed']} failed  {r.get('error', '')}")
    if conflict:
        print("  conflict:", ", ".join(conflict[:40]))
    sys.stdout.flush()
    os._exit(0)


def calendar(table, net, patterns, old, now, report, series):
    """Events and headlines of all sources that have them. Known values of past events are kept."""
    import re
    from dataclasses import asdict
    found = each([(i, k) for i in table for k in ("events", "news") if hasattr(source(i), k)], lambda x: getattr(source(x[0]), x[1])(net))
    events, news = {}, []

    def merge(d):
        m = next((m for m in patterns if m.geo == d["geo"] and re.search(m.pattern, d["name"])), None)
        if m:
            d.update(id=m.id, series=m.series, basis=m.basis)
        # A holiday can move a weekly release away from its scheduled day.
        item = series.get(d.get("series"))
        day = d["time"][:10]
        key = d["id"], periods.label("1w", periods.parse(day)) if item and item.freq == "1w" else day
        prior = events.get(key, {})
        for field in ("consensus", "actual"):
            if d.get(field) is not None:
                d.setdefault(field + "_source", d["source"])
        if prior and not prior.get("date_only") and (d.get("date_only") or
                prior["source"] != d["source"] and d.get("actual") is None and
                (prior.get("actual") is not None or prior["importance"] >= d["importance"])):
            d.update(time=prior["time"], date_only=False, name=prior["name"], source=prior["source"])
        d["importance"] = max(d["importance"], prior.get("importance", 0))
        if d.get("actual") is not None and d.get("previous") is not None and prior.get("previous") is not None and prior.get("unit", "") == d.get("unit", ""):
            if d["previous"] != prior["previous"] and d.get("revised") is None:
                d["revised"] = d["previous"]
                d["revised_source"] = d.get("previous_source")
            d["previous"] = prior["previous"]
            d["previous_source"] = prior.get("previous_source")
        events[key] = {**prior, **{a: b for a, b in d.items() if b not in (None, "")}}

    for e in old["events"]:
        if e["time"] >= iso(now - KEEP):
            merge(e.copy())
    for (i, kind), items in found.items():
        if isinstance(items, Exception):
            report[i]["failed"] += 1
            report[i].setdefault("error", f"{kind}: {items!r}"[:200])
            continue
        report[i]["ok"] += 1
        for x in items:
            d = asdict(x)
            if kind == "news":
                d["adapter"] = i
                news.append(d)
            else:
                for field in ("previous", "revised"):
                    if d.get(field) is not None:
                        d[field + "_source"] = d["source"]
                merge(d)
    news += [n for n in old["news"] if n["time"] >= iso(now - KEEP / 4)]
    seen, unique = set(), []
    for n in sorted(news, key=lambda n: n["time"], reverse=True):
        if n["url"] not in seen:
            seen.add(n["url"])
            unique.append(n)
    return sorted(events.values(), key=lambda e: e["time"]), unique[:200]


def validate(snap, old):
    """The last check before a file is written. A bad snapshot must not become the latest one."""
    n, m = len(snap["series"]), len(old["series"])
    if not n or n < 0.8 * m:
        raise SystemExit(f"only {n} series, the last snapshot has {m}: not written")
    fresh = sum(r["status"] != "stale" for r in snap["series"].values())
    if fresh < 0.3 * n:
        raise SystemExit(f"only {fresh} of {n} series are new: the network probably does not work. Not written")
    for scale in periods.SCALES:
        axis = snap["axes"].get(scale, [])
        if len(axis) != periods.POINTS or axis != sorted(set(axis)):
            raise SystemExit(f"{scale}: missing or unordered periods. Not written")
    for i, r in snap["series"].items():
        allowed = periods.SCALES[periods.SCALES.index(r["freq"]):]
        if not r["points"] or not math.isfinite(r["last"][1]):
            raise SystemExit(f"{i}: bad points. Not written")
        for scale, values in r["points"].items():
            if scale not in allowed or not values or values[0] is None or len(values) > periods.POINTS:
                raise SystemExit(f"{i}: bad periods for {scale}. Not written")
            if any(type(v) not in (int, float) or not math.isfinite(v) for v in values if v is not None):
                raise SystemExit(f"{i}: bad value for {scale}. Not written")
    for f in snap["forecasts"].values():
        if f["series"] not in snap["series"] and f["series"]:
            f["orphan"] = True            # the series has no data now; the page ignores such a forecast


if __name__ == "__main__":
    main()
