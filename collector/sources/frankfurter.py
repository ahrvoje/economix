"""Frankfurter, exchange rates of central banks. Key: PROVIDER/BASE/QUOTE, the price of one BASE in QUOTE.
ecb/USD/JPY and cnb/EUR/GBP are cross rates from the fixing of one bank (European Central Bank, Czech National Bank).
all/USD/NGN is the daily average of all banks that publish this currency, an own calculation of Frankfurter; hard pegs have
the official rate. The terms of each bank apply to its own rates: read them before you add a provider.
Rates in an old unit of the currency are left out, see NEW_UNIT."""
import csv
import io
from collections import defaultdict

from ..net import each
from ..periods import parse
from .bdifx import NEW_UNIT

URL = "https://api.frankfurter.dev/v2/{}rates.csv?base={}&quotes={}&from={}"


def page(key):
    provider, base, quote = key.split("/")
    return f"https://api.frankfurter.dev/v2/{'' if provider == 'all' else f'providers/{provider}/'}rate/{base}/{quote}"


def _load(keys, period, net):
    groups = defaultdict(list)
    for k in sorted(keys):
        provider, base, quote = k.split("/")
        groups[provider, base].append(quote)

    def one(part):
        provider, base, quotes = part
        where = "" if provider == "all" else f"providers/{provider}/"
        found = defaultdict(list)
        for r in csv.DictReader(io.StringIO(net.text(URL.format(where, base, ",".join(quotes), period)))):
            d = parse(r["date"])
            if d >= NEW_UNIT.get(r["quote"], d):
                found[r["quote"]].append((d, float(r["rate"])))
        return found
    # One bank needs the same time for one currency as for all. The averages need time for each currency.
    parts = [(p, b, tuple(q[i:i + n])) for (p, b), q in groups.items() for n in (8 if p == "all" else len(q),) for i in range(0, len(q), n)]
    got = each(parts, one, 4)
    # A code that is not a currency stops the complete request. Then ask for each currency alone.
    got |= each([(p, b, (q,)) for (p, b, quotes), v in got.items() if isinstance(v, Exception) and "HTTP 422" in str(v) for q in quotes], one, 4)
    out = {}
    for (provider, base, quotes), found in got.items():
        for q in quotes:
            out[f"{provider}/{base}/{q}"] = found if isinstance(found, Exception) else sorted(found[q]) if found.get(q) else LookupError("no data for this key")
    return out


def fetch(keys, net):
    out = _load(keys, "2018-08-01", net)
    # The years before are slow to load and only make the history longer. If they fail, the present rates stay usable.
    for k, v in _load(keys, "1999-01-01&to=2018-07-31", net).items():
        if not isinstance(v, Exception) and not isinstance(out[k], Exception):
            out[k] = v + out[k]
    return out
