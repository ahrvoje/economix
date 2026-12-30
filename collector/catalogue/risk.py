"""Risks: financial stress, uncertainty, geopolitical risk, market positions. Geostrategy: trade routes, conflict, defence, sanctions,
trade dependence, technology, climate, population. Long and short positions are separate; the dashboard makes the net position."""
from ..geo import EU, EXYU, GEO, RING
from ..model import F, S

R, G = "Risks", "Geostrategy"
REGION = (*EXYU, *RING)
ISO2 = {g.iso3: g.code for g in GEO.values() if g.iso3}
SERIES, FORECASTS = [], []


def _add(id, name, unit, freq, agg, topic, geo, *refs, adj="", note="", tol=0.005):
    SERIES.append(S(id, name, unit, freq, agg, topic, geo, refs, adj, note, tol))


def _eurostat(geo):
    return {"EA": "EA21", "EU": "EU27_2020", "GR": "EL", "GB": "UK", "CN": "CN_X_HK"}.get(geo, geo)


# ---------------------------------------------------------------- financial stress
for _n in range(1, 9):
    _add(f"risk.us.vix.futures.m{_n}", f"VIX futures settlement, monthly contract {_n}", "VIX points", "1d", "last", R, "US", f"cboe:{_n}",
         note="Standard VX contracts in expiry order. Excludes weekly and mini contracts. © Cboe Exchange, Inc. All rights reserved.")
_CISS = "composite indicator of systemic stress, 0 = none, 1 = extreme"
for _g in "EA US GB CN DE FR IT ES".split():
    _add(f"risk.{_g.lower()}.ciss", "Systemic stress (CISS)", "index 0 to 1", "1d", "last", R, _g,
         f"ecb:CISS/D.{'U2' if _g == 'EA' else _g}.Z0Z.4F.EC.SS_CIN.IDX", note=_CISS)
for _k, _code, _name in (("bonds", "SS_BMN", "bond market"), ("equities", "SS_EMN", "equity market"), ("banks", "SS_FIN", "banks and other financial firms"),
                         ("fx", "SS_FXN", "foreign exchange market"), ("money", "SS_MMN", "money market"), ("correlation", "SS_CON", "correlation between the markets")):
    _add(f"risk.ea.ciss.{_k}", f"Systemic stress, contribution of the {_name}", "index points", "1d", "last", R, "EA", f"ecb:CISS/D.U2.Z0Z.4F.EC.{_code}.CON")
for _g in "EA DE FR IT ES GR PT AT".split():
    _add(f"risk.{_g.lower()}.ciss_gov", "Stress in the government bond market", "index 0 to 1", "1d", "last", R, _g,
         f"ecb:CISS/D.{'U2' if _g == 'EA' else _g}.Z0Z.4F.EC.{'SOV_GDPWN' if _g == 'EA' else 'SOV_CIN'}.IDX")
for _g in "AT BE BG CY CZ DE DK ES FI FR GB GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split():
    _add(f"risk.{_g.lower()}.clifs", "Financial stress by country (CLIFS)", "index 0 to 1", "1m", "avg", R, _g, f"ecb:CLIFS/M.{_g}._Z.4F.EC.CLIFS_CI.IDX")
_add("risk.ea.bank_capital", "Significant banks, common equity tier 1 ratio", "%", "1q", "last", R, "EA", "ecb:SUP/Q.B01.W0._Z.I4008._T.SII._Z._Z._Z.PCT.C")
_add("risk.ea.bank_bad_loans", "Significant banks, non-performing loans", "% of loans", "1q", "last", R, "EA", "ecb:SUP/Q.B01.W0._Z.I7000._T.SII._Z._Z._Z.PCT.C")

for _k, _col, _name, _g in (("ofr_fsi", "OFR FSI", "Financial stress (OFR)", "WORLD"), ("ofr_fsi.credit", "Credit", "Financial stress, credit", "WORLD"),
                            ("ofr_fsi.equity", "Equity valuation", "Financial stress, equity valuation", "WORLD"),
                            ("ofr_fsi.safe", "Safe assets", "Financial stress, safe assets", "WORLD"), ("ofr_fsi.funding", "Funding", "Financial stress, funding", "WORLD"),
                            ("ofr_fsi.volatility", "Volatility", "Financial stress, volatility", "WORLD"), ("ofr_fsi.us", "United States", "Financial stress from the US", "US"),
                            ("ofr_fsi.adv", "Other advanced economies", "Financial stress from other advanced economies", "ADV"),
                            ("ofr_fsi.emg", "Emerging markets", "Financial stress from emerging markets", "EMG")):
    _add(f"risk.world.{_k}", _name, "index, 0 = normal", "1d", "last", R, _g, f"ofr:fsi/{_col}",
         note="" if _k == "ofr_fsi" else "The parts add up to the total index")
for _k, _col, _name in (("nfci", "NFCI", "Financial conditions (Chicago Fed)"), ("anfci", "ANFCI", "Financial conditions, adjusted for the economy"),
                        ("nfci.risk", "Risk", "Financial conditions, risk"), ("nfci.credit", "Credit", "Financial conditions, credit"),
                        ("nfci.leverage", "Leverage", "Financial conditions, leverage")):
    _add(f"risk.us.{_k}", _name, "index, 0 = average", "1w", "last", R, "US", f"chicagofed:{_col}", note="Above 0: tighter than average")
_add("risk.us.fci_g", "Financial conditions, effect on growth (Fed FCI-G)", "pp of GDP growth", "1m", "last", R, "US", "fednotes:fcig/FCI-G Index (baseline)",
     note="Above 0: conditions reduce the growth of the next year")
for _k, _col, _name in (("cmdi", "Market CMDI", "Corporate bond market distress"), ("cmdi.ig", "IG CMDI", "Corporate bond market distress, investment grade"),
                        ("cmdi.hy", "HY CMDI", "Corporate bond market distress, high yield")):
    _add(f"risk.us.{_k}", _name, "index 0 to 1", "1w", "last", R, "US", f"nyfedresearch:cmdi/{_col}")
_add("risk.us.discount_window", "Discount window, primary credit", "USD mn", "1w", "last", R, "US", "frb:H41/RESPPALDP_N.WW")
_add("risk.us.bank_failures", "Failed banks", "banks", "1m", "sum", R, "US", "fdic:count", note="Total of the FDIC list for each month")
_add("risk.us.bank_failures.assets", "Assets of failed banks", "USD thousand", "1m", "sum", R, "US", "fdic:assets", note="Total of the FDIC list for each month")
_add("risk.us.bank_unrealised", "Banks, unrealised gains and losses on securities", "USD thousand", "1q", "last", R, "US", "fdic:unrealised", note="Market value minus cost, total of all banks")
_add("risk.us.treasury_fails", "Treasury securities that dealers failed to deliver", "USD per week", "1w", "avg", R, "US", "ofr:stf/NYPD-PD_AFtD_T-A", note="Primary dealers, sum of the days of the week")
_add("risk.us.money_funds", "Money market funds, all investments", "USD", "1m", "last", R, "US", "ofr:stf/MMF-MMF_TOT-M")
_add("risk.us.money_funds.repo", "Money market funds, lending by repo", "USD", "1m", "last", R, "US", "ofr:stf/MMF-MMF_RP_TOT-M")

for _g in "IT AT HU RO BG SI HR".split():
    _add(f"risk.{_g.lower()}.bankruptcies", "Bankruptcy declarations", "index 2021=100", "1q", "avg", R, _g,
         f"eurostat:sts_rb_q?indic_bt=BKRT&nace_r2=B-S_X_O_S94&s_adj=SCA&unit=I21&geo={_eurostat(_g)}", adj="SA")
for _g in ("EA", "EU", *EU):
    _add(f"risk.{_g.lower()}.house_price_income", "House prices divided by income", "index, long-run mean=100", "1y", "last", R, _g, f"eurostat:tipsho60?unit=PTIR_LT_AVG&geo={_eurostat(_g)}",
         note="Above 100: houses are more expensive than usual for the income of the country")

# ---------------------------------------------------------------- recession and growth at risk
_add("risk.us.recession_prob", "Recession probability from the yield curve (New York Fed)", "fraction", "1m", "last", R, "US", "nyfedresearch:recession/Rec_prob",
     note="Probability for the month shown, made 12 months before")
FORECASTS.append(F("risk.us.recession_prob.nyfed", "risk.us.recession_prob", "level", "1m", "model", "New York Fed", "nyfedresearch:recession/Rec_prob"))
_add("risk.us.recession_prob_ebp", "Recession probability from the bond premium (Fed)", "fraction", "1m", "last", R, "US", "fednotes:ebp/est_prob",
     note="Probability of a recession in the next 12 months")
for _k, _name, _ps in (("growth", "GDP growth", ("p10", "p50", "p90")), ("inflation", "Inflation", ("p10", "p50", "p90")), ("unemployment", "Unemployment rate", ("p10", "p50", "p90"))):
    for _p in _ps:
        _add(f"risk.us.{_k}_at_risk.{_p}", f"{_name}, next 12 months, percentile {_p[1:]}", "%", "1m", "last", R, "US", f"nyfedresearch:{_k}/{_p}",
             note="New York Fed, Outlook-at-Risk")

# ---------------------------------------------------------------- uncertainty and geopolitical risk
_NEWS = "Counts newspaper articles"
_add("risk.us.epu_daily", "Economic policy uncertainty, daily", "index 1985-2010=100", "1d", "avg", R, "US", "epu:daily/US", note=_NEWS)
_add("risk.us.epu_trade_daily", "Trade policy uncertainty, daily", "index 1985-2010=100", "1d", "avg", R, "US", "epu:daily/trade", note=_NEWS)
_add("risk.world.epu", "Economic policy uncertainty", "index 1997-2015=100", "1m", "avg", R, "WORLD", "epu:global/GEPU_current", note="21 countries, weights by GDP")
_add("risk.us.epu.trade", "Trade policy uncertainty", "index 1985-2010=100", "1m", "avg", R, "US", "epu:category/9. Trade policy", note=_NEWS)
_add("risk.us.epu.monetary", "Monetary policy uncertainty", "index 1985-2010=100", "1m", "avg", R, "US", "epu:category/2. Monetary policy", note=_NEWS)
_add("risk.us.emv", "Equity market volatility in the news", "index, mean as VIX", "1m", "avg", R, "US", "epu:emv/Overall EMV Tracker", note=_NEWS)
for _g, _col in {"US": "US", "CN": "Mainland China", "JP": "Japan", "DE": "Germany", "FR": "France", "GB": "UK", "IT": "Italy", "ES": "Spain", "GR": "Greece", "IE": "Ireland",
                 "RU": "Russia", "IN": "India", "KR": "Korea", "SG": "Singapore", "PK": "Pakistan", "AU": "Australia", "CA": "Canada", "MX": "Mexico", "BR": "Brazil",
                 "CL": "Chile"}.items():
    _add(f"risk.{_g.lower()}.epu", "Economic policy uncertainty", "index, long-run mean=100", "1m", "avg", R, _g, f"epu:country/{_col}", note=_NEWS)
_add("risk.world.wui", "World uncertainty index", "index", "1m", "avg", R, "WORLD", "wui:month/F1", note="Use of the word uncertain in the reports of the Economist Intelligence Unit")
_add("risk.world.wui.trade", "World uncertainty about trade", "index", "1m", "avg", R, "WORLD", "wui:month/F2", note="Reports of the Economist Intelligence Unit")
for _g in "HR SI BA MK AL HU AT RO BG PL CZ UA TR EG ZA NG SA AE IL IR AR CO ID MY PH TH VN KZ".split():
    _add(f"risk.{_g.lower()}.wui", "World uncertainty index", "index", "1q", "avg", R, _g, f"wui:quarter/{GEO[_g].iso3}",
         note="Use of the word uncertain in the reports of the Economist Intelligence Unit")
_add("risk.us.news_sentiment", "News sentiment (San Francisco Fed)", "index", "1d", "avg", R, "US", "sffed:sentiment", note="Above 0: positive")

for _k, _col, _name in (("gpr_daily", "GPRD", "Geopolitical risk, daily"), ("gpr_daily.threats", "GPRD_THREAT", "Geopolitical threats, daily"),
                        ("gpr_daily.acts", "GPRD_ACT", "Geopolitical acts, daily")):
    _add(f"risk.world.{_k}", _name, "index 1985-2019=100", "1d", "avg", R, "WORLD", f"gpr:daily/{_col}", note=_NEWS)
for _k, _col, _name in (("gpr", "GPR", "Geopolitical risk"), ("gpr.threats", "GPRT", "Geopolitical threats"), ("gpr.acts", "GPRA", "Geopolitical acts")):
    _add(f"risk.world.{_k}", _name, "index 1985-2019=100", "1m", "avg", R, "WORLD", f"gpr:monthly/{_col}", note=_NEWS)
_add("risk.world.gpr_oil", "Geopolitical risk to the oil supply", "index 1985-2019=100", "1m", "avg", R, "WORLD", "gpr:ai/GPR_OIL", note="A language model reads the articles")
for _c in ("ARG AUS BEL BRA CAN CHE CHL CHN COL DEU DNK EGY ESP FIN FRA GBR HKG HUN IDN IND ISR ITA JPN KOR MEX MYS NLD NOR PER PHL POL PRT RUS SAU SWE THA TUN TUR "
           "TWN UKR USA VEN VNM ZAF").split():
    _add(f"risk.{ISO2[_c].lower()}.gpr", "Geopolitical risk by country", "% of articles", "1m", "avg", R, ISO2[_c], f"gpr:monthly/GPRC_{_c}", note=_NEWS)
for _a, _b, _pair in (("US", "CN", "USA|China"), ("CN", "TW", "China|Taiwan"), ("RU", "UA", "Russia|Ukraine"), ("US", "IR", "USA|Iran"), ("IR", "IL", "Iran|Israel"),
                      ("US", "RU", "USA|Russia"), ("KP", "KR", "North Korea|South Korea"), ("CN", "JP", "China|Japan"), ("US", "VE", "USA|Venezuela"),
                      ("RS", "XK", "Serbia|Kosovo")):
    _add(f"risk.pair.{_a.lower()}_{_b.lower()}", f"Geopolitical risk from {GEO[_a].name} to {GEO[_b].name}", "index, world 1985-2019=100", "1m", "avg", R, _b, f"gpr:aipair/{_pair}",
         note="A language model reads the articles")
_add("risk.us.tpu", "Trade policy uncertainty (Fed economists)", "index, 100 = 1 % of articles", "1m", "avg", R, "US", "gpr:tpu/TPU", note=_NEWS)
_add("risk.us.tpu_daily", "Trade policy uncertainty (Fed economists), daily", "index, 100 = 1 % of articles", "1d", "avg", R, "US", "gpr:tpudaily/TPUD_index", note=_NEWS)

# ---------------------------------------------------------------- supply chains
_add("risk.world.gscpi", "Global supply chain pressure (New York Fed)", "standard deviations", "1m", "last", R, "WORLD", "nyfedresearch:gscpi/GSCPI", note="0 = average")
for _g, _k, _code, _name in (*((g, "shortage_material", "FLP4", "material or equipment") for g in ("EA", "EU", "DE", "HR")), ("HR", "shortage_labour", "FLP3", "labour")):
    _add(f"risk.{_g.lower()}.{_k}", f"Industry: production limited by shortage of {_name}", "% of firms", "1q", "avg", R, _g,
         f"eurostat:ei_bsin_q_r2?indic=BS-{_code}-PC&s_adj=SA&geo={_eurostat(_g)}", adj="SA")

# ---------------------------------------------------------------- positions in futures and leverage
_FUND = {"lev": ("lev_money_positions", "leveraged funds"), "am": ("asset_mgr_positions", "asset managers")}
_COT = "Positions of Monday and Wednesday, published two days later; before 2026-12-14 of Tuesday"
for _k, _name, _g, _code, _who in (
        ("sp500", "S&P 500", "US", "13874A", "lev am"), ("nasdaq", "Nasdaq 100", "US", "209742", "lev am"), ("russell", "Russell 2000", "US", "239742", "lev"),
        ("em", "MSCI emerging markets", "EMG", "244042", "lev"), ("vix", "VIX", "US", "1170E1", "lev"),
        ("sofr", "SOFR, 3 months", "US", "134741", "lev am"), ("ust2", "Treasury 2 years", "US", "042601", "lev am"), ("ust5", "Treasury 5 years", "US", "044601", "lev am"),
        ("ust10", "Treasury 10 years", "US", "043602", "lev am"), ("ust30", "Treasury 30 years", "US", "020601", "lev am"),
        ("eur", "Euro", "EA", "099741", "lev am"), ("jpy", "Yen", "JP", "097741", "lev am"), ("gbp", "Pound", "GB", "096742", "lev am"), ("chf", "Swiss franc", "CH", "092741", "lev"),
        ("cad", "Canadian dollar", "CA", "090741", "lev"), ("aud", "Australian dollar", "AU", "232741", "lev"), ("mxn", "Mexican peso", "MX", "095741", "lev"),
        ("usd", "US dollar index", "US", "098662", "lev"), ("bitcoin", "Bitcoin", "WORLD", "133741", "lev")):
    for _w in _who.split():
        for _side in ("long", "short"):
            _add(f"cot.{_k}.{_w}_{_side}", f"{_name} futures, {_FUND[_w][1]}, {_side}", "contracts", "1w", "last", R, _g, f"cftc:tff/{_code}/{_FUND[_w][0]}_{_side}", note=_COT)
for _k, _name, _code in (("gold", "Gold", "088691"), ("silver", "Silver", "084691"), ("copper", "Copper", "085692"), ("platinum", "Platinum", "076651"),
                         ("oil", "Crude oil (WTI)", "067651"), ("gas", "Natural gas", "023651"), ("gasoline", "Gasoline", "111659"), ("corn", "Corn", "002602"),
                         ("wheat", "Wheat", "001602"), ("soybeans", "Soybeans", "005602"), ("sugar", "Sugar", "080732"), ("coffee", "Coffee", "083731"), ("cocoa", "Cocoa", "073732")):
    for _side in ("long", "short"):
        _add(f"cot.{_k}.fund_{_side}", f"{_name} futures, managed money, {_side}", "contracts", "1w", "last", R, "WORLD", f"cftc:disagg/{_code}/m_money_positions_{_side}_all", note=_COT)
_add("cot.ust.lev_net_usd", "All Treasury futures, leveraged funds, net", "USD", "1w", "last", R, "US", "ofr:hf/TFF-LF_TREAS_NET_POSITION",
     note="Large short positions are mostly one side of the trade between bonds and futures")
for _k, _code, _name in (("gross", "FPF-ALLQHF_GNE_SUM", "gross exposure"), ("net_assets", "FPF-ALLQHF_NAV_SUM", "net assets"), ("repo", "FPF-BORROW_REPO_SUM", "borrowing by repo")):
    _add(f"risk.us.hedge_funds.{_k}", f"Large hedge funds, {_name}", "USD", "1q", "last", R, "US", f"ofr:hf/{_code}")

# ---------------------------------------------------------------- politics, crime, health
_add("strat.us.approval", "Approval of the president, average of polls", "% of persons", "1d", "last", G, "US", "votehub:trump_approval/approve")
_add("strat.us.disapproval", "Disapproval of the president, average of polls", "% of persons", "1d", "last", G, "US", "votehub:trump_approval/disapprove")
_add("risk.world.exploited_software", "Software faults used in attacks, new in the list", "faults", "1m", "sum", R, "WORLD", "cisa:added", note="Total of the list of the US agency CISA for each month")
for _g in ("EU", "HR"):
    _add(f"risk.{_g.lower()}.excess_mortality", "Excess mortality", "% above 2016-2019", "1m", "avg", R, _g, f"eurostat:demo_mexrt?unit=PC&geo={_eurostat(_g)}", note="Eurostat publishes a month about three months later")

# ---------------------------------------------------------------- shipping
_PW = "IMF PortWatch, estimate from ship signals; revised; about one week late"
for _k, _n, _name, _g, _types in (
        ("suez", 1, "Suez Canal", "EG", "tanker container"), ("panama", 2, "Panama Canal", "PA", "tanker container"), ("bosporus", 3, "Bosporus", "TR", "tanker"),
        ("bab_el_mandeb", 4, "Bab el-Mandeb", "YE", "tanker container"), ("malacca", 5, "Strait of Malacca", "MY", "tanker container"), ("hormuz", 6, "Strait of Hormuz", "OM", "tanker"),
        ("good_hope", 7, "Cape of Good Hope", "ZA", "tanker container"), ("gibraltar", 8, "Strait of Gibraltar", "ES", ""), ("dover", 9, "Strait of Dover", "GB", ""),
        ("oresund", 10, "Oresund", "DK", "tanker"), ("taiwan", 11, "Taiwan Strait", "TW", "container"), ("korea", 12, "Korea Strait", "KR", "")):
    _add(f"ship.{_k}", f"{_name}, ships", "ships per day", "1d", "avg", G, _g, f"portwatch:point/{_n}/n_total", note=_PW)
    for _t in _types.split():
        _add(f"ship.{_k}.{_t}", f"{_name}, {_t} ships", "ships per day", "1d", "avg", G, _g, f"portwatch:point/{_n}/n_{_t}", note=_PW)
for _g, _what in {"WORLD": "portcalls export", "US": "import export", "CN": "import export", "EU": "import export", "HR": "portcalls import export", "SI": "portcalls import export",
                  "IT": "import", "GR": "import", "DE": "import", "NL": "import", "GB": "import", "TR": "import", "JP": "import", "KR": "import", "IN": "import", "EG": "import",
                  "RU": "export", "UA": "export", "IR": "export", "SA": "export", "AE": "export", "QA": "export", "BR": "export", "AU": "export"}.items():
    for _w in _what.split():
        _add(f"ship.{_g.lower()}.{_w}", {"portcalls": "Port calls", "import": "Seaborne imports", "export": "Seaborne exports"}[_w], "ships per day" if _w == "portcalls" else "tonnes per day",
             "1d", "avg", G, _g, f"portwatch:country/{ {'WORLD': 'WLD', 'EU': '998'}.get(_g) or GEO[_g].iso3}/{_w}", note=_PW)
for _key, _name in (("BDI", "Dry"), ("BCI", "Capesize"), ("BPI", "Panamax"), ("BSI", "Supramax")):
    _add(f"ship.rate.{_key.lower()}", f"Baltic {_name} Index", "index points", "1d", "last", G, "WORLD", f"shikyo:{_key}", note="Baltic Exchange dry bulk freight")
for _id, _name, _key in (("all", "all routes", "general"), ("med", "western Mediterranean", "mediterraneo-occidental"), ("asia", "Far East", "lejano-oriente")):
    _add(f"ship.rate.vcfi.{_id}", f"Valencia Containerised Freight Index, {_name}", "index Jan 2018=1000", "1m", "last", G, "ES", f"valenciaport:{_key}")
_add("ship.world.containers", "Container throughput of the world's ports (RWI/ISL)", "index 2015=100", "1m", "avg", G, "WORLD", "rwi:2", adj="SA")
_add("ship.eu_north.containers", "Container throughput of the ports from Le Havre to Hamburg (RWI/ISL)", "index 2015=100", "1m", "avg", G, "EU", "rwi:5", adj="SA")
_add("ship.sg.containers", "Container throughput of the port", "thousand TEU", "1m", "sum", G, "SG", "singstat:M651101/4", adj="NSA")
_add("ship.world.idle_containers", "Container ships without work", "fraction of capacity", "1m", "last", G, "WORLD", "agtransport:shh3-9ecm/percent_idle", note="Drewry, published by the US Department of Agriculture")
for _k, _item, _name in (("ocean", "750001", "Ocean freight without tankers, price"), ("tankers", "750002", "Ocean tankers, price"), ("air", "850001", "International air freight, price")):
    _add(f"ship.rate.{_k}", _name, "index 2020=100", "1m", "avg", G, "JP", f"boj:PR02/PRCS20_5100{_item}", adj="NSA", note="Services producer prices of the Bank of Japan, in the currency of the contract")
_add("ship.rate.germany", "Sea and river transport, price of German companies", "index 2021=100", "1q", "avg", G, "DE",
     "eurostat:sts_sepp_q?indic_bt=PRC_PRR&nace_r2=H50&s_adj=NSA&unit=I21&geo=DE", adj="NSA", note="Ships at sea, on the coast and on rivers")
_add("ship.rate.gulf_japan", "Ocean freight for grain, US Gulf to Japan", "USD per tonne", "1m", "avg", G, "WORLD", "agtransport:ehs5-yac3/gulf_to_japan", note="A free measure of dry bulk rates")
_add("ship.rate.pacific_japan", "Ocean freight for grain, US Pacific coast to Japan", "USD per tonne", "1m", "avg", G, "WORLD", "agtransport:ehs5-yac3/pnw_to_japan")
_add("ship.fuel.vlsfo", "Ship fuel, very low sulphur", "USD per tonne", "1w", "avg", G, "WORLD", "agtransport:4v3x-mj86/vlsfo_fuel_oil_imo_2020_grade_0_5")

# ---------------------------------------------------------------- conflict, defence, refugees
_UCDP = "Uppsala Conflict Data Program, deaths in fights and attacks; total made from the list of events. The months are preliminary"
_add("strat.world.conflict_deaths_year", "Deaths in organised violence, yearly", "persons", "1y", "sum", G, "WORLD", "ucdp:year/World", note="Uppsala Conflict Data Program, final data")
_add("strat.world.conflict_deaths", "Deaths in organised violence", "persons", "1m", "sum", G, "WORLD", "ucdp:month/World", note=_UCDP)
_add("strat.ps.conflict_deaths", "Deaths in organised violence in Gaza and the West Bank", "persons", "1m", "sum", G, "PS", "ucdp:month/Gaza and West Bank", note=_UCDP)
for _g, _name in {"UA": "Ukraine", "RU": "Russia", "IR": "Iran", "IL": "Israel", "LB": "Lebanon", "YE": "Yemen", "SY": "Syria", "IQ": "Iraq", "AF": "Afghanistan", "PK": "Pakistan",
                  "IN": "India", "MM": "Myanmar", "SD": "Sudan", "SS": "South Sudan", "ET": "Ethiopia", "SO": "Somalia", "CD": "DR Congo", "NG": "Nigeria", "NE": "Niger", "ML": "Mali",
                  "BF": "Burkina Faso", "CM": "Cameroon", "MZ": "Mozambique", "MX": "Mexico", "CO": "Colombia", "EC": "Ecuador", "HT": "Haiti", "BR": "Brazil"}.items():
    _add(f"strat.{_g.lower()}.conflict_deaths", "Deaths in organised violence", "persons", "1m", "sum", G, _g, f"ucdp:month/{_name}", note=_UCDP)
for _k, _col, _name in (("between_states", "interstate", "Wars between states"), ("internal_foreign", "intrastate__internationalized", "Civil wars with foreign troops"),
                        ("internal", "intrastate__non_internationalized", "Civil wars")):
    _add(f"strat.world.conflicts.{_k}", _name, "conflicts", "1y", "last", G, "WORLD", f"owid:number-of-state-based-conflicts/OWID_WRL/number_ongoing_conflicts__conflict_type_{_col}",
         note="Uppsala Conflict Data Program: 25 or more deaths in fights in the year")

_NATO = {"AL": "Albania", "BE": "Belgium", "BG": "Bulgaria", "CA": "Canada", "HR": "Croatia", "CZ": "Czechia", "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France",
         "DE": "Germany", "GR": "Greece", "HU": "Hungary", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "ME": "Montenegro", "NL": "Netherlands",
         "MK": "North Macedonia", "NO": "Norway", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovak Republic", "SI": "Slovenia", "ES": "Spain", "SE": "Sweden",
         "TR": "Türkiye", "GB": "United Kingdom", "US": "United States"}
for _g, _name in _NATO.items():
    _add(f"strat.{_g.lower()}.defence_gdp", "Defence expenditure, NATO definition", "% of GDP", "1y", "last", G, _g, f"nato:3/{_name}", note="2025 and 2026 are estimates of NATO")
_add("strat.world.nato_defence_gdp", "Defence expenditure of all NATO countries", "% of GDP", "1y", "last", G, "WORLD", "nato:3/NATO Total", note="2025 and 2026 are estimates of NATO")
for _g in "US CN RU IN UA IL SA KR JP IR PK AU RS BA AT CH".split():
    _add(f"strat.{_g.lower()}.military_gdp", "Military expenditure (SIPRI)", "% of GDP", "1y", "last", G, _g, f"worldbank:{_g}/MS.MIL.XPND.GD.ZS")
for _g in "WORLD US CN RU IN SA UA DE GB FR JP KR IL PL TR IR HR RS".split():
    _add(f"strat.{_g.lower()}.military_usd", "Military expenditure (SIPRI)", "USD", "1y", "sum", G, _g, f"worldbank:{'1W' if _g == 'WORLD' else _g}/MS.MIL.XPND.CD")
for _g in "US FR RU CN DE IT KR IL TR GB".split():
    _add(f"strat.{_g.lower()}.arms_exports", "Exports of major arms (SIPRI)", "SIPRI trend indicator value", "1y", "sum", G, _g, f"worldbank:{_g}/MS.MIL.XPRT.KD")
for _c in "USA RUS CHN FRA GBR IND PAK ISR PRK".split():
    _add(f"strat.{ISO2[_c].lower()}.warheads", "Nuclear warheads in the military stockpile", "warheads", "1y", "last", G, ISO2[_c], f"owid:nuclear-warhead-stockpiles/{_c}", note="Estimate of the Federation of American Scientists")
_add("strat.us.defence_outlays", "Federal outlays for national defence", "USD", "1m", "sum", "Public finance", "US", "fiscaldata:mts_table_9/National Defense/current_month_rcpt_outly_amt", adj="NSA")
_KIEL = "Kiel Institute, government aid at the time of the decision"
_add("strat.ua.aid_europe", "Aid for Ukraine from Europe", "EUR bn", "1m", "sum", G, "UA", "kiel:Europe, allocated", note=_KIEL)
_add("strat.ua.aid_us", "Aid for Ukraine from the US", "EUR bn", "1m", "sum", G, "UA", "kiel:United States, allocated", note=_KIEL)

_UNHCR = "The last value is the middle of the year"
_add("strat.world.refugees", "Refugees", "persons", "1y", "last", G, "WORLD", "unhcr:refugees/World", "worldbank:1W/SM.POP.RHCR.EA", note=_UNHCR)
_add("strat.world.displaced", "Persons displaced in their own country", "persons", "1y", "last", G, "WORLD", "unhcr:idps/World", note=_UNHCR)
for _c in "UKR SYR AFG SDN MMR COD".split():
    _add(f"strat.{ISO2[_c].lower()}.refugees", "Refugees from this country", "persons", "1y", "last", G, ISO2[_c], f"unhcr:refugees/{_c}", note=_UNHCR)
_LATE = "Some countries report one or two months later than others"
for _g in ("EU", *EU):
    _add(f"strat.{_g.lower()}.ukraine_refugees", "Persons from Ukraine under temporary protection", "persons", "1m", "last", G, _g,
         f"eurostat:migr_asytpsm?citizen=UA&sex=T&age=TOTAL&geo={_eurostat(_g)}", note=_LATE)
for _g in ("EU", "DE", "IT", "FR", "ES", "GR", "HR"):
    _add(f"strat.{_g.lower()}.asylum", "First asylum applicants", "persons", "1m", "sum", G, _g,
         f"eurostat:migr_asyappctzm?citizen=TOTAL&sex=T&age=TOTAL&applicant=FRST&geo={_eurostat(_g)}", note=_LATE)
_add("strat.us.border", "Persons stopped at the border with Mexico", "persons", "1m", "sum", G, "US", "cbp:Southwest Land Border")

# ---------------------------------------------------------------- sanctions, tariffs, trade blocs
_LIST = "Names on the list of today by the month of their entry; removed names are not counted"
_add("strat.us.entity_list", "Export control Entity List, names", "names", "1m", "last", G, "US", "tradegov:entitylist/World", note=_LIST)
_add("strat.us.entity_list.cn", "Export control Entity List, names in China", "names", "1m", "last", G, "CN", "tradegov:entitylist/CN", note=_LIST)
_add("strat.us.entity_list.ru", "Export control Entity List, names in Russia", "names", "1m", "last", G, "RU", "tradegov:entitylist/RU", note=_LIST)
for _k, _code, _name, _g in (("", "All", "all countries", "EU"), (".ru", "UKR", "Russia and Ukraine", "RU"), (".ir", "IRN", "Iran", "IR"), (".by", "BLR", "Belarus", "BY")):
    _add(f"strat.eu.sanctions{_k}", f"EU financial sanctions, names, {_name}", "names", "1m", "last", G, _g, f"eufsf:{_code}", note=_LIST)
_add("strat.us.customs", "Customs duties, gross", "USD", "1m", "sum", G, "US", "fiscaldata:mts_table_4/Customs Duties/current_month_gross_rcpt_amt", adj="NSA",
     note="Divide by goods imports for the effective tariff rate")
_add("strat.us.customs_net", "Customs duties after refunds", "USD", "1m", "sum", G, "US", "fiscaldata:mts_table_4/Customs Duties/current_month_net_rcpt_amt", adj="NSA")
_add("strat.us.customs_daily", "Customs duties, daily deposits", "USD mn", "1d", "sum", G, "US", "fiscaldata:dts/customs", adj="NSA", note="Most duties arrive on one day in the second half of the month")
_IMTS = "The IMF publishes trade by partner about four months late"
for _k, _code, _name in (("world", "G001", "all countries"), ("cn", "CHN", "China"), ("mx", "MEX", "Mexico"), ("ca", "CAN", "Canada"), ("eu", "G998", "the EU"), ("vn", "VNM", "Vietnam"),
                         ("tw", "TWN", "Taiwan"), ("in", "IND", "India")):
    _add(f"strat.us.imports_from.{_k}", f"Goods imports from {_name}", "USD", "1m", "sum", G, "US", f"imf:IMF.STA,IMTS/USA.MG_CIF_USD.{_code}.M", adj="NSA", note=_IMTS)
for _k, _code, _name in (("world", "G001", "all countries"), ("us", "USA", "the US"), ("eu", "G998", "the EU"), ("ru", "RUS", "Russia")):
    _add(f"strat.cn.exports_to.{_k}", f"Goods exports to {_name}", "USD", "1m", "sum", G, "CN", f"imf:IMF.STA,IMTS/CHN.XG_FOB_USD.{_code}.M", adj="NSA", note=_IMTS)
_add("strat.cn.imports_from.ru", "Goods imports from Russia", "USD", "1m", "sum", G, "CN", "imf:IMF.STA,IMTS/CHN.MG_CIF_USD.RUS.M", adj="NSA", note=_IMTS)
_add("strat.in.imports_from.ru", "Goods imports from Russia", "USD", "1m", "sum", G, "IN", "imf:IMF.STA,IMTS/IND.MG_CIF_USD.RUS.M", adj="NSA", note=_IMTS)
for _g, _name in (("CN", "China"), ("US", "the US"), ("RU", "Russia")):
    for _k, _flow, _dir in (("imports_from", "IMP", "from"), ("exports_to", "EXP", "to")):
        _add(f"strat.eu.{_k}.{_g.lower()}", f"Goods {_k.split('_')[0]} {_dir} {_name}", "EUR mn", "1m", "sum", G, "EU",
             f"eurostat:ext_st_eu27_2020sitc?indic_et=TRD_VAL_SCA&partner={_eurostat(_g)}&sitc06=TOTAL&stk_flow={_flow}&geo=EU27_2020", adj="SA")
for _g in [g for g, x in GEO.items() if len(g) == 2 and x.iso3 and g not in "AD CN IM KY LI MC MF MP PR TC TW VG VI XK".split()]:      # these have no data
    _add(f"strat.{_g.lower()}.china_import_share", "Share of China in goods imports", "%", "1y", "last", G, _g, f"owid:share-of-total-imports-of-goods-that-comes-from-china/{GEO[_g].iso3}")

# ---------------------------------------------------------------- strategic goods, minerals and energy
for _k, _key, _name, _unit in (
        ("magnets_from_cn", "EU27_2020/CN/850511/imports/QUANTITY_IN_100KG", "Imports of permanent magnets from China", "100 kg"),
        ("rare_earths_from_cn", "EU27_2020/CN/2846/imports/QUANTITY_IN_100KG", "Imports of rare earth compounds from China", "100 kg"),
        ("batteries_from_cn", "EU27_2020/CN/850760/imports", "Imports of lithium batteries from China", "EUR"),
        ("cars_from_cn", "EU27_2020/CN/870380/imports", "Imports of electric cars from China", "EUR"),
        ("solar_from_cn", "EU27_2020/CN/854143/imports", "Imports of solar panels from China", "EUR"),
        ("chips_from_cn", "EU27_2020/CN/8542/imports", "Imports of integrated circuits from China", "EUR"),
        ("chips_from_tw", "EU27_2020/TW/8542/imports", "Imports of integrated circuits from Taiwan", "EUR")):
    _add(f"strat.eu.{_k}", _name, _unit, "1m", "sum", G, "EU", f"comext:{_key}", adj="NSA")
for _g, _name in (("CN", "China"), ("TW", "Taiwan"), ("KR", "South Korea"), ("US", "the US")):
    _add(f"strat.nl.chip_machines_to.{_g.lower()}", f"Exports of chip machines to {_name}", "EUR", "1m", "sum", G, "NL", f"comext:NL/{_g}/8486/exports", adj="NSA", note="Mostly ASML")
_add("strat.sg.chip_exports", "Domestic exports of integrated circuits", "SGD thousand", "1m", "sum", G, "SG", "singstat:M450981/1.3", adj="NSA")
for _k, _mineral, _type, _c, _name in (
        ("rare_earths", "rare_earths", "mine", "CHN", "rare earth"), ("gallium", "gallium", "processing", "CHN", "gallium"), ("tungsten", "tungsten", "mine", "CHN", "tungsten"),
        ("graphite", "graphite", "mine", "CHN", "graphite"), ("vanadium", "vanadium", "mine", "CHN", "vanadium"), ("antimony", "antimony", "mine", "CHN", "antimony"),
        ("copper_refined", "copper", "refinery", "CHN", "refined copper"), ("lithium", "lithium", "mine", "CHN", "lithium"), ("lithium", "lithium", "mine", "AUS", "lithium"),
        ("cobalt", "cobalt", "mine", "COD", "cobalt"), ("nickel", "nickel", "mine", "IDN", "nickel")):
    _add(f"strat.{ISO2[_c].lower()}.mineral_share.{_k}", f"Share of world {_name} production", "%", "1y", "last", G, ISO2[_c],
         f"owid:minerals?measure=share_of_global&metric=production&mineral={_mineral}&type={_type}/{_c}", note="US Geological Survey")
for _g in ("EU", *EU, "BA", "ME", "MK", "AL", "RS", "TR"):
    _add(f"strat.{_g.lower()}.energy_dependency", "Energy import dependency", "%", "1y", "last", "Energy", _g, f"eurostat:nrg_ind_id?siec=TOTAL&geo={_eurostat(_g)}",
         note="" if _g in ("EU", *EU) else "Countries outside the EU report one year later")
_CREA = "Estimate of the Centre for Research on Energy and Clean Air, revised often"
_add("strat.ru.fossil_revenue", "Revenue from oil, gas and coal exports", "EUR per day", "1d", "avg", G, "RU", "crea:day/value_eur", note=_CREA)
for _k, _key, _name in (("oil_to.cn", "China/Oil", "Oil sales to China"), ("oil_to.in", "India/Oil", "Oil sales to India"), ("oil_to.tr", "Türkiye/Oil", "Oil sales to Türkiye"),
                        ("oil_to.eu", "EU/Oil", "Oil sales to the EU"), ("gas_to.eu", "EU/Gas", "Gas sales to the EU"), ("gas_to.cn", "China/Gas", "Gas sales to China")):
    _add(f"strat.ru.{_k}", _name, "EUR per day", "1m", "avg", G, "RU", f"crea:month/{_key}", note=_CREA)

# ---------------------------------------------------------------- technology and artificial intelligence
for _k, _name, _g in (("nvidia", "Nvidia", "US"), ("google", "Google", "US"), ("amazon", "Amazon", "US"), ("amd", "AMD", "US"), ("huawei", "Huawei", "CN")):
    _add(f"strat.ai.chips.{_k}", f"Computing power of new AI chips, {_name}", "Nvidia H100 units", "1q", "sum", G, _g, f"epoch:chips/{_name}", note="Epoch AI, estimate; total made from the list of chips")
for _g, _name in (("WORLD", "World"), ("US", "United States"), ("CN", "China")):
    _add(f"strat.{_g.lower()}.ai_power", "Power of the largest AI data centres", "MW", "1m", "last", G, _g, f"epoch:power/{_name}", note="Epoch AI, estimate; total of the data centres that it follows")
    FORECASTS.append(F(f"strat.{_g.lower()}.ai_power.plans", f"strat.{_g.lower()}.ai_power", "level", "1m", "model", "Epoch AI, plans of the companies", f"epoch:power/{_name}"))
for _g, _name in (("US", "United States of America"), ("CN", "China"), ("FR", "France")):
    _add(f"strat.{_g.lower()}.ai_capability", "Best AI model, Epoch Capabilities Index", "index", "1m", "last", G, _g, f"epoch:capability/{_name}", note="Best score until the month shown")
_add("strat.world.ai_training", "Largest training run of an AI model", "FLOP", "1m", "last", G, "WORLD", "epoch:training/compute", note="Epoch AI, estimate; largest until the month shown")
for _k, _name in (("openai", "OpenAI"), ("anthropic", "Anthropic")):
    _add(f"strat.ai.revenue.{_k}", f"{_name}, revenue at yearly rate", "USD", "1m", "last", G, "US", f"epoch:revenue/{_name}", note="Company statements and press reports, collected by Epoch AI")
for _g, _c in {"US": "USA", "CN": "CHN"}.items():
    _add(f"strat.{_g.lower()}.ai_models", "Large AI models made in the country", "models", "1y", "last", G, _g, f"owid:cumulative-number-of-large-scale-ai-systems-by-country/{_c}", note="Epoch AI, all years together")
for _g, _c in {"WORLD": "OWID_WRL", "US": "USA", "CN": "CHN"}.items():
    _add(f"strat.{_g.lower()}.ai_investment", "Private investment in artificial intelligence", "USD, prices of 2021", "1y", "sum", G, _g, f"owid:private-investment-in-artificial-intelligence/{_c}", note="AI Index of Stanford University")
for _g in ("EU", *EU):
    _add(f"strat.{_g.lower()}.ai_use", "Firms that use artificial intelligence", "% of firms", "1y", "last", G, _g,
         f"eurostat:isoc_eb_ai?size_emp=GE10&nace_r2=C10-S951_X_K&indic_is=E_AI_TANY&unit=PC_ENT&geo={_eurostat(_g)}", note="10 or more employees")
_WB = "The newest year arrives 20 to 30 months late"
for _g in "US CN JP KR EU DE FR IT AT HU SI HR RS RO BG GR TR".split():
    _add(f"strat.{_g.lower()}.research", "Research and development expenditure", "% of GDP", "1y", "last", G, _g, f"eurostat:rd_e_gerdtot?sectperf=TOTAL&unit=PC_GDP&geo={_eurostat(_g)}", note=_WB)
for _g in "US CN JP KR DE IN".split():
    _add(f"strat.{_g.lower()}.patents", "Patent applications of residents", "applications", "1y", "sum", G, _g, f"worldbank:{_g}/IP.PAT.RESD", note=_WB)
for _g in "US CN EU JP KR DE".split():
    _add(f"strat.{_g.lower()}.hightech_exports", "Exports of high technology", "USD", "1y", "sum", G, _g, f"worldbank:{_g}/TX.VAL.TECH.CD", note="Includes trade between EU countries" if _g == "EU" else "")
for _g in "WORLD US CN EU JP KR DE IN".split():
    _add(f"strat.{_g.lower()}.manufacturing", "Value added of manufacturing", "USD", "1y", "sum", G, _g, f"worldbank:{'1W' if _g == 'WORLD' else _g}/NV.IND.MANF.CD", note=_WB)
_OWID = {"WORLD": "OWID_WRL", "EU": "OWID_EU27"}
for _g in "WORLD US CN EU IN JP".split():
    _add(f"strat.{_g.lower()}.electricity", "Electricity generation", "TWh", "1y", "sum", G, _g, f"owid:electricity-generation/{_OWID.get(_g) or GEO[_g].iso3}", note="Ember and Energy Institute")
for _g in "WORLD CN EU US DE HR".split():
    _add(f"strat.{_g.lower()}.ev_share", "Share of electric cars in new cars", "%", "1y", "last", G, _g, f"owid:electric-car-sales-share/{_OWID.get(_g) or GEO[_g].iso3}", note="International Energy Agency")
for _g in "WORLD US CN RU".split():
    _add(f"strat.{_g.lower()}.space_objects", "Objects launched into space", "objects", "1y", "sum", G, _g, f"owid:yearly-number-of-objects-launched-into-outer-space/{_OWID.get(_g) or GEO[_g].iso3}", note="UN register")

# ---------------------------------------------------------------- climate
_add("strat.world.temperature", "Global temperature, difference from 1951-1980 (NASA)", "deg C", "1m", "avg", G, "WORLD", "giss:GLB")
_add("strat.world.air_temperature", "Global air temperature, difference from 1991-2020 (Copernicus)", "deg C", "1d", "avg", G, "WORLD", "climatepulse:air/ano_91-20")
_add("strat.world.sea_temperature", "Global sea surface temperature (Copernicus)", "deg C", "1d", "avg", G, "WORLD", "climatepulse:sea/sst")
_add("strat.world.co2", "Carbon dioxide in the air, Mauna Loa", "ppm", "1m", "avg", G, "WORLD", "noaa:co2/monthly", adj="NSA")
for _g in "WORLD CN US EU IN".split():
    _add(f"strat.{_g.lower()}.co2_emissions", "Carbon dioxide from fuels and cement", "tonnes", "1y", "sum", G, _g, f"owid:annual-co2-emissions-per-country/{_OWID.get(_g) or GEO[_g].iso3}", note="Global Carbon Project")
_add("strat.world.sea_ice_north", "Sea ice, Arctic", "mn km2", "1d", "avg", G, "WORLD", "nsidc:north")
_add("strat.world.sea_ice_south", "Sea ice, Antarctic", "mn km2", "1d", "avg", G, "WORLD", "nsidc:south")

# ---------------------------------------------------------------- population, government, inequality
_WB2 = {"WORLD": "1W"}
for _g in "WORLD CN IN US EU JP KR DE FR IT GB RU UA BR NG".split():        # only powers: the owner does not want such details about Croatia
    for _k, _ind, _name, _unit, _agg in (("over_65", "SP.POP.65UP.TO.ZS", "Population of 65 years and older", "% of population", "last"),
                                         ("fertility", "SP.DYN.TFRT.IN", "Births per woman", "births", "last"), ("migration", "SM.POP.NETM", "Net migration", "persons", "sum")):
        if (_g, _k) != ("WORLD", "migration"):
            _add(f"strat.{_g.lower()}.{_k}", _name, _unit, "1y", _agg, G, _g, f"worldbank:{_WB2.get(_g, _g)}/{_ind}", note=_WB if _k == "fertility" else "")
    for _k, _ind, _name in (("population", "SP.POP.TOTL", "Population"), ("working_age", "SP.POP.1564.TO", "Population of 15 to 64 years")):
        _ref = f"worldbank:{_WB2.get(_g, _g)}/{_ind}@40"
        _add(f"strat.{_g.lower()}.{_k}", _name, "persons", "1y", "last", G, _g, _ref, note="The newest year is an estimate")
        FORECASTS.append(F(f"strat.{_g.lower()}.{_k}.wb", f"strat.{_g.lower()}.{_k}", "level", "1y", "model", "World Bank and UN projection", _ref))
for _g in [g for g in GEO if len(g) == 2 and g not in "EA EU G7 CW FO IM MF MP SX TC TW VG".split()]:      # groups, and countries without data
    _add(f"strat.{_g.lower()}.stability", "Political stability and absence of violence", "score 0 to 100", "1y", "last", G, _g, f"worldbank:{_g}/GOV_WGI_PV.SC@3", note="Worldwide Governance Indicators")
for _g in ["US", "CN", "RU", "IN", "DE", "FR", "GB", "PL", "TR", "UA", *REGION]:
    for _k, _code, _name in (("rule_of_law", "RL", "Rule of law"), ("corruption_control", "CC", "Control of corruption")):
        _add(f"strat.{_g.lower()}.{_k}", _name, "score 0 to 100", "1y", "last", G, _g, f"worldbank:{_g}/GOV_WGI_{_code}.SC@3", note="Worldwide Governance Indicators")
for _g in "US HU TR RS PL IN HR IL BR".split():
    _add(f"strat.{_g.lower()}.democracy", "Liberal democracy index (V-Dem)", "index 0 to 1", "1y", "last", G, _g, f"owid:liberal-democracy-index/{GEO[_g].iso3}")
for _g in "EU DE FR IT ES AT HU SI HR RS RO BG GR PL TR AL".split():
    _add(f"strat.{_g.lower()}.gini", "Inequality of income after tax (Gini)", "index 0 to 100", "1y", "last", G, _g, f"eurostat:ilc_di12?statinfo=GINI_HND&age=TOTAL&geo={_eurostat(_g)}", note="0 = all persons have the same income")
for _g in "US CN BR RU".split():
    _add(f"strat.{_g.lower()}.gini", "Inequality of income (Gini)", "index 0 to 100", "1y", "last", G, _g, f"worldbank:{_g}/SI.POV.GINI", note="Surveys arrive two to four years late")
for _k, _group, _name in (("top_01", "TopPt1", "the richest 0.1 %"), ("next_09", "RemainingTop1", "the next 0.9 %"), ("bottom_50", "Bottom50", "the poorer half")):
    _add(f"strat.us.wealth_share.{_k}", f"Share of household wealth of {_name}", "%", "1q", "last", G, "US", f"dfa:networth-shares/{_group}/Net worth",
         note="New base in December 2026 from the household survey of 2025: older reports gave the richest a larger share")
_add("strat.world.undernourished", "Undernourished persons", "% of population", "1y", "last", G, "WORLD", "worldbank:1W/SN.ITK.DEFC.ZS", note="FAO; the newest year arrives in July of the next year or later")
