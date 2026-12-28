"""Outlook: forecasts of public bodies and surveys, expectations of companies and forecasters, and the links from the calendar to the series.

Forecasts and events belong to series of the other modules. So this module reads the other modules, and links only to series that exist.
"""
import importlib
import pkgutil

from . import __path__ as _folder
from ..geo import EU, EURO, GEO
from ..model import F, M, S

_HAS = {s.id for m in pkgutil.iter_modules(_folder) if m.name != "outlook" for s in importlib.import_module(f"{__package__}.{m.name}").SERIES}
SERIES, FORECASTS, EVENTS = [], [], []


def _find(geo, name, basis):
    """(series, basis) for a number of a country. Some countries publish only the change: then this series is the number itself."""
    i = f"{geo.lower()}.{name}"
    return (i, basis) if i in _HAS else (f"{i}_{basis}", "level") if f"{i}_{basis}" in _HAS else None


# ---------- expectations ----------

for _id, _name, _topic, _key in (("infl", "inflation", "Inflation", "HICP"), ("core", "core inflation", "Inflation", "CORE"),
                                 ("growth", "growth of real GDP", "Economic activity", "RGDP"), ("unemp", "unemployment rate", "Economic activity", "UNEM")):
    SERIES.append(S(f"exp.ea.spf_{_id}_long", f"Forecasters: {_name} in about five years, mean", "%", "1q", "last", _topic, "EA",
                    f"ecb:SPF/Q.U2.{_key}.POINT.LT.Q.AVG", note="ECB Survey of Professional Forecasters."))
for _id, _name, _key in (("infl_1y", "inflation in one year", "CPI expectations/4"), ("infl_3y", "inflation in three years", "CPI expectations/6"),
                         ("wages", "growth of wages in the next year", "Wage growth/5"), ("prices", "growth of own prices in the next year", "Price growth/13")):
    SERIES.append(S(f"exp.gb.companies_{_id}", f"Companies: {_name}, mean of 3 months", "%", "1m", "avg", "Inflation", "GB", f"boefc:dmp/{_key}",
                    note="Decision Maker Panel of the Bank of England."))
for _id, _name, _key in (("1y", "inflation in the next year", 1), ("5y", "inflation in five years", 3)):
    SERIES.append(S(f"exp.gb.household_infl_{_id}", f"Consumers: {_name}, median", "%", "1q", "avg", "Inflation", "GB", f"boefc:household/{_key}",
                    note="Inflation Attitudes Survey of the Bank of England."))
for _id, _name, _key in (("infl_1y", "inflation in one year", 204), ("infl_3y", "inflation in three years", 205), ("infl_5y", "inflation in five years", 206),
                         ("prices_1y", "change of own prices in one year", 201)):
    SERIES.append(S(f"exp.jp.companies_{_id}", f"Companies: {_name}, mean", "%", "1q", "last", "Inflation", "JP", f"boj_tankan:TK99F0000{_key}HCQ00000",
                    note="Tankan survey of the Bank of Japan."))
SERIES += [
    S("exp.ca.companies_infl_above3", "Companies that expect inflation above 3 % in the next two years", "%", "1q", "last", "Inflation", "CA", "boc:ABOVE3",
      note="Business Outlook Survey of the Bank of Canada."),
    S("exp.br.infl_12m", "Forecasters: inflation in the next 12 months, median", "%", "1w", "last", "Inflation", "BR", "bcbfocus:IPCA/12m",
      note="Focus survey of the Banco Central do Brasil."),
    S("exp.us.policy_longrun", "FOMC members: policy rate in the longer run, median", "%", "1q", "last", "Central banks", "US", "fedsep:funds/longrun",
      note="The neutral rate in the view of the Federal Reserve."),
]
for _id, _name, _key in (("east_asia", "East Asia and the Pacific", "Z4"), ("europe_central_asia", "Europe and Central Asia", "Z7"), ("latin_america", "Latin America", "ZJ"),
                         ("middle_east", "Middle East and North Africa", "ZQ"), ("south_asia", "South Asia", "8S"), ("africa", "Sub-Saharan Africa", "ZG")):
    SERIES.append(S(f"emg.gdp_growth.{_id}", f"Real GDP growth, {_name}", "%", "1y", "last", "Economic activity", "EMG", f"gep:{_key}",
                    note="Emerging economies of the region. World Bank."))

# ---------- forecasts ----------

_IMF = {"gdp": "gdp_growth", "cpi": "inflation", "unemp": "unemp", "gov_balance": "balance", "gov_debt": "debt", "current_account": "current_account"}


def _home(geo, name):
    """(series, basis) for a yearly number: the statistics of the country, or else the yearly series of the IMF.
    The public finances of the EU have one definition. Outside the EU, national numbers often cover only the central government."""
    national = name not in ("gov_balance", "gov_debt") or geo in (*EU, "EA", "EU")
    return national and _find(geo, name, "yoy" if name in ("gdp", "cpi") else "level") or (f"{geo.lower()}.weo.{_IMF[name]}", "level")


def _add(who, author, method, scale, rows):
    """rows: ((series, basis), ref). A row without a series is left out: its country does not publish such a number."""
    for (series, basis), ref in (r for r in rows if r[0]):
        FORECASTS.append(F(f"{series}.{who}", series, basis, scale, method, author, ref))


# European Commission. The debt of IS and the current accounts of CY, LU and MT follow other definitions than the series here.
_CODE = {**{g: x.iso3 for g, x in GEO.items()}, "EA": "EA21", "EU": "EU27", "RO": "ROM"}
_ALL = (*EU, "EA", "EU")
for _name, _item, _geos in (("gdp", "1.1.0.0.OVGD@yoy", (*_ALL, *"AL ME MK TR GB CH NO IS US JP".split())),
                            ("cpi", "1.0.0.0.ZCPIH@yoy", (*_ALL, *"MK RS TR NO IS".split())), ("cpi", "3.0.0.0.ZCPIN@yoy", "AL ME GB CH US JP".split()),
                            ("unemp", "1.0.0.0.ZUTN", (*_ALL, *"ME MK RS TR GB NO IS US JP".split())),
                            ("gov_balance", "1.0.319.0.UBLGE", (*_ALL, *"RS GB CH NO IS US JP".split())), ("gov_debt", "1.0.319.0.UDGG", (*_ALL, *"RS TR GB NO US JP".split())),
                            ("current_account", "1.0.310.0.UBCA", (*(g for g in _ALL if g not in ("CY", "LU", "MT")), *"AL ME MK RS TR GB NO IS US JP".split()))):
    _add("ec", "European Commission", "official", "1y", [(_home(g, _name), f"ameco:{_CODE[g]}.{_item}") for g in _geos])
_add("ec", "European Commission", "official", "1y", [((f"{g.lower()}.cpi.core", "yoy"), f"ameco:{_CODE[g]}.1.0.0.0.ZCPIX@yoy") for g in _ALL])

# OECD. The interest rates are averages of the quarter.
_CODE = {**{g: x.iso3 for g, x in GEO.items()}, "EA": "EA17", "WORLD": "W"}
_OECD = "OECD Economic Outlook"
_add("oecd", _OECD, "official", "1y", [(_home(g, "gdp"), f"oecdeo:{_CODE[g]}.GDPV_ANNPCT.A") for g in
     "WORLD EA AT BE BG CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV NL PL PT RO SE SI SK GB CH NO IS TR RU US CA MX BR AR CL CO CR PE JP CN IN KR ID TH IL SA AU NZ ZA".split()])
_add("oecd", _OECD, "official", "1y", [(_home(g, "cpi"), f"oecdeo:{_CODE[g]}.CPIH_YTYPCT.A") for g in
     "EA AT BE DE EE ES FI FR GR HR IE IT LT LU LV NL PT SI SK GB".split()])
_add("oecd", _OECD, "official", "1y", [(_find(g, "cpi_national", "yoy") or _home(g, "cpi"), f"oecdeo:{_CODE[g]}.CPI_YTYPCT.A") for g in
     "CZ HU PL RO CH NO IS TR RU US CA MX BR AR CL CO CR PE JP CN IN KR ID TH IL SA AU NZ ZA".split()])
_add("oecd", _OECD, "official", "1y", [(_home(g, "unemp"), f"oecdeo:{_CODE[g]}.UNR.A") for g in "EA GB US CA MX BR CL CR JP KR TH IL AU NZ ZA".split()])
_add("oecd", _OECD, "official", "1y", [(_home(g, "gov_balance"), f"oecdeo:{_CODE[g]}.NLGQ.A") for g in "CA CN KR IL AU NZ ZA".split()])
_add("oecd", _OECD + ", average of the quarter", "official", "1q",
     [((f"{g.lower()}.ibor3m" if g != "EA" else "ea.euribor.3m", "level"), f"oecdeo:{_CODE[g]}.IRS.Q") for g in "EA CZ HU PL SE NO CH CA MX JP KR AU NZ ZA".split()]
     + [((f"{g.lower()}.y10" if g != "EA" else "ea.y10.avg", "level"), f"oecdeo:{_CODE[g]}.IRL.Q") for g in
        "EA DE FR IT ES AT GR HR SI CZ HU PL SE NO CH GB US CA MX JP KR IN AU NZ ZA".split()])
_add("oecd_annual", _OECD + ", average of the year", "official", "1y", [(("ro.y10", "level"), "oecdeo:ROU.IRL.A")])

# World Bank: the world and the countries that neither the Commission nor the OECD covers, and the large emerging economies
_add("wb", "World Bank Global Economic Prospects", "official", "1y",
     [(_home(g, "gdp"), f"gep:{ {'WORLD': '1T', 'ADV': '1E', 'EMG': 'EM', 'XK': 'KV'}.get(g, g)}") for g in
      "WORLD ADV EMG AL BA ME MK RS XK TR RU UA MD GE KZ UZ CN IN ID TH VN PH MY PK BD LK BR AR MX CL CO PE EG SA AE IQ IR QA KW JO MA DZ TN ZA NG KE ET GH AO CI TZ".split()]
     + [((s.id, "level"), s.refs[0]) for s in SERIES if s.refs[0].startswith("gep:")])

# Euro area. The survey gives the rates after coming meetings and at the end of coming quarters.
_ECB = "ECB staff projections"
_add("ecb", _ECB, "official", "1y", [(x, f"ecbproj:MPD/A.U2.{k}") for x, k in (
    (("ea.gdp", "yoy"), "YER.A"), (("ea.cpi", "yoy"), "HIC.A"), (("ea.cpi.core", "yoy"), "HEF.A"), (("ea.cpi.services", "yoy"), "HSE.A"), (("ea.cpi.food", "yoy"), "HIF.A"),
    (("ea.cpi.energy", "yoy"), "HEG.A"), (("ea.wages.per_employee", "yoy"), "CEX.A"), (("ea.unemp", "level"), "URX.F"), (("ea.gov_debt", "level"), "MAL.F"))])
_add("ecb_q", _ECB, "official", "1q", [(("ea.gdp", "qoq"), "ecbproj:MPD/Q.U2.YER.P"), (("ea.cpi", "yoy"), "ecbproj:MPD/Q.U2.HIC.A"), (("ea.cpi.core", "yoy"), "ecbproj:MPD/Q.U2.HEF.A")])
_add("ecb", "Eurosystem staff projections", "official", "1y", [(_home(g, name), f"ecbproj:MPD/A.{g}.{k}.A") for g in EURO for name, k in (("gdp", "YER"), ("cpi", "HIC"))])
_add("spf", "ECB Survey of Professional Forecasters, mean", "poll", "1y", [(("ea.gdp", "yoy"), "ecbproj:SPF/RGDP"), (("ea.cpi", "yoy"), "ecbproj:SPF/HICP"),
     (("ea.cpi.core", "yoy"), "ecbproj:SPF/CORE"), (("ea.unemp", "level"), "ecbproj:SPF/UNEM")])
_SMA = "ECB Survey of Monetary Analysts"
_add("sma", _SMA + ", median", "poll", "1m", [((x, "level"), f"ecbsma:{k}/MEDIAN") for x, k in (("ea.policy", "DFR"), ("ea.euribor.3m", "EURIBOR_3M"), ("de.y10", "GERMAN_10Y"),
     ("fr.y10", "FRENCH_10Y"), ("it.y10", "ITALIAN_10Y"), ("es.y10", "SPANISH_10Y"))])
_add("sma", _SMA + ", median", "poll", "1q", [(("ea.gdp", "qoq"), "ecbsma:YER/MEDIAN"), (("ea.cpi", "yoy"), "ecbsma:HIC/MEDIAN"), (("ea.cpi.core", "yoy"), "ecbsma:HEF/MEDIAN"),
     (("ea.unemp", "level"), "ecbsma:URX/MEDIAN")])
_add("sma25", _SMA + ", 25th percentile", "poll", "1m", [(("ea.policy", "level"), "ecbsma:DFR/P25")])
_add("sma75", _SMA + ", 75th percentile", "poll", "1m", [(("ea.policy", "level"), "ecbsma:DFR/P75")])

# United States. The medians for growth, prices and unemployment are in the module us.
_FOMC, _SME, _SPF = "FOMC members", "New York Fed Survey of Market Expectations", "Survey of Professional Forecasters (Philadelphia Fed), average of the quarter"
for _who, _what, _key in (("", ", median", "median"), ("_min", ", lowest", "min"), ("_max", ", highest", "max")):
    _add("fomc" + _who, _FOMC + _what, "official", "1m", [(("us.policy", "level"), f"fedsep:funds/{_key}")])
_add("fomc_year", _FOMC + ", median", "official", "1y", [(("us.policy", "level"), "fedsep:funds/median")])
for _who, _what, _key in (("", ", median", 50), ("25", ", 25th percentile", 25), ("75", ", 75th percentile", 75)):
    _add("sme" + _who, _SME + _what, "poll", "1m", [(("us.policy", "level"), f"nyfedsme:fed_funds_target_range/pctl{_key}")])
_add("spf", _SPF, "poll", "1q", [(("us.y10", "level"), "phillyfed:path/Level/TBOND"), (("us.y3m", "level"), "phillyfed:path/Level/TBILL")])

# United Kingdom
_BOE, _MAPS, _HMT = "Bank of England, Monetary Policy Report", "Bank of England Market Participants Survey", "Independent forecasts, mean (HM Treasury)"
_add("boe", _BOE, "official", "1y", [(_home("GB", "gdp"), "boefc:mpr/UK GDP/Percentage change on previous year")])
_add("boe_q", _BOE, "official", "1q", [(("gb.cpi", "yoy"), "boefc:mpr/CPI inflation/Per cent"), (_find("GB", "gdp", "yoy"), "boefc:mpr/GDP growth/Percentage change on quarter a year earlier"),
     (_find("GB", "unemp", "level"), "boefc:mpr/Unemployment rate/Per cent")])
for _who, _what, _key in (("", ", median", 50), ("25", ", 25th percentile", 25), ("75", ", 75th percentile", 75)):
    _add("maps" + _who, _MAPS + _what, "poll", "1m", [(("gb.policy", "level"), f"boefc:maps/{_key}")])
_add("hmt", _HMT, "poll", "1y", [(_home("GB", "gdp"), "hmt:GDP")])
_add("hmt_q", _HMT + ", fourth quarter", "poll", "1q", [(("gb.cpi", "yoy"), "hmt:CPI (Q4 on Q4"), (_find("GB", "unemp", "level"), "hmt:LFS unemployment")])

# Croatia and its neighbours
_add("hnb", "Croatian National Bank", "official", "1y", [(x, "hnbfc:" + k) for x, k in (
    (("hr.gdp", "yoy"), "Real GDP"), (("hr.gdp.consumption", "yoy"), "Private consumption"), (("hr.gdp.government", "yoy"), "Government consumption"),
    (("hr.gdp.investment", "yoy"), "Gross fixed capital formation"), (("hr.gdp.exports", "yoy"), "Exports (goods and services)"),
    (("hr.gdp.imports", "yoy"), "Imports (goods and services)"), (("hr.cpi", "yoy"), "HICP"), (("hr.cpi.core", "yoy"), "HICP excluding food and energy"),
    (("hr.cpi.food", "yoy"), "HICP food"), (("hr.cpi.energy", "yoy"), "HICP energy"), (("hr.cpi_national", "yoy"), "CPI"), (("hr.unemp", "level"), "Unemployment rate (%)"),
    (("hr.wages.gross", "yoy"), "Nominal gross wage (rate of change, in %)"), (("hr.current_account", "level"), "Current account balance (% of GDP)"))])
_add("mnb", "Magyar Nemzeti Bank", "official", "1y", [(("hu.gdp", "yoy"), "mnbfc:GDP"), (("hu.cpi_national", "yoy"), "mnbfc:Inflation"), (("hu.unemp", "level"), "mnbfc:Unemployment rate"),
     (("hu.gov_balance", "level"), "mnbfc:ESA balance"), (("hu.current_account", "level"), "mnbfc:Current account balance")])
_add("cnb", "Czech National Bank", "official", "1y", [(("cz.gdp", "yoy"), "cnbfc:Gross domestic product (annual changes in %)"), (("cz.cpi_national", "yoy"), "cnbfc:Inflation (%)"),
     (("cz.ibor3m", "level"), "cnbfc:3M PRIBOR interest rates (%)")])

# Other central banks. The rates of the Riksbank and of Norges Bank are averages of the quarter.
_add("riksbank", "Sveriges Riksbank", "official", "1m", [(("se.cpif", "yoy"), "riksbankfc:SEMCPIFNAYNA"), (("se.cpif.core", "yoy"), "riksbankfc:SEMCPIFFEXYNA")])
_add("riksbank", "Sveriges Riksbank", "official", "1q", [(("se.policy", "level"), "riksbankfc:SEQRATENAYNA"), (("se.gdp", "yoy"), "riksbankfc:SEQGDPNAYCA"),
     (("se.unemp", "level"), "riksbankfc:SEQLABUEASA")])
_add("market", "Market prices and surveys (Riksbank)", "market", "1q", [(("se.policy", "level"), "riksbankfc:SEDMENAYNA")])
_add("norgesbank", "Norges Bank, Monetary Policy Report", "official", "1q", [(("no.policy", "level"), "norgesfc:quarter/Policy rate"), (("no.cpi_national", "yoy"), "norgesfc:quarter/CPI")])
_add("norgesbank_year", "Norges Bank, Monetary Policy Report", "official", "1y", [(_home("NO", "gdp"), "norgesfc:year/Gross domestic product (GDP)"), (("no.cpi_national", "yoy"), "norgesfc:year/CPI")])
_SNB = "Swiss National Bank, for an unchanged policy rate"
_add("snb", _SNB, "official", "1q", [(("ch.cpi_national", "yoy"), "snbfc:quarter")])
_add("snb_year", _SNB, "official", "1y", [(("ch.cpi_national", "yoy"), "snbfc:year")])
_BOC = "Bank of Canada, Monetary Policy Report"
_add("boc", _BOC, "official", "1q", [(("ca.cpi", "yoy"), "bocfc:SQP_CAN_CPI_YOY"), (_find("CA", "gdp", "yoy"), "bocfc:SQP_CAN_GDP_YOY")])
_add("boc_year", _BOC, "official", "1y", [(_home("CA", "gdp"), "bocfc:AARGG_CAN_GDP_YOY"), (("ca.cpi", "yoy"), "bocfc:AARGG_CAN_CPI_YOY")])
_FOCUS = "Focus survey (Banco Central do Brasil), median"
_add("focus", _FOCUS, "poll", "1m", [(("br.policy", "level"), "bcbfocus:Selic"), (("br.cpi", "yoy"), "bcbfocus:IPCA")])
_add("focus_year", _FOCUS, "poll", "1y", [(("br.policy", "level"), "bcbfocus:Selic"), (_home("BR", "gdp"), "bcbfocus:PIB Total")])
