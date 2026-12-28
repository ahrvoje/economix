"""The catalogue: every module here has SERIES (S), and optional FORECASTS (F) and EVENTS (M).

It is the only list of collected series. It knows nothing about cards.
"""
import importlib
import pkgutil


def load():
    """All modules together -> (series by ID, forecasts by ID, event patterns). An ID can have one meaning only."""
    series, forecasts, events, origin = {}, {}, [], {}
    for m in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{m.name}")
        for target, items in ((series, mod.SERIES), (forecasts, getattr(mod, "FORECASTS", []))):
            for x in items:
                if x.id in series or x.id in forecasts:
                    raise ValueError(f"{x.id} is in {origin[x.id]} and in {m.name}")
                target[x.id], origin[x.id] = x, m.name
        events += getattr(mod, "EVENTS", [])
    for x in [*forecasts.values(), *events]:
        if x.series and x.series not in series:
            raise ValueError(f"{x.id}: unknown series {x.series}")
    return series, forecasts, events
