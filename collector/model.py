"""The data contract between catalogue, sources and snapshot. It knows nothing about cards or layout."""
import datetime as dt
import re
from dataclasses import dataclass

from .geo import GEO
from .periods import SCALES

AGGS = ("last", "avg", "sum")
TOPICS = ("Inflation", "Central banks", "Money markets", "Bonds", "Credit", "Equities", "Currencies", "Commodities",
          "Energy", "Forecasts", "Risks", "Economic activity", "Public finance", "Geostrategy")
METHODS = ("poll", "official", "market", "model")          # order of preference for an estimate
BASES = ("level", "yoy", "mom", "qoq", "saar", "diff")     # how a number is derived from the series level
_ID = re.compile(r"[a-z0-9_]+(\.[a-z0-9_]+)+")
_REF = re.compile(r"[a-z0-9_]+:.+")


def _need(ok, what):
    if not ok:
        raise ValueError(what)


@dataclass(frozen=True)
class S:
    """One series. refs: 'source:key', the main source first. More refs are a check and a backup, in the same unit."""
    id: str
    name: str
    unit: str
    freq: str
    agg: str
    topic: str
    geo: str
    refs: tuple
    adj: str = ""        # 'SA', 'NSA' or '' if it does not apply
    note: str = ""
    tol: float = 0.005   # permitted relative difference between two sources

    def __post_init__(self):
        object.__setattr__(self, "refs", (self.refs,) if isinstance(self.refs, str) else tuple(self.refs))
        _need(_ID.fullmatch(self.id), f"bad series id {self.id!r}")
        _need(self.name and self.unit, f"{self.id}: name and unit are necessary")
        _need(self.freq in SCALES, f"{self.id}: bad freq {self.freq!r}")
        _need(self.agg in AGGS, f"{self.id}: bad agg {self.agg!r}")
        _need(self.topic in TOPICS, f"{self.id}: bad topic {self.topic!r}")
        _need(self.geo in GEO, f"{self.id}: unknown geo {self.geo!r}")
        _need(self.adj in ("", "SA", "NSA"), f"{self.id}: bad adj {self.adj!r}")
        _need(self.refs and all(_REF.fullmatch(r) for r in self.refs), f"{self.id}: bad refs {self.refs!r}")


@dataclass(frozen=True)
class Vintage:
    """A forecast publication date and the end of the last observed period."""
    made: dt.date
    through: dt.date


@dataclass(frozen=True)
class F:
    """One forecast of a series. The ref gives target periods and values on the stated basis."""
    id: str
    series: str
    basis: str
    scale: str
    method: str
    author: str
    ref: str

    def __post_init__(self):
        _need(_ID.fullmatch(self.id), f"bad forecast id {self.id!r}")
        _need(self.basis in BASES, f"{self.id}: bad basis {self.basis!r}")
        _need(self.scale in SCALES, f"{self.id}: bad scale {self.scale!r}")
        _need(self.method in METHODS, f"{self.id}: bad method {self.method!r}")
        _need(_REF.fullmatch(self.ref), f"{self.id}: bad ref {self.ref!r}")


@dataclass
class E:
    """One date in the economic calendar. id is the same for each release of the same indicator."""
    id: str
    time: str            # UTC, 2026-12-28T13:30:00Z
    geo: str
    name: str
    importance: int      # 3 high, 2 medium, 1 low
    source: str
    unit: str = ""
    series: str = ""     # series with the history of this indicator, if there is one
    basis: str = "level"
    period: str = ""
    actual: float | None = None
    consensus: float | None = None
    previous: float | None = None
    revised: float | None = None
    date_only: bool = False   # midnight is a date marker, not a release time


@dataclass
class N:
    """One official headline, for example a central bank statement or speech."""
    time: str
    geo: str
    source: str
    title: str
    url: str


@dataclass(frozen=True)
class M:
    """Names of one release. Minutes and other announcements without a single measure have no series."""
    geo: str
    pattern: str
    id: str
    series: str | None
    basis: str = "level"
