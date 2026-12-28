"""Snapshot files: one complete, self-contained file for each update. A file is never changed or overwritten."""
import json
import os
import re
import tempfile
from pathlib import Path

FORMAT = 1
NAME = re.compile(r"\d{4}-\d\d-\d\dT\d{6}Z\.js")
_HEAD, _TAIL = "economix.snapshot(", ");\n"


def names(folder):
    d = Path(folder) / "snapshots"
    return sorted(p.name for p in d.iterdir() if NAME.fullmatch(p.name)) if d.is_dir() else []


def read(folder, name):
    text = (Path(folder) / "snapshots" / name).read_text("utf-8")
    if not (text.startswith(_HEAD) and text.endswith(_TAIL)):
        raise ValueError(f"{name} is not a complete snapshot file")
    return json.loads(text[len(_HEAD):-len(_TAIL)])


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
    body = json.dumps(snap, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    _publish(d / name, _HEAD + body + _TAIL)
    write_index(folder)
    return d / name


def write_index(folder):
    """The list of snapshots comes from the file names only, so it cannot name a file that does not exist."""
    f = Path(folder) / "index.js"
    _publish(f, "economix.index(" + json.dumps([n[:-3] for n in names(folder)]) + ");\n", replace=True)
