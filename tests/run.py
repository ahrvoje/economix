"""All tests in parallel processes, each with a time limit.  py -m tests.run [part of a test name]"""
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

LIMIT = 90           # seconds for one test
WORKERS = 6


def ids(suite):
    for t in suite:
        yield from ids(t) if isinstance(t, unittest.TestSuite) else [t.id()]


def run(name):
    start = time.monotonic()
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", name], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=LIMIT, stdin=subprocess.DEVNULL)
        return name, r.returncode == 0, r.stderr, time.monotonic() - start
    except subprocess.TimeoutExpired:
        return name, False, "TIME LIMIT", LIMIT


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    names = [n for n in ids(unittest.defaultTestLoader.discover("tests", top_level_dir=".")) if part in n]
    jobs = sorted({n if ".Page." in n or ".Edge." in n else n.rsplit(".", 1)[0] for n in names})      # browser tests alone, other tests by class
    with ThreadPoolExecutor(WORKERS) as ex:
        results = list(ex.map(run, jobs))
    for name, ok, text, seconds in results:
        print(f"{'ok  ' if ok else 'FAIL'} {seconds:5.1f} s  {name}")
        if not ok:
            print("\n".join("      " + x[:600] for x in text.splitlines() if not x.startswith(("  File", "    ")) and x.strip(" ~^-=")))
    bad = sum(not r[1] for r in results)
    print(f"{len(names)} tests in {len(jobs)} processes: {bad} processes failed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
