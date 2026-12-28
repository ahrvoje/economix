"""ECB Survey of Professional Forecasters: their assumptions, average of the answers. Key: VARIABLE/SCALE, for example USD/q
Variables: USD (US dollars for one euro), OIL (Brent, USD per barrel), IR (rate of the main refinancing operations, %), LAB (labour costs, % yoy).
Scales: q the coming four quarters, y the calendar years and the long term."""
import csv
import io

from ..net import each
from ..periods import parse

URL = "https://data-api.ecb.europa.eu/service/data/SPF/Q.U2.ASSU.{}..Q.AVG?format=csvdata&detail=dataonly&lastNObservations=1"


def page(key):
    return "https://www.ecb.europa.eu/stats/ecb_surveys/survey_of_professional_forecasters/html/index.en.html"


def _newest(keys, net):
    """{key: (round of the survey, points)}. A row of a quarter has the target as its period, a row of a year has the round."""
    def one(k):
        name, scale = k.split("/")
        rows = [r for r in csv.DictReader(io.StringIO(net.text(URL.format(name)))) if r["OBS_VALUE"] not in ("", "NaN")]
        if scale == "q":
            near = {h: next(r for r in rows if r["FCT_HORIZON"] == h) for h in ("P3M", "P6M", "P9M", "P12M")}
            return near["P3M"]["TIME_PERIOD"], sorted((parse(r["TIME_PERIOD"]), float(r["OBS_VALUE"])) for r in near.values())
        years = [r for r in rows if r["FCT_HORIZON"].isdigit()]
        new = max(r["TIME_PERIOD"] for r in years)
        return new, sorted((parse(r["FCT_HORIZON"]), float(r["OBS_VALUE"])) for r in years if r["TIME_PERIOD"] == new)
    return each(keys, one)


def fetch(keys, net):
    return {k: x if isinstance(x, Exception) else x[1] for k, x in _newest(keys, net).items()}


def vintages(keys, net):
    return {k: parse(x[0]) for k, x in _newest(keys, net).items() if not isinstance(x, Exception)}      # made in the first days of the quarter
