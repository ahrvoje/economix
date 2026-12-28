"""Regions of the European Union (NUTS 2) and Croatian counties (NUTS 3), yearly: the data of the regional maps."""
import re

from ..geo import GEO
from ..model import S

_REGIONS = [g for g in GEO if re.fullmatch(r"[A-Z]{2}[0-9A-Z]{2}", g) and g != "OECD"]
_COUNTIES = [g for g in GEO if len(g) == 5 and g.startswith("HR0")]
_WHAT = {
    # indicator: (name, unit, aggregation, topic, areas, Eurostat key without geo)
    "gdp_pc": ("GDP per person in purchasing power, EU = 100", "index EU=100", "avg", "Economic activity", _REGIONS, "nama_10r_2gdp?unit=PPS_HAB_EU27_2020"),
    "gdp": ("Real GDP", "index 2020=100", "avg", "Economic activity", _REGIONS, "nama_10r_2gvagr?na_item=B1GQ&unit=I20"),
    "unemp": ("Unemployment rate, 15 to 74 years", "%", "avg", "Economic activity", _REGIONS, "lfst_r_lfu3rt?age=Y15-74&sex=T&isced11=TOTAL&unit=PC"),
    "county.gdp_pc": ("GDP per person in purchasing power, EU = 100", "index EU=100", "avg", "Economic activity", _COUNTIES, "nama_10r_3gdp?unit=PPS_HAB_EU27_2020"),
    "county.gdp_eur": ("GDP at current prices", "EUR mn", "sum", "Economic activity", _COUNTIES, "nama_10r_3gdp?unit=MIO_EUR"),
    "county.employment": ("Employment", "thousand persons", "avg", "Economic activity", _COUNTIES, "nama_10r_3empers?unit=THS&wstatus=EMP&nace_r2=TOTAL"),
}
_MISSING = {                                       # regions that Eurostat does not publish
    "gdp": set("BA01 BA02 BA03 CH01 CH02 CH03 CH04 CH05 CH06 CH07 NO02 NO06 NO07 NO08 NO09 NO0A NO0B XK00".split()),
    "gdp_pc": set("BA01 BA02 BA03 CH01 CH02 CH03 CH04 CH05 CH06 CH07 NO0B XK00".split()),
    "unemp": set("AL01 AL02 AL03 BA01 BA02 BA03 FI20 NO0B XK00".split()),
}
SERIES = [S(f"{g.lower()}.{k.removeprefix('county.')}", name, unit, "1y", agg, topic, g, f"eurostat:{key}&geo={g}")
          for k, (name, unit, agg, topic, areas, key) in _WHAT.items() for g in areas if g not in _MISSING.get(k, ())]
