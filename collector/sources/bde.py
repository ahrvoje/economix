"""Banco de Espana, tables of the statistical bulletin. Key: file/series, for example ti_1_7/D_DNBAD172 (EURIBOR 3 months, daily),
si_1_2/DPUG0B1F0ZP (10-year government bond) and be2635/D_1NBBN3MXN (10-year yield of Mexico, monthly)."""
import csv
import datetime as dt
import io

from ..net import each

URL = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/{}.csv"
MONTHS = "ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split()


def page(key):
    return URL.format(key.split("/")[0])


def _date(text):
    """22 DIC 2026 or NOV 2026"""
    *day, month, year = text.split()
    return dt.date(int(year), MONTHS.index(month) + 1, int(day[0]) if day else 1)


def fetch(keys, net):
    def one(k):
        name, code = k.split("/")
        rows = csv.reader(io.StringIO(net.text(URL.format(name), "latin-1")))
        i = next(rows).index(code)
        return sorted((_date(r[0]), float(r[i])) for r in rows if r[0][-4:].isdigit() and r[i] not in ("_", ""))
    return each(keys, one, 4)
