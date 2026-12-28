"""Run from a sparse GitHub Actions checkout. Leave older snapshots in Git."""
import subprocess
import sys
from pathlib import Path

from collector import collect, snapshot

DATA = Path("data")


def main():
    paths = subprocess.check_output(["git", "ls-files", "data/snapshots"], text=True, timeout=30)
    archive = sorted(Path(p).name for p in paths.splitlines() if snapshot.NAME.fullmatch(Path(p).name))
    if archive:
        latest = archive[-1]
        # A fresh runner needs the last update and its quarterly base, even at quarter rollover.
        subprocess.run(["git", "sparse-checkout", "add", "/data/snapshots/" + latest], check=True, timeout=90)
        base = snapshot._file(DATA, latest).get("base")
        if base:
            if not snapshot.NAME.fullmatch(base + ".js") or base + ".js" not in archive:
                raise ValueError("untracked quarterly base")
            subprocess.run(["git", "sparse-checkout", "add", "/data/snapshots/" + base + ".js"], check=True, timeout=90)
        old = snapshot.read(DATA, latest)
    else:
        old = {"series": {}, "sources": {}}
    subprocess.run([sys.executable, "-m", "collector.collect"], check=True, timeout=collect.LIMIT + 30)
    [name] = set(snapshot.names(DATA)) - set(archive)
    if archive and name <= archive[-1]:
        raise ValueError("new update must follow the latest snapshot")
    current = snapshot.read(DATA, name)
    collect.validate(current, old)
    snapshot.write_index(DATA, archive)
    subprocess.run(["git", "add", "--sparse", "data/index.js", "data/snapshots/" + name], check=True, timeout=30)
    # Only source IDs and counts go to the optional review. Never send publisher text or snapshots.
    regressions = [f"{key} {before} -> {row['failed']}" for key, row in current["sources"].items()
                   if row["failed"] > (before := old["sources"].get(key, {}).get("failed", 0))]
    Path("regressions.txt").write_text("\n".join(regressions), encoding="utf-8")


if __name__ == "__main__":
    main()
