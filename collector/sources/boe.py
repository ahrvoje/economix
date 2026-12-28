"""Bank of England. Keys: iadb/<code> for the statistical database, for example iadb/IUDSOIA (SONIA) and iadb/IUDMNPY (10-year gilt);
spot/<years> for the nominal government spot curve, for example spot/2 (0.5 to 40 years, daily since 2016);
ois/path for the newest instantaneous OIS forward curve: the date is the month to which the implied policy rate belongs."""
import csv
import datetime as dt
import io
import zipfile

import openpyxl

from ..net import each

SITE = "https://www.bankofengland.co.uk/"
IADB = SITE + "boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom=01/Jan/1975&Dateto=now&SeriesCodes={}&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N"
CURVES = SITE + "-/media/boe/files/statistics/yield-curves/"
LATEST, HISTORY = CURVES + "latest-yield-curve-data.zip", CURVES + "glcnominalddata.zip"


def page(key):
    kind, code = key.split("/")
    if kind == "iadb":
        return f"{SITE}boeapps/database/fromshowcolumns.asp?SeriesCodes={code}&UsingCodes=Y&VPD=Y&Datefrom=01/Jan/2020&Dateto=now&CSVF=TT"
    return SITE + "statistics/yield-curves"


def _sheet(net, url, files, sheet):
    """{date: {maturity in years: value}} of one sheet, from all files in the zip whose name contains one of the texts."""
    out, head = {}, []
    with zipfile.ZipFile(io.BytesIO(net.get(url))) as z:
        for name in (n for n in z.namelist() if any(f in n for f in files)):
            for r in openpyxl.load_workbook(io.BytesIO(z.read(name)), read_only=True, data_only=True)[sheet].iter_rows(values_only=True):
                if r[0] == "years:":
                    head = [round(x, 2) for x in r[1:] if x is not None]
                elif isinstance(r[0], dt.datetime):
                    out[r[0].date()] = {m: float(v) for m, v in zip(head, r[1:]) if isinstance(v, (int, float))}
    return {d: v for d, v in out.items() if v}


def _path(net):
    """(day of the curve, [(month, implied rate)])"""
    day, curve = max(_sheet(net, LATEST, ["OIS daily"], "1. fwds, short end").items())
    month = day.year * 12 + day.month - 1
    return day, [(dt.date((month + round(m * 12)) // 12, (month + round(m * 12)) % 12 + 1, 1), v) for m, v in curve.items()]


def fetch(keys, net):
    parts = [(HISTORY, "2016 to", "to present"), (LATEST, "GLC Nominal")] if any(k.startswith("spot/") for k in keys) else []
    curves = each(parts, lambda x: _sheet(net, x[0], x[1:], "4. spot curve"), 2).values()

    def one(k):
        kind, code = k.split("/")
        if kind == "ois":
            return _path(net)[1]
        if kind == "iadb":
            rows = csv.DictReader(io.StringIO(net.text(IADB.format(code), "latin-1")))
            return [(dt.datetime.strptime(r["DATE"], "%d %b %Y").date(), float(r[code])) for r in rows if r[code]]
        for c in curves:
            if isinstance(c, Exception):
                raise c
        return sorted({d: v[float(code)] for c in curves for d, v in c.items() if float(code) in v}.items())
    return each(keys, one)


def vintages(keys, net):
    return {k: _path(net)[0] for k in keys if k == "ois/path"}
