"""IMF Dissemination Standards Bulletin Board: release dates that countries report in advance, for this month and the next three.

Only for countries without an own calendar source here. It gives the day only, so the time of an event is 00:00 UTC.
"""
import datetime as dt
import json
import re

from ..model import E
from ..net import each

URL = "https://dsbb.imf.org/api/customquery/getARCReportList?{}&OutputFormat=Country&countryType={}"
CODES = {"ITA": "IT", "AUT": "AT", "HUN": "HU", "ROU": "RO", "BGR": "BG", "SVN": "SI", "GRC": "GR", "CZE": "CZ", "SVK": "SK", "BIH": "BA", "MKD": "MK", "CAN": "CA",
         "JPN": "JP", "CHE": "CH", "SWE": "SE", "NOR": "NO", "DNK": "DK", "NLD": "NL", "BEL": "BE", "PRT": "PT", "FIN": "FI", "BRA": "BR", "CHL": "CL", "MEX": "MX",
         "ARG": "AR", "ISR": "IL", "AUS": "AU", "ZAF": "ZA", "IDN": "ID", "TUR": "TR", "KOR": "KR", "POL": "PL"}
PLUS = ("ITA", "AUT", "HUN", "ROU", "BGR", "SVN", "CZE", "SVK", "MKD", "CAN", "JPN", "CHE", "SWE", "DNK", "NLD", "BEL", "PRT", "FIN", "BRA", "CHL", "ISR")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
RELEASES = {"CPI00": ("Consumer prices", 2), "NAG00": ("GDP", 2), "IND00": ("Industrial production", 1), "UEM00": ("Unemployment", 1)}


def period(text):
    """'Dec/26' -> 2026-12; 'Q4/26' -> 2026-Q4; 'Dec/31/26' -> 2026-12"""
    if m := re.fullmatch(r"[Qq]([1-4])/(\d\d)", text):
        return f"20{m[2]}-Q{m[1]}"
    m = re.fullmatch(r"([A-Za-z]{3})[a-z]*/(?:\d+/)?(\d\d)", text)
    return f"20{m[2]}-{MONTHS.index(m[1].title()) + 1:02d}" if m and m[1].title() in MONTHS else ""


def events(net):
    today, out = dt.date.today(), []
    others = tuple(c for c in CODES if c not in PLUS)
    jobs = [("SDDSPlus", PLUS, tuple(RELEASES))] + [("SDDS", others[i:i + 2], ("CPI00", "NAG00")) for i in range(0, len(others), 2)]     # this list is slow

    def ask(job):
        kind, countries, categories = job
        return json.loads(net.text(URL.format("&".join([f"Countries={c}" for c in countries] + [f"Categories={c}" for c in categories]), kind)))
    for found in each(jobs, ask, 4).values():
        for row in [] if isinstance(found, Exception) else found:
            if row["CategoryCode"] not in RELEASES:
                continue
            geo, (name, weight) = CODES[row["CountryCode"]], RELEASES[row["CategoryCode"]]
            for month, cell in enumerate(row["MonthValues"]):
                days, periods = re.findall(r"\d+", (cell or {}).get("Day") or ""), re.split(r",\s*", (cell or {}).get("Period") or "")
                for day, when in zip(days, periods):
                    year = today.year + (month < today.month - 6) - (month > today.month + 6)
                    date = dt.date(year, month, int(day))
                    if -60 <= (date - today).days <= 100:
                        out.append(E(f"{geo.lower()}.{name.lower().replace(' ', '_')}", f"{date}T00:00:00Z", geo, name, weight, "dsbb", period=period(when), date_only=True))
    if not out:
        raise LookupError("no country gave a date")
    return out
