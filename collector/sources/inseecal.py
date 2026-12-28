"""INSEE (France): dates and times of the coming releases, also those of the Banque de France and the ministries."""
import datetime as dt
import json
import re

from ..model import E

URL = "https://www.insee.fr/en/agenda-diffusion"
QUERY = {"q": "*:*", "start": 0, "sortFields": [{"field": "dateEmbargo_dt", "order": "asc"}], "filters": [], "rows": 300}
RELEASES = {
    "Consumer price index - provisional results": ("Consumer prices, preliminary", 3), "Consumer price index - final results": ("Consumer prices, final", 2),
    "Quarterly national accounts - first estimate": ("GDP, first estimate", 3), "Quarterly national accounts - detailed figures": ("GDP, detailed figures", 2),
    "Industrial production index": ("Industrial production", 2), "Household consumption expenditure on goods": ("Household consumption of goods", 2),
    "Monthly consumer confidence survey": ("Consumer confidence", 2), "Business indicator": ("Business climate", 2),
    "Monthly business survey (goods-producing industries)": ("Manufacturing confidence", 2), "Monthly survey of services": ("Services confidence", 1),
    "ILO Unemployment and Labour Market-related indicators (Labour Force Survey results)": ("Unemployment rate", 2), "Foreign trade results": ("Foreign trade", 1),
    "Balance of payments": ("Balance of payments", 1), "Flash estimate of payroll employment": ("Payroll employment, flash", 1), "Housing starts": ("Housing starts", 1),
    "Industrial Producer and Import Price Indices": ("Producer prices", 1), "Central Government Operations": ("Central government budget", 1)}
QUARTERS = ("first", "second", "third", "fourth")


def period(text):
    """'December 2026' -> 2026-12; 'fourth quarter 2026' -> 2026-Q4"""
    if m := re.fullmatch(r"(\w+) quarter (\d{4})", text):
        return f"{m[2]}-Q{QUARTERS.index(m[1].lower()) + 1}"
    return dt.datetime.strptime(text, "%B %Y").strftime("%Y-%m") if re.fullmatch(r"[A-Z][a-z]+ \d{4}", text) else ""


def events(net):
    out = []
    for x in json.loads(net.get(URL, json=QUERY))["documents"]:
        name, weight = RELEASES.get(((x.get("famille") or {}).get("facetteConjoncture") or {}).get("libelleEn"), (None, 0))
        if name:
            time = dt.datetime.fromisoformat(x["embargo"]).astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            out.append(E(f"fr.{re.sub('[^a-z0-9]+', '_', name.lower())}", time, "FR", name, weight, "inseecal", period=period(x.get("periodeReferenceEn") or "")))
    return out
