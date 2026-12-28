"""Immutable quarterly snapshots and independent changes from the quarter's base."""
import base64
import datetime as dt
import gzip
import json
import os
import re
import tempfile
import zlib
from pathlib import Path
from zoneinfo import ZoneInfo

FORMAT = 1
NAME = re.compile(r"\d{4}-\d\d-\d\dT\d{6}Z\.js")
_HEAD, _TAIL = "economix.snapshot(", ");\n"


def names(folder):
    d = Path(folder) / "snapshots"
    return sorted(p.name for p in d.iterdir() if NAME.fullmatch(p.name)) if d.is_dir() else []


def _quarter(name):
    date = dt.datetime.fromisoformat(name[:-3]).astimezone(ZoneInfo("Europe/Zagreb"))
    return date.year, (date.month - 1) // 3


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _changes(old, new, shifts, key=None):
    """Omit unchanged keys. [] deletes, [value] replaces, an object patches its children."""
    if isinstance(old, dict) and isinstance(new, dict):
        patch = {k: [] for k in old if k not in new}
        for k, v in new.items():
            if k not in old:
                patch[k] = [v]
            elif old[k] != v or type(old[k]) is not type(v):
                patch[k] = _changes(old[k], v, shifts, k)
        return patch
    if key in shifts and isinstance(old, list) and isinstance(new, list):
        # Points are right-aligned on their axes. Copy the overlap, then correct revisions and gaps.
        offset = len(old) - len(new) + shifts[key]
        edits = [len(new), offset]
        for i, v in enumerate(new):
            j = i + offset
            if v != (old[j] if 0 <= j < len(old) else None):
                edits.extend((i, v))
        if len(edits) < len(new):
            return edits
    return [new]


def _apply(old, patch):
    if isinstance(patch, dict):
        out = old.copy()
        for k, change in patch.items():
            if change == []:
                del out[k]
            else:
                out[k] = _apply(old.get(k), change)
        return out
    if len(patch) == 1:
        return patch[0]
    size, offset = patch[:2]
    out = [old[j] if 0 <= j < len(old) else None for j in range(offset, offset + size)]
    for i in range(2, len(patch), 2):
        out[patch[i]] = patch[i + 1]
    return out


def _file(folder, name):
    text = (Path(folder) / "snapshots" / name).read_text("utf-8")
    if not (text.startswith(_HEAD) and text.endswith(_TAIL)):
        raise ValueError(f"{name} is not a complete snapshot file")
    return json.loads(text[len(_HEAD):-len(_TAIL)])


def _decode(record, base=None):
    if "gzip" not in record:       # Original full files remain readable.
        return record
    try:
        data = json.loads(gzip.decompress(base64.b64decode(record["gzip"], validate=True)))
        return _apply(base, data) if base is not None else data
    except (OSError, EOFError, zlib.error, KeyError, TypeError, IndexError) as e:
        raise ValueError("damaged snapshot") from e


def read(folder, name):
    record = _file(folder, name)
    base = None
    if record.get("base"):
        ref = record["base"] + ".js"
        if not NAME.fullmatch(ref) or ref >= name or _quarter(ref) != _quarter(name):
            raise ValueError(f"invalid base for {name}")
        full = _file(folder, ref)
        if full.get("base"):
            raise ValueError("a differential cannot be a base")
        base = _decode(full)
        if base["time"].replace(":", "") != record["base"]:
            raise ValueError("wrong base time")
    snap = _decode(record, base)
    if snap.get("time", "").replace(":", "") + ".js" != name:
        raise ValueError(f"wrong snapshot time for {name}")
    return snap


def _publish(path, text, replace=False):
    """Each writer owns its temporary file, even when two updates have the same timestamp."""
    f = tempfile.NamedTemporaryFile("w", dir=path.parent, suffix=".tmp", encoding="utf-8", newline="\n", delete=False)
    try:
        with f:
            f.write(text)
        if replace:
            os.replace(f.name, path)
        else:
            os.link(f.name, path)    # fails if the snapshot exists
    finally:
        Path(f.name).unlink(missing_ok=True)


def write(folder, snap):
    """Write the snapshot, then the index. A complete file appears at once, or not at all."""
    d = Path(folder) / "snapshots"
    d.mkdir(parents=True, exist_ok=True)
    name = snap["time"].replace(":", "") + ".js"
    if not NAME.fullmatch(name):
        raise ValueError(f"bad snapshot name {name}")
    record = {"time": snap["time"]}
    base, data = None, snap
    for ref in names(folder):
        if ref >= name or _quarter(ref) != _quarter(name):
            continue
        try:
            full = _file(folder, ref)
            if full.get("base"):
                continue
            candidate = _decode(full)
        except ValueError:
            continue
        if candidate.get("time", "").replace(":", "") != ref[:-3]:
            continue
        base = candidate
        record["base"] = ref[:-3]
        shifts = {}
        for k, axis in snap.get("axes", {}).items():
            previous = base.get("axes", {}).get(k)
            if previous and previous[-1] in axis:
                shifts[k] = len(axis) - 1 - axis.index(previous[-1])
        data = _changes(base, snap, shifts)
        break
    record["gzip"] = base64.b64encode(gzip.compress(_json(data).encode(), 6)).decode()
    if _decode(record, base) != snap:
        raise ValueError("snapshot did not round-trip")
    _publish(d / name, _HEAD + _json(record) + _TAIL)
    write_index(folder)
    return d / name


def write_index(folder, archived=()):
    """The list of snapshots comes from the file names only, so it cannot name a file that does not exist."""
    f = Path(folder) / "index.js"
    files = sorted(set(archived).union(names(folder)))
    _publish(f, "economix.index(" + json.dumps([n[:-3] for n in files]) + ");\n", replace=True)
