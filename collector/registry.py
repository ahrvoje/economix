"""Reads the tables of sources in SOURCE.md. The collector uses only sources from these tables."""
import re
from pathlib import Path

FILE = Path(__file__).parent.parent / "SOURCE.md"
COLUMNS = ["ID", "Name", "Origin", "Topics", "Regions", "Access", "Key", "New data", "History from", "Status", "Checked"]
STATUS = ("active", "failed", "rejected", "retired")


def sources(text=None):
    """{id: {column: text}} for the rows of all tables that have these columns."""
    out, table = {}, 0                       # table: 0 outside, 1 header, 2 the line below it, 3 rows
    for line in (text or FILE.read_text("utf-8")).splitlines():
        table = 0 if not line.startswith("|") else 1 if _cells(line) == COLUMNS else min(table + 1, 3) if table else 0
        if table < 3:
            continue
        row = dict(zip(COLUMNS, _cells(line), strict=True))
        if row["Status"] not in STATUS or row["ID"] in out or not re.fullmatch(r"[a-z0-9_]+", row["ID"]):
            raise ValueError(f"SOURCE.md: bad or repeated row {row['ID']!r}")
        out[row["ID"]] = row
    if not out:
        raise ValueError("SOURCE.md: no table with the columns that registry.py expects")
    return out


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def in_use(ids):
    """The rows of the given source IDs. Stops if one is not in the table or not permitted."""
    table = sources()
    bad = sorted(i for i in ids if i not in table or table[i]["Status"] not in ("active", "failed"))
    if bad:
        raise SystemExit("not an active source in SOURCE.md: " + ", ".join(bad))
    return {i: table[i] for i in ids}
