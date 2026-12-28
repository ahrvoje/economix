"""ECB forecasts, always the newest round. Key: MPD/<frequency>.<area>.<item>.<denomination> for the staff projections,
for example MPD/A.U2.HIC.A and MPD/Q.U2.YER.P (HIC inflation, HEF core, YER real GDP, URX unemployment, STN short rate);
SPF/<topic> for the Survey of Professional Forecasters, calendar years (HICP, CORE, RGDP, UNEM)."""
import csv
import datetime as dt
import html
import io
import re

from ..net import each
from ..periods import parse

API = "https://data-api.ecb.europa.eu/service/data/{}/{}?format=csvdata&detail=dataonly"
ROUNDS = "https://www.ecb.europa.eu/press/projections/html/index.en.html"
SEASON = dict(W="March", G="June", S="September", A="December")


def page(key):
    return ROUNDS if key.startswith("MPD") else "https://www.ecb.europa.eu/stats/ecb_surveys/survey_of_professional_forecasters/html/index.en.html"


def _newest(keys, net):
    """{key: (code of the newest round, its rows)}. A request needs 8 to 30 seconds, so all keys of a dataset share one."""
    year = dt.date.today().year % 100
    codes = [f"{s}{y}" for y in (year - 1, year) for s in SEASON]

    def load(data):
        mine = [k.split("/")[1].split(".") for k in keys if k.startswith(data)]
        path = ".".join("+".join(sorted(set(part))) for part in zip(*mine))
        url = API.format("MPD", f"{path}.{'+'.join(codes)}.0000") if data == "MPD" else API.format("SPF", f"Q.U2.{path}.POINT..Q.AVG") + "&lastNObservations=1"
        return [r for r in csv.DictReader(io.StringIO(net.text(url))) if r["OBS_VALUE"] not in ("", "NaN")]
    tables = each({k[:3] for k in keys}, load)

    def one(k):
        data, code = k.split("/")
        rows = tables[data]
        if isinstance(rows, Exception):
            raise rows
        if data == "MPD":
            rows, field = [r for r in rows if r["KEY"].startswith(f"MPD.{code}.")], "PD_SEAS_EX"
        else:
            rows, field = [r for r in rows if r["FCT_TOPIC"] == code and r["FCT_HORIZON"].isdigit()], "TIME_PERIOD"      # calendar years only
        new = max((r[field] for r in rows), key=codes.index if data == "MPD" else str)
        return new, [r for r in rows if r[field] == new]
    return each(keys, one)


def fetch(keys, net):
    return {k: x if isinstance(x, Exception) else sorted((parse(r["TIME_PERIOD" if k[0] == "M" else "FCT_HORIZON"]), float(r["OBS_VALUE"])) for r in x[1])
            for k, x in _newest(keys, net).items()}


def vintages(keys, net):
    text = html.unescape(re.sub(r"<[^>]+>", " ", net.text(ROUNDS)))
    days = {m[2]: dt.datetime.strptime(m[1], "%d %B %Y").date() for m in re.finditer(r"(\d+ \w+ 20\d\d)\s+(?:ECB|Eurosystem) staff macroeconomic projections for the euro area, (\w+ 20\d\d)", text)}
    new = {k: x[0] for k, x in _newest(keys, net).items() if not isinstance(x, Exception)}
    return {k: days[f"{SEASON[r[0]]} 20{r[1:]}"] if k[0] == "M" else parse(r) for k, r in new.items()}      # the survey is made in the first days of the quarter
