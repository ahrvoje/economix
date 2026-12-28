"""European Commission, AMECO database: the Commission's forecast (spring and autumn). Key: AMECO code, for example HRV.1.0.0.0.ZUTN
(unemployment rate) and HRV.1.0.319.0.UBLGE (budget balance, % of GDP). A code with @yoy, for example HRV.1.1.0.0.OVGD@yoy (real GDP),
is the change on the year before in %: AMECO gives only levels, in prices or with a base year that differ from the national series."""
import datetime as dt
import io
import zipfile

URL = "https://ec.europa.eu/economy_finance/db_indicators/ameco/documents/ameco0.zip"


def page(key):
    return "https://economy-finance.ec.europa.eu/economic-research-and-databases/economic-databases/ameco-database_en"


def fetch(keys, net):
    want, found = {k.split("@")[0] for k in keys}, {}
    with zipfile.ZipFile(io.BytesIO(net.get(URL))) as z:
        for name in z.namelist():
            head, *lines = z.read(name).decode("latin-1").splitlines()
            years = [int(y) for y in head.split(";") if y.strip().isdigit()]
            for line in lines:
                if (code := line.split(";", 1)[0]) in want:
                    cells = [c.strip() for c in line.split(";")][5:]
                    found[code] = {y: float(c) for y, c in zip(years, cells) if c not in ("", "NA")}
    out = {}
    for k in keys:
        v = found.get(k.split("@")[0])
        if k.endswith("@yoy") and v:
            v = {y: (v[y] / v[y - 1] - 1) * 100 for y in v if y - 1 in v}
        out[k] = [(dt.date(y, 1, 1), x) for y, x in sorted(v.items())] if v else LookupError("no data for this key")
    return out


def vintages(keys, net):
    with zipfile.ZipFile(io.BytesIO(net.get(URL))) as z:
        return dict.fromkeys(keys, dt.date(*max(i.date_time for i in z.infolist())[:3]))
