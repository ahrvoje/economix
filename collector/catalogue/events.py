"""Published release names and the measures shown in their calendar plots."""
from ..model import M
from .europe import NATIONAL_CPI

SERIES, EVENTS = [], []


def link(countries, pattern, indicator, basis="level"):
    for geo in countries.split():
        series = f"{geo.lower()}.{indicator}"
        EVENTS.append(M(geo, f"(?i)^(?:{pattern})$", f"{series}.{basis}", series, basis))


link("US GB JP CH CA SE NO HU RS TR RU UA ZA BR KR EA", r".*interest rate decision|FOMC Meeting", "policy")
EVENTS += [
    M("US", r"^FOMC (Meeting )?Minutes(?: — Meeting of .*)?$", "us.fomc_minutes", None),
    M("US", r"^(?:Survey of Consumer Expectations|Consumer Confidence \(FRBNY SCE\))$", "us.survey_of_consumer_expectations", None),
    M("US", r"^(?:EIA )?Crude Oil Inventories$", "us.crude_oil_inventories", "en.us_crude_stocks", "diff"),
    M("US", r"^(?:EIA )?Natural Gas Storage(?: Change)?$", "us.natural_gas_storage", "en.us_gas_storage", "diff"),
]
link("US", r"Federal Funds Target Range Upper Bound|Federal Funds Rate", "policy.upper")
link("US", r"GDP(?: \(.*)?|Gross Domestic Product .* Release|Advance GDP q/q", "gdp", "saar")
link("US", r"Consumer Price Index|Inflation \(CPI\)|CPI m/m", "cpi", "mom")
link("US", r"Core Inflation|Core CPI m/m", "cpi.core", "mom")
link("US", r"Producer Price Index(?: \(PPI\))?|PPI m/m", "ppi", "mom")
link("US", r"Personal Income and (?:Outlays|the PCE Deflator)|PCE \(Personal Consumption Expenditures Price Index\)|PCE Price Index m/m", "pce", "mom")
link("US", r"Core PCE \(PCE ex Food & Energy\)|Core PCE Price Index m/m", "pce.core", "mom")
link("US", r"Nonfarm Payrolls|Non-Farm Employment Change|Employment Situation", "employment", "diff")
link("US", r"Average Hourly Earnings(?: m/m)?", "wages", "mom")
link("US", r"Job Openings \(JOLTS\)|JOLTS(?: Job Openings)?", "vacancies")
link("US", r"Initial (?:Jobless )?Claims|Unemployment Claims", "claims")
link("US", r"Insured Unemployment|Continuing (?:Jobless )?Claims", "claims.insured")
link("US", r"Advance Retail Sales|Retail Sales(?: m/m)?", "retail.value", "mom")
link("US", r"House Price Index \(FHFA Purchase-Only\)|HPI m/m", "hpi", "mom")
link("US", r"Housing Starts|New Residential Construction", "housing_starts")
link("US", r"Building Permits", "permits")
link("US", r"International Trade in Goods and Services|Trade Balance", "trade_balance.total")
link("US", r"Advance International Trade in Goods|Goods Trade Balance", "trade_balance")
link("US", r"Empire State Manufacturing (?:Index.*|Survey)", "bci.new_york")
link("US", r"Philadelphia Fed Manufacturing (?:Index.*|Survey)", "bci.philadelphia")
link("US", r"Michigan Consumer Survey .*|(?:Prelim|Revised) UoM Consumer Sentiment", "cci")
link("US", r"(?:G\.17 - )?Industrial Production (?:Index|and Capacity Utilization)", "ip", "mom")
link("US", r"Chicago Fed National Activity Index \(CFNAI\)", "activity.cfnai")

_COUNTRIES = "HR IT AT BA BG BE HU RO PL CZ DK FI GR SI SK ES FR DE GB AU BR CA CH CL ID IL JP KR MK MX NL NO PT SE TR ZA NZ AR EA"
link(_COUNTRIES, r"GDP(?:, .*| first quarterly estimate, UK| quarterly national accounts, UK)?|.*flash estimate GDP.*|GDP main aggregates and employment", "gdp", "yoy")
link(_COUNTRIES, r"Industrial production|Index of Production, UK", "ip", "yoy")
for _geo in _COUNTRIES.split():
    _cpi = "cpi_national" if _geo in NATIONAL_CPI or _geo in ("HR", "HU", "RO", "CH", "NO", "TR") else "cpi"
    link(_geo, r"Consumer prices(?:, .*)?|Consumer price inflation, UK|(?:Flash )?CPI y/y", _cpi, "yoy")
    if _geo == "EA":
        link(_geo, r"Flash estimate inflation euro area|Inflation \(HICP\)", "cpi", "yoy")
    if _geo != "ID":
        link(_geo, r"Unemployment(?: rate)?|UK Labour Market|Unemployment and wages", "unemp")
link("US", "Unemployment Rate", "unemp")
link("HR FR ES DE EA GB", r"Producer prices|Industrial producer prices, domestic market|Producer price inflation, UK", "ppi", "yoy")
link("HR FR ES DE EA GB NZ", r"Retail sales(?:, Great Britain)?|Retail trade", "retail", "yoy")
link("HR", "Wages", "wages.gross", "yoy")
link("HR", "Building permits", "permits.number")
link("HR", "Construction output", "construction", "yoy")
link("HR", "Employment", "employment.registered")
link("EA", "M3 Money Supply y/y|Monetary developments in the euro area", "m3", "yoy")
link("CN", "Manufacturing PMI|PMI", "pmi_mfg")
link("CN", "Non-Manufacturing PMI", "pmi_other")
link("CN", "Consumer prices|CPI y/y", "cpi_yoy")
link("CN", "Producer prices|PPI y/y", "ppi_yoy")
link("CN", "Retail sales(?: y/y)?", "retail_yoy")
link("JP", "Prelim Industrial Production m/m", "ip", "mom")
