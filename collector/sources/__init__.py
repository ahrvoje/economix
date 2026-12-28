"""One module for each source. The module name is the source ID in SOURCE.md.

A source of series has:
  fetch(keys, net) -> {key: [(date, value), ...] or an Exception}    points sorted by date
  page(key) -> address where a person can check the number
  vintages(keys, net) -> {key: date or Vintage}  optional, for forecasts with a known publication date or observation cutoff
  RECENT_ONLY = True  optional, if the publisher drops older observations and the snapshot must keep them
A source of calendar dates or headlines has:
  events(net) -> [E, ...]      news(net) -> [N, ...]
"""
import importlib
import pkgutil

NAMES = tuple(m.name for m in pkgutil.iter_modules(__path__))


def source(name):
    """The module of one source. Only the modules in use are loaded, so a broken one cannot stop the others."""
    if name not in NAMES:
        raise LookupError(f"no module collector/sources/{name}.py")
    mod = importlib.import_module(f"{__name__}.{name}")
    has = {f for f in ("fetch", "page", "events", "news") if callable(getattr(mod, f, None))}
    if not ({"fetch", "page"} <= has or has & {"events", "news"}):
        raise TypeError(f"source {name} needs fetch() and page(), or events() or news()")
    return mod
