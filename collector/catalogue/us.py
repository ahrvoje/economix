"""The US economy: prices, wages, jobs, output, spending, housing, trade, federal budget, central bank balance sheet, money, household
debt, surveys, expectations and nowcasts.

Interest rates, bonds, credit spreads, equities, currencies, commodities and the calendar are in other modules.
The free service of the Bureau of Labor Statistics (bls) permits 25 requests a day, with 25 series and 10 years in each one.
The collector batches these requests with the producer price series in commodities.py.
"""
from ..model import F, S

SERIES, FORECASTS = [], []


def add(id, name, unit, freq, agg, topic, *refs, adj="SA", **kw):
    if freq == "1m" and refs[0].startswith("bls:"):
        code = refs[0][4:].split("@")[0]
        if code == "LNS14000036":
            refs += ("metrics500:unemployment-rate",)
        elif code not in ("EIUCOCHNTOT", "LNS13025703", "LNU01073395"):
            refs += ("traderinput:" + code,)
    SERIES.append(S(id if id.startswith(("exp.", "now.")) else "us." + id, name, unit, freq, agg, topic, "US", refs, adj, **kw))


def forecast(series, short, basis, scale, method, author, ref):
    FORECASTS.append(F(f"us.{series}.{short}", f"us.{series}", basis, scale, method, author, ref))


CLOSED = "No observation for October 2025. The government shutdown stopped the survey."
ATLANTA = "Number of the Census Bureau, from the data file of the Atlanta Fed GDP model."

# ---------------------------------------------------------------- consumer prices
for _id, _name, _code, _second, _base in (
        ("", "Consumer prices", "SA0@30", "PCU_USECON", "1982-84"), (".core", "Consumer prices without food and energy", "SA0L1E@30", "PCUSLFE_USECON", "1982-84"),
        (".goods", "Goods without food and energy", "SACL1E@30", "", "1982-84"), (".services", "Services without energy", "SASLE@30", "PCUSSLE_USECON", "1982-84"),
        (".shelter", "Shelter", "SAH1@30", "", "1982-84"), (".owners_rent", "Rent that owners would pay for their homes", "SEHC@20", "", "December 1982"),
        (".rent", "Rent of homes", "SEHA@20", "", "1982-84"), (".services_ex_rent", "Services without rent of shelter", "SASL2RS@20", "", "December 1982"),
        (".food", "Food", "SAF1@30", "", "1982-84"), (".food_home", "Food at home", "SAF11@20", "", "1982-84"), (".food_away", "Food away from home", "SEFV", "", "1982-84"),
        (".energy", "Energy", "SA0E@30", "", "1982-84"), (".gasoline", "Gasoline", "SETB01@20", "", "1982-84"), (".electricity", "Electricity", "SEHF01@20", "", "1982-84"),
        (".cars_new", "New vehicles", "SETA01", "UTW_CPIDATA", "1982-84"), (".cars_used", "Used cars and trucks", "SETA02", "", "1982-84"),
        (".medical", "Medical care services", "SAM2", "", "1982-84"), (".transport", "Transport services", "SAS4", "", "1982-84"),
        (".car_insurance", "Motor vehicle insurance", "SETE", "", "1982-84"), (".airfares", "Airline fares", "SETG01", "", "1982-84"),
        (".clothing", "Clothing", "SAA", "", "1982-84"), (".furnishings", "Household furnishings and operations", "SAH3", "", "1982-84")):
    add("cpi" + _id, _name, f"index {_base}=100", "1m", "avg", "Inflation", f"bls:CUSR0000{_code}", *([f"atlantafed:InventoryRaw/{_second}"] if _second else []),
        note="" if _id in (".cars_new", ".cars_used", ".gasoline") else CLOSED)
for _id, _name, _code in (("cpi.nsa", "Consumer prices", "SA0@30"), ("cpi.core_nsa", "Consumer prices without food and energy", "SA0L1E@30")):
    add(_id, _name, "index 1982-84=100", "1m", "avg", "Inflation", f"bls:CUUR0000{_code}", adj="NSA", note="The official yearly inflation rate comes from this index. " + CLOSED)
add("cpi.nsa2010", "Consumer prices", "index 2010=100", "1m", "avg", "Inflation", "bis:WS_LONG_CPI/M.US.628",
    "imf:IMF.STA,CPI/USA.CPI._T.IX.M?startPeriod=1980&detail=dataonly", adj="NSA", note="Both sources use the BLS consumer price index. " + CLOSED)

# ---------------------------------------------------------------- prices of consumer spending (PCE), the target of the central bank
for _id, _name, _code in (
        ("", "Prices of consumer spending, PCE", "DPCERG"), (".core", "PCE prices without food and energy", "DPCCRG"), (".goods", "PCE prices, goods", "DGDSRG"),
        (".durables", "PCE prices, durable goods", "DDURRG"), (".services", "PCE prices, services", "DSERRG"),
        (".supercore", "PCE prices, services without energy and housing", "IA001260"), (".housing", "PCE prices, housing", "DHSGRG"),
        (".food", "PCE prices, food at home", "DFXARG"), (".energy", "PCE prices, energy", "DNRGRG"),
        (".market_core", "PCE prices without food and energy, market prices only", "DPCXRG")):
    add("pce" + _id, _name, "index 2017=100", "1m", "avg", "Inflation", f"bea:M/{_code}", f"dbnomics:BEA/NIPA-T20804/{_code}-M")
add("gdp_deflator", "GDP price index", "index 2017=100", "1q", "avg", "Inflation", "bea:Q/A191RG", "dbnomics:BEA/NIPA-T10104/A191RG-Q")

# ---------------------------------------------------------------- underlying inflation, measured by the regional Feds
for _id, _name, _ref, _note in (
        ("cpi_yoy.median", "Median CPI inflation, yearly change", "clevelandfed:median/mediancpi", ""),
        ("cpi_yoy.trimmed", "Trimmed mean CPI inflation, yearly change", "clevelandfed:median/trimmedmeancpi", "The items with the largest and the smallest price changes are left out."),
        ("cpi_yoy.sticky", "Core sticky-price CPI, yearly change", "atlantafed:sticky/Core Sticky CPI, 12mo", "Only items with prices that change rarely."),
        ("cpi_yoy.flexible", "Flexible-price CPI, yearly change", "atlantafed:sticky/Flexible CPI, 12mo", "Only items with prices that change often."),
        ("pce_yoy.trimmed", "Trimmed mean PCE inflation, yearly change", "dallasfed:pce/12-month", ""),
        ("pce_saar.trimmed", "Trimmed mean PCE inflation, last 6 months at an annual rate", "dallasfed:pce/6-month", ""),
        ("pce_yoy.trend", "Multivariate core trend of PCE inflation", "nyfed_econ:mct", "Central estimate of a model of the New York Fed.")):
    add(_id, _name, "%", "1m", "avg", "Inflation", _ref, note=_note)
for _id, _name in (("Demand-driven Inflation", "demand"), ("Supply-driven Inflation", "supply"), ("Ambiguous", "unclear causes")):
    add(f"pce_contrib.{_name.split()[0]}", f"Part of core PCE inflation from {_name}", "percentage points", "1m", "avg", "Inflation", f"sffed_pce:{_id} (core, y/y)",
        note="The three parts add up to the yearly change of core PCE prices.")

# ---------------------------------------------------------------- producer, import and export prices
for _id, _name, _code, _base in (
        ("ppi", "Producer prices, final demand", "WPSFD4@20", "November 2009"), ("ppi.core", "Producer prices, final demand without food and energy", "WPSFD49104@20", "April 2010"),
        ("ppi.core_trade", "Producer prices, final demand without food, energy and trade services", "WPSFD49116@20", "August 2013"),
        ("ppi.goods", "Producer prices, goods for final demand", "WPSFD41@20", "November 2009"), ("ppi.services", "Producer prices, services for final demand", "WPSFD42@20", "November 2009")):
    add(_id, _name, f"index {_base}=100", "1m", "avg", "Inflation", "bls:" + _code)
add("ppi.intermediate", "Producer prices, processed goods for companies", "index 1982=100", "1m", "avg", "Inflation", "bls:WPSID61@30", "atlantafed:InventoryRaw/PC1_PPI")
for _id, _name, _code, _base in (
        ("import_prices", "Import prices", "EIUIR@30", "2000"), ("import_prices.core", "Import prices without fuels", "EIUIREXFUELS@20", "December 2001"),
        ("import_prices.cn", "Import prices, goods from China", "EIUCOCHNTOT@20", "December 2003"), ("export_prices", "Export prices", "EIUIQ@20", "2000")):
    add(_id, _name, f"index {_base}=100", "1m", "avg", "Inflation", "bls:" + _code, adj="NSA", note="Import duties are not included." if "import" in _id else "")

# ---------------------------------------------------------------- wages and labour cost
add("wages", "Average hourly earnings, private companies", "USD an hour", "1m", "avg", "Inflation", "bls:CES0500000003@20")
add("wages.real", "Average hourly earnings, private companies, at constant prices", "USD an hour, prices of 1982-84", "1m", "avg", "Inflation", "bls:CES0500000013", note=CLOSED)
for _id, _name in (("Overall", "Median wage growth of persons"), ("Job Switcher", "Median wage growth of persons who changed job"), ("Job Stayer", "Median wage growth of persons who stayed in their job")):
    add("wages_yoy." + {"Overall": "tracker", "Job Switcher": "switchers", "Job Stayer": "stayers"}[_id], _name, "%", "1m", "avg", "Inflation", f"atlantafed:wages/{_id}",
        note="Atlanta Fed Wage Growth Tracker, mean of 3 months. October 2026 does not exist, because the survey of October 2025 was not made.")
add("wages_yoy.posted", "Wages in job advertisements, yearly change", "fraction (0.01 = 1 %)", "1m", "avg", "Inflation", "indeed:wages/US", adj="NSA",
    note="Indeed wage tracker, mean of 3 months. The publisher gives a fraction.")
add("labour_cost", "Employment Cost Index, wages and benefits", "index December 2005=100", "1q", "avg", "Inflation", "bls:CIS1010000000000I@30")
add("labour_cost.wages", "Employment Cost Index, wages in private companies", "index December 2005=100", "1q", "avg", "Inflation", "bls:CIS2020000000000I@20")
add("labour_cost.wages.nsa", "Employment Cost Index, wages in private companies", "index December 2005=100", "1q", "avg", "Inflation",
    "bls:CIU2020000000000I@20", "metrics500:employment-cost-index", adj="NSA")
add("productivity", "Output per hour, companies without farms", "index 2017=100", "1q", "avg", "Economic activity", "bls:PRS85006093@30", "datahub:output_per_hour")
add("ulc", "Unit labour cost, companies without farms", "index 2017=100", "1q", "avg", "Inflation", "bls:PRS85006113@30", "datahub:unit_labor_costs")
add("labour_share", "Share of labour in output, companies without farms", "index 2017=100", "1q", "avg", "Economic activity",
    "bls:PRS85006173@30", "datahub:labour_share_index_2017", note="The backup file covers the period up to 2026 Q3.")

# ---------------------------------------------------------------- jobs, from the survey of companies
for _id, _name, _code, _second in (
        ("", "Employees, without farms", "0000000001@30", "LANAGRA@USECON"), (".private", "Employees, private companies", "0500000001@30", "LAPRIVA@USECON"),
        (".government", "Employees, government", "9000000001@20", ""), (".federal", "Employees, federal government", "9091000001", "LAFGOVA@USECON"),
        (".manufacturing", "Employees, manufacturing", "3000000001@30", "LAMANUA@USECON"), (".construction", "Employees, construction", "2000000001@20", "LACONSA@USECON"),
        (".retail", "Employees, retail trade", "4200000001", "LARTRDA@USECON"), (".transport", "Employees, transport and warehouses", "4300000001", ""),
        (".information", "Employees, information", "5000000001", ""), (".finance", "Employees, finance and real estate", "5500000001", "LAFIREA@USECON"),
        (".professional", "Employees, professional and business services", "6000000001", "LAPBSVA@USECON"), (".health", "Employees, health care and social assistance", "6562000001", ""),
        (".leisure", "Employees, leisure and hotels", "7000000001", "LALEIHA@USECON"), (".temporary", "Employees, temporary help services", "6056132001@20", "")):
    add("employment" + _id, _name, "thousand persons", "1m", "avg", "Economic activity", "bls:CES" + _code, *([f"atlantafed:MonthlyLevels/{_second}"] if _second else []))
add("employment.software", "Employees, design of computer systems and software", "thousand persons", "1m", "avg", "Economic activity", "atlantafed:MonthlyLevels/LAP15A@USECON",
    note="Number of the Bureau of Labor Statistics, from the data file of the Atlanta Fed GDP model.")
add("employment.breadth", "Industries that add jobs, diffusion index", "index, 50=no change", "1m", "avg", "Economic activity", "bls:CES0500000021@20")
add("hours", "Average working week, private companies", "hours", "1m", "avg", "Economic activity", "bls:CES0500000002@20")
add("hours.total", "Total hours worked, private companies", "index 2007=100", "1m", "avg", "Economic activity", "bls:CES0500000016@20")

# ---------------------------------------------------------------- labour market, from the survey of households and other sources
add("unemp", "Unemployment rate", "%", "1m", "avg", "Economic activity", "bls:LNS14000000@30", "oecd:OECD.SDD.STES,DSD_KEI@DF_KEI/USA.M.UNEMP.PT_LF._T.Y._Z", note=CLOSED)
for _id, _name, _unit, _code in (
        ("unemp.u6", "Unemployed and underemployed persons, U6", "%", "13327709@30"), ("unemp.age20_24", "Unemployment rate, age 20 to 24", "%", "14000036@20"),
        ("unemp.graduates", "Unemployment rate, age 25 and more with a university degree", "%", "14027662@20"), ("unemployed", "Unemployed persons", "thousand persons", "13000000@20"),
        ("unemployed.long", "Share of the unemployed without a job for 27 weeks or more", "%", "13025703"), ("unemployed.lost_job", "Persons who lost a permanent job", "thousand persons", "13026638"),
        ("part_time", "Persons who work part-time but want full-time work", "thousand persons", "12032194"), ("participation", "Labour force participation rate", "%", "11300000@30"),
        ("participation.prime", "Labour force participation rate, age 25 to 54", "%", "11300060@30"), ("employment_rate.prime", "Share of persons with a job, age 25 to 54", "%", "12300060@30")):
    add(_id, _name, _unit, "1m", "avg", "Economic activity", "bls:LNS" + _code, note=CLOSED)
add("labour_force.foreign_born", "Labour force, persons born in other countries", "thousand persons", "1m", "avg", "Economic activity", "bls:LNU01073395", adj="NSA", note=CLOSED)
for _id, _name, _unit, _code in (("vacancies", "Job openings", "thousand", "JOL@30"), ("vacancy_rate", "Job openings as a share of all jobs", "%", "JOR"), ("hire_rate", "Hires as a share of all jobs", "%", "HIR"),
                                 ("quit_rate", "Employees who quit as a share of all jobs", "%", "QUR@30"), ("layoff_rate", "Layoffs as a share of all jobs", "%", "LDR")):
    add(_id, _name, _unit, "1m", "avg", "Economic activity", f"bls:JTS000000000000000{_code}")
for _id, _name, _key in (("claims", "New claims for unemployment benefits", "initial"), ("claims.insured", "Persons who receive unemployment benefits", "insured")):
    add(_id, _name, "thousand", "1w", "avg", "Economic activity", f"dol:{_key}", note="The free release has the last 54 weeks only.")
add("claims.month", "New claims for unemployment benefits, mean of the last 4 weeks of the month", "thousand", "1m", "avg", "Economic activity", "atlantafed:MonthlyLevels/WeeklyClaims",
    note="Numbers of the Department of Labor, from the data file of the Atlanta Fed GDP model.")
add("job_postings", "Job advertisements on Indeed", "index 2020-02-01=100", "1d", "avg", "Economic activity", "indeed:postings/US", note="The publisher renews the file only once or twice in a month.")
for _id, _name, _key in (("hire_rate", "Hiring rate of unemployed workers", "hiring_rate_uw"), ("layoff_rate", "Layoffs and other separations as a share of jobs", "layoffs_other_seps")):
    add("now.us." + _id, _name, "%", "1m", "avg", "Forecasts", f"chicagofed_econ:labor/{_key}", note="Chicago Fed estimate from private and official data, before the official numbers.")

# ---------------------------------------------------------------- GDP: real values, seasonally adjusted at an annual rate
for _id, _name, _code in (
        ("", "Real GDP", "A191RX"), (".consumption", "Real consumption of households", "DPCERX"), (".investment", "Real fixed investment, private", "A007RX"),
        (".capex", "Real fixed investment of companies", "A008RX"), (".equipment", "Real investment in equipment", "Y033RX"), (".intellectual", "Real investment in software, research and other intellectual property", "Y001RX"),
        (".structures", "Real investment in business structures", "B009RX"), (".housing", "Real investment in housing", "A011RX"), (".stocks", "Real change in private inventories", "A014RX"),
        (".government", "Real government consumption and investment", "A822RX"), (".federal", "Real federal consumption and investment", "A823RX"), (".defence", "Real defence spending", "A824RX"),
        (".states", "Real state and local consumption and investment", "A829RX"), (".exports", "Real exports of goods and services", "A020RX"), (".imports", "Real imports of goods and services", "A021RX")):
    add("gdp" + _id, _name, "USD mn, prices of 2017, annual rate", "1q", "avg", "Economic activity", f"bea:Q/{_code}", *([f"dbnomics:BEA/NIPA-T10106/{_code}-Q"] if _id != ".stocks" else []),
        **({"tol": 0.02, "note": "The second source can have the estimate before the last revision."} if _id not in ("", ".stocks") else {}))
add("gdp.private_demand", "Real final sales to private domestic buyers", "USD mn, prices of 2017, annual rate", "1q", "avg", "Economic activity", "bea:Q/LB000003",
    note="Consumption and fixed investment only. The central bank uses it as a signal of basic demand.")
add("gdi", "Real gross domestic income", "USD mn, prices of 2017, annual rate", "1q", "avg", "Economic activity", "bea:Q/A261RX")
_money = "USD mn, annual rate"
add("gdp.nominal", "GDP at current prices", _money, "1q", "avg", "Economic activity", "bea:Q/A191RC", "dbnomics:BEA/NIPA-T10105/A191RC-Q")
add("profits", "Corporate profits before tax, adjusted", _money, "1q", "avg", "Economic activity", "bea:Q/A051RC", note="With adjustments for the value of inventories and for depreciation.")
for _id, _name, _code in (
        ("capex.computers", "Investment in computers", "B935RC"), ("capex.software", "Investment in software", "B985RC"), ("capex.data_centres", "Construction of data centres", "LA001282"),
        ("capex.factories", "Construction of factories", "C307RC"), ("capex.power", "Construction of power facilities", "W028RC"), ("capex.research", "Investment in research and development", "Y006RC"),
        ("imports.computers", "Imports of computers and parts", "B852RC"), ("imports.semiconductors", "Imports of semiconductors", "LA001145"), ("imports.cars", "Imports of motor vehicles and parts", "B651RC"),
        ("imports.medicines", "Imports of medicines", "LA001160"), ("exports.petroleum", "Exports of petroleum and products", "LA000006"), ("exports.aircraft", "Exports of civil aircraft, engines and parts", "B688RC")):
    add(_id, _name, _money, "1q", "avg", "Economic activity", f"bea:Q/{_code}")
add("output_gap", "Output gap", "% of potential GDP", "1q", "avg", "Economic activity", "cbo:historical_economic/quarterly/output_gap",
    note="Estimate of the Congressional Budget Office in its yearly report. The later quarters are its forecast.")
add("unemp.natural", "Natural rate of unemployment", "%", "1q", "avg", "Economic activity", "cbo:historical_economic/quarterly/noncyclical_rate_of_unemployment",
    note="Estimate of the Congressional Budget Office in its yearly report. The later quarters are its forecast.")

# ---------------------------------------------------------------- industry
for _id, _name, _code in (
        ("", "Industrial production", "B50001"), (".manufacturing", "Production of manufacturing", "B00004"),
        (".mining", "Production of mines and oil fields", "G21"), (".utilities", "Production of electricity and gas utilities", "G2211A2"),
        (".high_tech", "Production of computers, communications equipment and semiconductors", "HITEK2"), (".semiconductors", "Production of semiconductors and parts", "G3344"),
        (".computers", "Production of computers", "G3341"), (".cars", "Production of motor vehicles and parts", "G3361T3"), (".aircraft", "Production of aircraft and space products", "G3364"),
        (".chemicals", "Production of chemicals", "G325"), (".metals", "Production of basic metals", "G331"), (".business_equipment", "Production of business equipment", "B52100"),
        (".defence", "Production of defence and space equipment", "B52300"), (".consumer_goods", "Production of consumer goods", "B51000")):
    add("ip" + _id, _name, "index 2022=100", "1m", "avg", "Economic activity", f"frb:G17/IP.{_code}.S", *([f"dbnomics:FED/G17_IP_MAJOR_INDUSTRY_GROUPS/IP.{_code}.S"] if _id in ("", ".manufacturing") else []))
for _id, _name, _code in (("", "Capacity utilisation of industry", "B50001"), (".manufacturing", "Capacity utilisation of manufacturing", "B00004"),
                          (".semiconductors", "Capacity utilisation of semiconductor makers", "G3344"), (".high_tech", "Capacity utilisation of high-tech industries", "HITEK2")):
    add("capacity_use" + _id, _name, "%", "1m", "avg", "Economic activity", f"frb:G17/CAPUTL.{_code}.S", *([f"dbnomics:FED/G17_CAPUTL/CAPUTL.{_code}.S"] if _id in ("", ".manufacturing") else []))
add("car_production", "Cars and light trucks assembled", "mn vehicles, annual rate", "1m", "avg", "Economic activity", "frb:G17/MVA.AUTLTT.S")
for _id, _name, _key, _agg in (("orders", "New orders for durable goods", "NMODG", "sum"), ("shipments", "Shipments of durable goods", "NMSDG", "sum"), ("inventories.manufacturing", "Inventories of durable goods makers", "NMIDG", "last"),
                               ("inventories.wholesale", "Inventories of wholesalers", "NWIH", "last"), ("inventories.retail", "Inventories of retailers without car dealers", "NRIXM", "last")):
    add(_id, _name, "USD mn", "1m", _agg, "Economic activity", f"atlantafed:InventoryRaw/{_key}_USECON", note=ATLANTA)
add("business_sales", "Real sales of manufacturers, wholesalers and retailers", "USD mn, prices of 2017", "1m", "sum", "Economic activity", "bea:M/KPMT")
add("inventory_ratio", "Inventories in months of sales, all companies that make or sell goods", "months of sales", "1m", "avg", "Economic activity", "bea:M/RMT", note="At constant prices.")

# ---------------------------------------------------------------- households: income, spending, retail
_real = "USD mn, prices of 2017, annual rate"
for _id, _name, _unit, _code in (
        ("income", "Personal income", _money, "A065RC"), ("income.real", "Real disposable income", _real, "A067RX"), ("income.real_ex_transfers", "Real personal income without government transfers", _real, "W875RX"),
        ("income.interest_paid", "Interest paid by households, without mortgages", _money, "B069RC"), ("spending", "Consumer spending", _money, "DPCERC"), ("spending.real", "Real consumer spending", _real, "DPCERX"),
        ("spending.real_goods", "Real consumer spending on goods", _real, "DGDSRX"), ("spending.real_services", "Real consumer spending on services", _real, "DSERRX"),
        ("saving_rate", "Saving rate of households, share of disposable income", "%", "A072RC")):
    add(_id, _name, _unit, "1m", "avg", "Economic activity", f"bea:M/{_code}")
add("retail", "Retail sales volume", "index 2015=100", "1m", "avg", "Economic activity", "oecd:OECD.SDD.STES,DSD_KEI@DF_KEI/USA.M.TOVM.IX.G47.Y._Z")
for _id, _name, _key in (("value", "Retail sales, without restaurants", "InventoryRaw/NRS_USECON"), ("cars", "Sales of car dealers and parts shops", "InventoryRaw/NRSI1_USECON"),
                         ("core", "Sales of shops and restaurants, without cars, fuel and building materials", "ConsMonthlyLevels/NRSXMI47_USECON"), ("restaurants", "Sales of restaurants and bars", "ConsMonthlyLevels/NRSV2_USECON")):
    add("retail." + _id, _name, "USD mn", "1m", "sum", "Economic activity", f"atlantafed:{_key}", note=ATLANTA)
add("now.us.retail", "Sales of shops and restaurants without cars, 4 values a month", "USD mn a month", "1w", "avg", "Forecasts", "chicagofed_econ:carts/Weekly Index of Retail Trade",
    note="Chicago Fed estimate from card payments and other private data. Published twice a month.")
add("car_sales", "Sales of cars and light trucks", "mn vehicles, annual rate", "1m", "avg", "Economic activity", "bea_files:vehicles/Light Total")
add("truck_sales", "Sales of heavy trucks", "mn vehicles, annual rate", "1m", "avg", "Economic activity", "atlantafed:MonthlyLevels/TSHSU@USNA",
    note="Number of the Bureau of Economic Analysis, from the data file of the Atlanta Fed GDP model.")
add("air_passengers", "Passengers at airport security checks", "persons a day", "1d", "avg", "Economic activity", "tsa:passengers", adj="NSA")

# ---------------------------------------------------------------- activity indices
add("activity.cfnai", "Chicago Fed National Activity Index", "index, 0=average growth", "1m", "avg", "Economic activity", "chicagofed_econ:cfnai/CFNAI")
add("activity.cfnai_3m", "Chicago Fed National Activity Index, mean of 3 months", "index, 0=average growth", "1m", "avg", "Economic activity", "chicagofed_econ:cfnai/CFNAI_MA3",
    note="Below -0.70 after a period of growth, a recession is probable.")
add("activity.daily", "Aruoba-Diebold-Scotti index of business conditions", "index, 0=average growth", "1d", "avg", "Economic activity", "philadelphiafed:ads", note="Philadelphia Fed, updated each week.")
add("activity.weekly", "Weekly Economic Index, scaled to the yearly growth of real GDP", "%", "1w", "avg", "Economic activity", "dallasfed:wei")

# ---------------------------------------------------------------- housing
for _id, _name, _unit, _key in (
        ("housing_starts", "Housing starts", "thousand homes, annual rate", "HST"), ("housing_starts.single", "Housing starts, single-family houses", "thousand homes, annual rate", "HST1"),
        ("permits", "Building permits for homes", "thousand homes, annual rate", "HPT"), ("home_sales.new", "Sales of new single-family houses", "thousand homes, annual rate", "HN1US"),
        ("home_supply.new", "New houses for sale, in months of sales", "months of sales", "HN1MT")):
    add(_id, _name, _unit, "1m", "avg", "Economic activity", f"atlantafed:MonthlyLevels/{_key}@USECON", note=ATLANTA)
add("home_stock.new", "New houses for sale", "thousand homes", "1m", "last", "Economic activity", "atlantafed:MonthlyLevels/HN1SUS@USECON", note=ATLANTA)
add("construction", "Construction output", "index 2015=100", "1m", "avg", "Economic activity", "oecd:OECD.SDD.STES,DSD_KEI@DF_KEI/USA.M.PRVM.IX.F.Y._Z",
    note="It follows the amount of money spent on construction, so it includes the rise of building prices.")
add("hpi", "House prices, purchases only", "index January 1991=100", "1m", "avg", "Economic activity", "fhfa:traditional/purchase-only/monthly/USA/index_sa",
    note="Published about 2 months after the end of the month. This product uses FHFA Data but is neither endorsed nor certified by FHFA.")
add("home_affordability", "Affordability of homes for a median household", "index, 100=affordable", "1m", "avg", "Economic activity", "atlantafed:affordability/Affordability Index", adj="NSA",
    note="Atlanta Fed, from house prices, income, mortgage rates, taxes and insurance. Published about 3 months after the month.")
add("loan_rate_house", "Mortgage rate, 30 years fixed, average prime offer", "%", "1w", "last", "Credit", "cfpb:30", adj="",
    note="Includes the points that a borrower pays, so it is a little higher than the rate of the Freddie Mac survey.")

# ---------------------------------------------------------------- external trade
_CUSTOMS = "The second source uses the customs basis. A difference of about 1 % is normal."
for _id, _name, _key, _second in (
        ("exports", "Exports of goods", "Exports/Goods", "TMXA_USINT"), ("imports", "Imports of goods", "Imports/Goods", "TMMCA_USINT"), ("trade_balance", "Trade balance, goods", "Balance/Goods", ""),
        ("exports.services", "Exports of services", "Exports/Services", ""), ("imports.services", "Imports of services", "Imports/Services", ""),
        ("trade_balance.services", "Trade balance, services", "Balance/Services", ""), ("trade_balance.total", "Trade balance, goods and services", "Balance/Total", "")):
    add(_id, _name, "USD mn", "1m", "sum", "Economic activity", f"bea_files:trade/{_key}", *([f"atlantafed:InventoryRaw/{_second}"] if _second else []),
        **({"tol": 0.02, "note": _CUSTOMS} if _second else {}))
add("exports.travel", "Spending of foreign visitors", "USD mn", "1m", "sum", "Economic activity", "bea_files:services/Travel")
add("current_account", "Current account balance", "% of GDP", "1q", "avg", "Economic activity", "oecd:OECD.SDD.STES,DSD_KEI@DF_KEI/USA.Q.CA_GDP.PT_B1GQ._T.Y._Z",
    note="Published about 3 months after the end of the quarter.")
add("current_account.usd", "Current account balance, national accounts", _money, "1q", "avg", "Economic activity", "bea:Q/A124RC")
for _p, _name, _code in (("cn", "China", "CHN"), ("mx", "Mexico", "MEX"), ("ca", "Canada", "CAN"), ("eu", "the EU", "G998")):      # imports by partner: strat.us.imports_from
    add(f"exports.{_p}", f"Exports of goods to {_name}", "USD", "1m", "sum", "Economic activity", f"imf:IMF.STA,IMTS/USA.XG_FOB_USD.{_code}.M", adj="NSA",
        note="The IMF publishes trade by partner about 3 to 4 months after the month.")

# ---------------------------------------------------------------- federal budget and debt
_fed = dict(adj="NSA")
add("receipts", "Federal receipts", "USD", "1m", "sum", "Public finance", "fiscaldata:mts_table_4/Total -- Receipts/current_month_net_rcpt_amt", **_fed)
add("outlays", "Federal outlays", "USD", "1m", "sum", "Public finance", "fiscaldata:mts_table_5/Total Outlays/current_month_net_outly_amt", **_fed)
add("budget_balance", "Federal budget balance", "USD", "1m", "sum", "Public finance", "fiscaldebt:deficit", **_fed)
for _id, _name, _row in (      # customs duties and defence: strat.us.customs_net, strat.us.defence_outlays
        ("receipts.income_tax", "Federal receipts, tax on personal income", "Individual Income Taxes"), ("receipts.corporate_tax", "Federal receipts, tax on corporate income", "Corporation Income Taxes"),
        ("outlays.interest", "Federal outlays, net interest", "Net Interest"), ("outlays.pensions", "Federal outlays, Social Security", "Social Security"),
        ("outlays.medicare", "Federal outlays, Medicare", "Medicare"), ("outlays.health", "Federal outlays, health", "Health")):
    add(_id, _name, "USD", "1m", "sum", "Public finance", f"fiscaldata:mts_table_9/{_row}/current_month_rcpt_outly_amt", note="After refunds." if "receipts" in _id else "", **_fed)
add("receipts.social", "Federal receipts, social insurance", "USD", "1m", "sum", "Public finance", "fiscaldata:mts_table_4/Total -- Social Insurance and Retirement Receipts/current_month_net_rcpt_amt", **_fed)
add("debt", "Federal debt", "USD", "1d", "last", "Public finance", "fiscaldebt:debt/tot_pub_debt_out_amt", "debtdirect:totalDebt", adj="")
add("debt.public", "Federal debt held by the public", "USD", "1d", "last", "Public finance", "fiscaldebt:debt/debt_held_public_amt", "debtdirect:publicDebt", adj="")
add("debt.interest_rate", "Average interest rate of the marketable federal debt", "%", "1m", "last", "Public finance", "fiscaldebt:rate/Total Marketable", adj="")
for _id, _name, _row in (("bills", "bills", "Bills"), ("notes", "notes", "Notes"), ("bonds", "bonds", "Bonds"), ("tips", "inflation-protected securities", "Treasury Inflation-Protected Securities")):
    add("debt." + _id, f"Federal debt in Treasury {_name}", "USD mn", "1m", "last", "Public finance", f"fiscaldebt:mspd/{_row}", adj="")
add("treasury_cash", "Cash of the Treasury at the central bank", "USD mn", "1d", "last", "Public finance", "fiscaldebt:cash", adj="")
_year = "Federal government only. The fiscal year ends on 30 September."
for _id, _name, _var in (
        ("gov_debt", "Federal debt held by the public", "debt_held_by_public_gdp_share"), ("gov_balance", "Federal budget balance", "deficit_total_gdp_share"), ("gov_interest", "Federal net interest payments", "outlays_net_interest_gdp_share"),
        ("gov_revenue", "Federal revenue", "revenues_gdp_share"), ("gov_spending", "Federal spending", "outlays_gdp_share")):
    add(_id, _name, "% of GDP", "1y", "last", "Public finance", f"cbo:historical_budget/annual_fy/{_var}", adj="",
        note=_year + (" The forecast is without the effect of weekends on the payment dates." if _id in ("gov_balance", "gov_spending") else ""))

# ---------------------------------------------------------------- central bank balance sheet, money, credit of households
for _id, _name, _code in (      # items of foreign central banks: us.fed_foreign
        ("cb_assets", "Federal Reserve total assets", "RESPPMA"), ("cb_treasuries", "Federal Reserve, Treasury securities", "RESPPALGUO"), ("cb_mbs", "Federal Reserve, mortgage bonds", "RESPPALGASMO"),
        ("cb_lending", "Federal Reserve loans to banks", "RESPPALD"), ("bank_reserves", "Reserves of banks at the Federal Reserve", "RESH4R"), ("reverse_repo", "Reverse repo with money funds and others", "RESPPLLRD"),
        ("gov_deposits", "Treasury account at the Federal Reserve", "RESPPLLDT"), ("cb_losses", "Federal Reserve payments to the Treasury (minus: losses to recover)", "RESPPLLOP")):
    add(_id, _name, "USD mn", "1w", "last", "Central banks", f"frb:H41/{_code}_N.WW", f"dbnomics:FED/H41/{_code}_N.WW", adj="NSA")
add("m2", "Money supply M2", "USD bn", "1m", "last", "Credit", "frb:H6/M2.M", "dbnomics:FED/H6_H6_M2/M2.M")
for _id, _name, _code in (("", "Consumer credit", "DTCTL"), (".cards", "Consumer credit, mainly credit cards (revolving)", "DTCTLR"), (".other", "Consumer credit, cars, students and other (nonrevolving)", "DTCTLN")):
    add("consumer_credit" + _id, _name, "USD mn", "1m", "last", "Credit", f"frb:G19/{_code}.M")
_nyfed = dict(adj="NSA", note="New York Fed Consumer Credit Panel.")
for _id, _name, _col in (("", "Debt of households", "Total"), (".mortgages", "Debt of households, mortgages", "Mortgage"), (".cards", "Debt of households, credit cards", "Credit Card"),
                         (".cars", "Debt of households, car loans", "Auto Loan"), (".students", "Debt of households, student loans", "Student Loan")):
    add("household_debt" + _id, _name, "USD tn", "1q", "last", "Credit", f"nyfed_econ:debt/Total Debt Balance/{_col}", **_nyfed)
for _id, _name, _col in (("", "all loans", "ALL"), (".mortgages", "mortgages", "MORTGAGE"), (".cards", "credit cards", "CC"), (".cars", "car loans", "AUTO"), (".students", "student loans", "STUDENT LOAN")):
    add("household_arrears" + _id, f"Loans that become 90 days late, yearly rate, {_name}", "% of balance", "1q", "last", "Credit", f"nyfed_econ:debt/New Seriously Delinquent/{_col}", **_nyfed)
for _id, _name, _col in (("bankruptcies.persons", "Persons with a new bankruptcy", "bankruptcy"), ("foreclosures", "Persons with a new foreclosure", "foreclosure")):
    add(_id, _name, "thousand persons", "1q", "sum", "Credit", f"nyfed_econ:debt/Number of Consumers/{_col}", **_nyfed)
for _id, _name, _unit, _code in (("household_wealth", "Net worth of households", "USD mn", "FL152090005"), ("household_wealth.ratio", "Net worth of households, share of yearly disposable income", "%", "FL152090006"),
                                 ("household_wealth.equities", "Equities as a share of the financial assets of households, direct and through funds", "%", "FL153064486")):
    add(_id, _name, _unit, "1q", "last", "Credit", f"dbnomics:FED/Z1/{_code}.Q", adj="NSA", note="Financial accounts of the Federal Reserve Board, with nonprofit organisations.")

# ---------------------------------------------------------------- surveys of companies by the regional Feds, and of consumers
for _id, _name, _topic, *_refs in (
        ("", "activity", "Economic activity", "empire/GACDISA", "mbos/GAC", "tmos/bact"), (".orders", "new orders", "Economic activity", "empire/NOCDISA", "mbos/NOC", "tmos/vnwo"),
        (".jobs", "employees", "Economic activity", "empire/NECDISA", "mbos/NEC", "tmos/nemp"), (".capex", "investment plans", "Economic activity", "empire/CEFDISA", "mbos/CEF", "tmos/fcexp"),
        (".costs", "prices paid", "Inflation", "empire/PPCDISA", "mbos/PPC", "tmos/prm"), (".prices", "selling prices", "Inflation", "empire/PRCDISA", "mbos/PRC", "tmos/pfg")):
    for _place, _long, _source, _ref in zip(("new_york", "philadelphia", "dallas"), ("New York", "Philadelphia", "Texas"), ("nyfed_econ", "philadelphiafed", "dallasfed"), _refs):
        add(f"bci.{_place}{_id}", f"Factories, {_long}: {_name}", "balance of answers", "1m", "avg", _topic, f"{_source}:{_ref}")
add("bci.richmond", "Factories, Richmond: composite", "balance of answers", "1m", "avg", "Economic activity", "richmondfed:sa_mfg_composite")
for _id, _name, _topic, *_refs in (("", "activity", "Economic activity", "services/BACDINA", "nbos/gabndif_sa", "tssos/bact"), (".costs", "prices paid", "Inflation", "services/PPCDINA", "nbos/ppbndif_sa", "tssos/inp"),
                                   (".prices", "selling prices", "Inflation", "services/PRCDINA", "nbos/prbndif_sa", "tssos/sell")):
    for _place, _long, _source, _ref in zip(("new_york", "philadelphia", "dallas"), ("New York", "Philadelphia", "Texas"), ("nyfed_econ", "philadelphiafed", "dallasfed"), _refs):
        add(f"bci_services.{_place}{_id}", f"Services, {_long}: {_name}", "balance of answers", "1m", "avg", _topic, f"{_source}:{_ref}", adj="NSA" if _place == "new_york" else "SA")
add("bci_services.richmond", "Services, Richmond: sales", "balance of answers", "1m", "avg", "Economic activity", "richmondfed:sa_svc_revs_sales_c")
_MICHIGAN = "University of Michigan. The terms permit internal use only: remove this series if other people get access to the dashboard."
for _id, _name, _key in (("cci", "Consumer sentiment", "ICS"), ("cci.current", "Consumer sentiment, present conditions", "ICC"), ("cci.expectations", "Consumer sentiment, expectations", "ICE")):
    add(_id, _name, "index 1966Q1=100", "1m", "avg", "Economic activity", f"umich:{_key}", adj="NSA", note=_MICHIGAN)

# ---------------------------------------------------------------- expectations
for _id, _name, _key in (("umich_1y", "Consumers: inflation in the next year, Michigan survey", "PX1"), ("umich_5y", "Consumers: yearly inflation in the next 5 to 10 years, Michigan survey", "PX5")):
    add("exp.us." + _id, _name, "%", "1m", "avg", "Inflation", f"umich:{_key}", adj="NSA", note=_MICHIGAN)
_SCE = "Survey of Consumer Expectations, New York Fed."
for _id, _name, _key, _topic in (
        ("infl_1y", "inflation in 1 year, median", "Inflation expectations/Median one-year ahead expected inflation rate", "Inflation"),
        ("infl_3y", "inflation in 3 years, median", "Inflation expectations/Median three-year ahead expected inflation rate", "Inflation"),
        ("infl_5y", "inflation in 5 years, median", "Inflation expectations/Median five-year ahead expected inflation rate", "Inflation"),
        ("hpi", "growth of house prices in the next year, median", "Home price expectations/Median expected home price change", "Economic activity"),
        ("rent", "growth of rents in the next year, median", "Commodity expectations/Rent", "Inflation"),
        ("wages", "growth of own earnings in the next year, median", "Earnings growth/Median expected earnings growth", "Inflation"),
        ("spending", "growth of own spending in the next year, median", "HH Spending Change/Median", "Economic activity"),
        ("unemp", "probability of higher unemployment in a year", "Unemployment Expectations/Mean probability", "Economic activity"),
        ("job_loss", "probability to lose the job in the next year", "Job separation expectation/Mean probability of losing a job", "Economic activity"),
        ("job_find", "probability to find a new job in 3 months after a job loss", "Job finding expectations/Mean probability", "Economic activity"),
        ("late_payment", "probability to miss a debt payment in the next 3 months", "Delinquency expectations/Mean probability", "Credit")):
    add("exp.us.sce_" + _id, f"Consumers: {_name}", "%", "1m", "avg", _topic, f"nyfed_econ:consumers/{_key}", adj="NSA", note=_SCE)
add("exp.us.companies_costs", "Companies: growth of unit costs in the next year", "%", "1m", "avg", "Inflation", "atlantafed:costs/Question 4/Mean", adj="NSA", note="Business Inflation Expectations survey, Atlanta Fed.")
for _y in (1, 10):
    add(f"exp.us.model_{_y}y", f"Expected inflation for the next {_y} year{'s' if _y > 1 else ''}, model", "% a year", "1m", "last", "Inflation", f"clevelandfed:expected/{_y}", adj="",
        note="Cleveland Fed model with bond yields, inflation swaps and surveys.")
for _id, _name, _key in (("spf_cpi_10y", "Forecasters: CPI inflation in the next 10 years, median", "CPI10"), ("spf_pce_10y", "Forecasters: PCE inflation in the next 10 years, median", "PCE10")):
    add("exp.us." + _id, _name, "% a year", "1q", "last", "Inflation", f"phillyfed:hist/Level/{_key}", adj="", note="Survey of Professional Forecasters, Philadelphia Fed.")

# ---------------------------------------------------------------- nowcasts by the day or period of the estimate
add("now.us.gdpnow", "GDPNow: growth of real GDP in the present quarter", "%, annual rate", "1d", "last", "Forecasts", "atlantafed:history/GDP Nowcast",
    note="Atlanta Fed model. A new quarter starts on the day after the first official GDP number.")
add("now.us.gdp_nyfed", "New York Fed nowcast: growth of real GDP in the present quarter", "%, annual rate", "1w", "last", "Forecasts", "nyfed_econ:nowcast",
    note="The first quarter that has no official GDP number.")
for _id, _name, _key in (("cpi_yoy", "CPI", "CPI"), ("cpi_core_yoy", "core CPI", "Core CPI"), ("pce_yoy", "PCE", "PCE"), ("pce_core_yoy", "core PCE", "Core PCE")):
    add("now.us." + _id, f"Nowcast of {_name} inflation, yearly change", "%", "1m", "last", "Forecasts", f"clevelandfed:year/{_key} Inflation", adj="NSA",
        note="Cleveland Fed. The last estimate before each official number.")

# ---------------------------------------------------------------- forecasts of the series above
_GDPNOW, _NYFED, _CLEVELAND = "Atlanta Fed GDPNow", "New York Fed Staff Nowcast", "Cleveland Fed Inflation Nowcasting"
_SPF, _FOMC, _CBO = "Survey of Professional Forecasters", "FOMC members, median", "Congressional Budget Office"
for _s, _key in (("gdp", "GDP Nowcast"), ("gdp.consumption", "Personal consumption expenditures (PCE)"), ("gdp.investment", "Fixed Investment"), ("gdp.capex", "Nonresidential"), ("gdp.equipment", "Equipment"),
                 ("gdp.intellectual", "Intellectual Property Products"), ("gdp.structures", "Structures"), ("gdp.housing", "Residential"), ("gdp.government", "Government expenditures"), ("gdp.federal", "Federal"),
                 ("gdp.states", "State and Local"), ("gdp.exports", "Exports"), ("gdp.imports", "Imports"), ("gdp.private_demand", "Final Sales to Private Domestic Purchasers")):
    forecast(_s, "gdpnow", "saar", "1q", "model", _GDPNOW, f"atlantafed:quarter/{_key}")
forecast("gdp", "nyfed", "saar", "1q", "model", _NYFED, "nyfed_econ:quarter")
for _s, _key in (("gdp", "RGDP"), ("gdp.nominal", "NGDP"), ("gdp.consumption", "RCONSUM"), ("gdp.capex", "RNRESIN"), ("gdp.housing", "RRESINV"), ("ip", "INDPROD"), ("employment", "EMP_PCG")):
    forecast(_s, "spf", "saar", "1q", "poll", _SPF, f"phillyfed:path/Growth/{_key}")
for _s, _key in (("cpi", "CPI"), ("cpi.core", "CORECPI"), ("pce", "PCE"), ("pce.core", "COREPCE")):      # the survey asks for the growth of these prices
    forecast(_s, "spf", "saar", "1q", "poll", _SPF, f"phillyfed:path/Level/{_key}")
forecast("unemp", "spf", "level", "1q", "poll", _SPF, "phillyfed:path/Level/UNEMP")
forecast("unemp", "chicago", "level", "1m", "model", "Chicago Fed Labor Market Indicators", "chicagofed_econ:unemployment")
for _s, _key in (("cpi", "CPI"), ("cpi.core", "Core CPI"), ("pce", "PCE"), ("pce.core", "Core PCE")):
    forecast(_s, "cleveland_mom", "mom", "1m", "model", _CLEVELAND, f"clevelandfed:month/{_key} Inflation")
    forecast({"cpi": "cpi.nsa", "cpi.core": "cpi.core_nsa"}.get(_s, _s), "cleveland_yoy", "yoy", "1m", "model", _CLEVELAND, f"clevelandfed:year/{_key} Inflation")
    forecast(_s, "cleveland_saar", "saar", "1q", "model", _CLEVELAND, f"clevelandfed:quarter/{_key} Inflation")
for _s, _basis, _key in (("gdp", "yoy", "gdp"), ("pce", "yoy", "pce"), ("pce.core", "yoy", "corepce"), ("unemp", "level", "unemployment")):      # for the fourth quarter of each year
    forecast(_s, "fomc", _basis, "1q", "official", _FOMC, f"fedsep:{_key}/median")
for _s, _key in (("gov_debt", "ten_year_budget/annual_fy/proj_debt_held_by_public_gdp_share"), ("gov_balance", "ten_year_budget/annual_fy/proj_deficit_total_timing_adj_gdp_share"),
                 ("gov_interest", "ten_year_budget/annual_fy/proj_outlays_net_interest_gdp_share"), ("gov_spending", "ten_year_budget/annual_fy/proj_outlays_total_timing_adj_gdp_share"),
                 ("gov_revenue", "revenue_detail/annual_fy/rev_total_gdp_pct")):      # the ten-year file has only two years of the revenue share
    forecast(_s, "cbo", "level", "1y", "official", _CBO, f"cbo:{_key}")
for _s, _var in (("output_gap", "output_gap"), ("unemp.natural", "noncyclical_rate_of_unemployment")):
    forecast(_s, "cbo", "level", "1q", "official", _CBO, f"cbo:historical_economic/quarterly/{_var}")
