"""Equities: markets by country, style, sector and theme, important companies, valuation, volatility and flows. Also the sales of the chip industry.

Few official index levels are free to store. Without one, the series is the net asset value (NAV) of a fund that follows the index: the
name says so, and the ID of a market ends with _fund. A later official level thus gets an own ID. Sectors and themes are always funds,
except in Switzerland. The history of a company on Xetra and in Taiwan starts with the first snapshot."""
from ..geo import GEO
from ..model import F, S

SERIES = []
ISO2 = {g.iso3: g.code for g in GEO.values() if g.iso3}


def add(id, name, unit, geo, *refs, freq="1d", agg="last", topic="Equities", adj="", note="", tol=0.005):
    SERIES.append(S(id, name, unit, freq, agg, topic, geo, refs, adj, note, tol))


# ---------------------------------------------------------------- official index levels, daily
_SNB = "The Swiss National Bank publishes the daily values one to two weeks later."
for _id, _name, _geo, _ref, _note in (
        ("us.dow", "Dow Jones Industrial Average", "US", "nbb:DF_STOCCOM/D.DOWJ", ""),
        ("eu.stoxx50", "STOXX Europe 50", "EU", "nbb:DF_STOCCOM/D.DJIDX", "Large companies of the EU, the United Kingdom and Switzerland."),
        ("be.bel20", "BEL 20", "BE", "nbb:DF_STOCCOM/D.BEL20", ""),
        ("es.ibex", "IBEX 35", "ES", "bde:ti_1_6/DBLEESI100000000IBDI.B", ""),
        ("ch.smi", "SMI", "CH", "snb:capchstocki/SMISMIDR", _SNB),
        ("hr.crobex", "CROBEX", "HR", "zse:zagreb/index/HRZB00ICBEX6", "Without dividends."),
        ("hr.crobextr", "CROBEXtr, with dividends", "HR", "zse:zagreb/index/HRZB00ICBTR6", ""),
        ("hr.crobexnutris", "CROBEXnutris, food companies", "HR", "zse:zagreb/index/HRZB00ICBEN7", ""),
        ("hr.adriaprime", "ADRIAprime, prime market of Zagreb and Ljubljana", "HR", "zse:zagreb/index/HRZB00IADPR4", ""),
        ("si.sbitop", "SBITOP", "SI", "zse:ljubljana/index/SI0026109882", ""),
        ("rs.belex15", "BELEX15", "RS", "belex:belex15", ""),
        ("ba.sasx10", "SASX-10, Sarajevo", "BA", "sase:SASX-10", "The source gives only the last 12 months."),
        ("ba.birs", "BIRS, Banja Luka", "BA", "blse:birs", ""),
        ("hu.bux", "BUX, with dividends", "HU", "bse_hu:BUX", ""),
        ("hu.bumix", "BUMIX, medium and small companies", "HU", "bse_hu:BUMIX", ""),
        ("eu.cetop", "CETOP, large companies of Central Europe", "EU", "bse_hu:CETOP", ""),
        ("jp.nikkei", "Nikkei 225", "JP", "nbb:DF_STOCCOM/D.NIKK", ""),
        ("cn.csi300", "CSI 300, Shanghai and Shenzhen", "CN", "csi:000300/close", ""),
        ("cn.sse", "SSE Composite, Shanghai", "CN", "csi:000001/close", ""),
        ("cn.star50", "STAR 50, technology in Shanghai", "CN", "csi:000688/close", "87 % of the weight is information technology (December 2026)."),
        ("tw.taiex", "TAIEX", "TW", "twse:index/TAIEX", "The source gives only the days of the present month."),
        ("br.ibovespa", "Ibovespa, with dividends", "BR", "b3:IBOV", "")):
    add(f"eq.{_id}", _name, "index points", _geo, _ref, note=_note)

# ---------------------------------------------------------------- funds that follow an index, daily
_ACC = "Net asset value of a fund that keeps the dividends: the index with dividends, minus costs."
_DIST = "Net asset value of a fund that pays the dividends out: the value falls on these days."
_LOCAL = {"US": "USD", "GB": "GBP", "JP": "JPY", "CH": "CHF", "EA": "EUR", "DE": "EUR", "FR": "EUR", "IT": "EUR", "GR": "EUR"}


def fund(id, name, geo, currency, ref, note="", text=_ACC):
    rate = "" if _LOCAL.get(geo) == currency else f" In {currency}, so exchange rates have an effect."
    add(f"eq.{id}", name, f"{currency} per share", geo, ref, note=f"{text}{rate} {note}".strip())


for _id, _name, _geo, _cur, _isin, _note in (
        ("world.msci_world", "MSCI World", "WORLD", "USD", "LU1681043672", ""),
        ("world.msci_acwi", "MSCI World and emerging markets (ACWI)", "WORLD", "USD", "LU1829220133", ""),
        ("world.ex_us", "MSCI World without the US", "WORLD", "USD", "IE00085PWS28", ""),
        ("emg.msci_em", "MSCI Emerging Markets", "EMG", "USD", "LU1681045453", ""),
        ("emg.ex_china", "MSCI Emerging Markets without China", "EMG", "USD", "LU2009202107", ""),
        ("emg.asia", "MSCI Asia without Japan", "EMG", "EUR", "LU1900068161", ""),
        ("emg.latin_america", "MSCI Latin America", "EMG", "USD", "LU1681045297", ""),
        ("emg.eastern_europe", "MSCI Eastern Europe without Russia", "EMG", "EUR", "LU1900066462", "The index was CECE until 2018-12-06."),
        ("emg.africa", "SGI Pan Africa", "EMG", "EUR", "LU1287022708", ""),
        ("us.nasdaq100", "Nasdaq-100", "US", "USD", "LU1681038326", ""),
        ("us.russell2000", "Russell 2000, small companies", "US", "USD", "LU1681038839", ""),
        ("us.sp500_equal", "S&P 500 with equal weights", "US", "USD", "LU2991918421", ""),
        ("us.mega_cap", "MSCI USA, the largest companies", "US", "USD", "IE000YBGJ9I4", ""),
        ("us.ex_mega_cap", "MSCI USA without the largest companies", "US", "USD", "IE000XL4IXU1", ""),
        ("us.buyback", "S&P 500, companies with large buybacks", "US", "USD", "LU1681048556", ""),
        ("eu.stoxx600", "STOXX Europe 600", "EU", "EUR", "LU0908500753", "The index was MSCI Europe until 2015-01-15."),
        ("ea.eurostoxx50", "Euro Stoxx 50", "EA", "EUR", "LU1681047236", ""),
        ("eu.nordic", "MSCI Nordic Countries", "EU", "EUR", "LU1681044647", ""),
        ("eu.value", "MSCI Europe, value", "EU", "EUR", "LU1681042518", ""),
        ("eu.growth", "MSCI Europe, growth", "EU", "EUR", "LU1681042435", ""),
        ("eu.momentum", "MSCI Europe, momentum", "EU", "EUR", "LU1681041460", ""),
        ("eu.quality", "MSCI Europe, quality", "EU", "EUR", "LU1681041890", ""),
        ("eu.min_vol", "MSCI Europe, low volatility", "EU", "EUR", "LU1681041627", ""),
        ("eu.dividend", "MSCI Europe, high dividends", "EU", "EUR", "LU1681041973", ""),
        ("de.dax", "DAX", "DE", "EUR", "LU0252633754", ""),
        ("gb.ftse100", "FTSE 100", "GB", "GBP", "LU1650492173", ""),
        ("ch.msci", "MSCI Switzerland", "CH", "CHF", "LU1681044993", ""),
        ("tr.msci", "MSCI Turkey", "TR", "EUR", "LU1900067601", ""),
        ("cn.msci", "MSCI China, mostly shares in Hong Kong and New York", "CN", "USD", "LU1841731745", ""),
        ("kr.msci", "MSCI Korea", "KR", "EUR", "LU1900066975", ""),
        ("in.msci", "MSCI India", "IN", "USD", "FR0010375766", ""),
        ("id.msci", "MSCI Indonesia", "ID", "EUR", "LU1900065811", "")):
    fund(f"{_id}_fund", f"{_name} (fund, NAV)", _geo, _cur, f"amundi:{_isin}", _note)
for _id, _name, _geo, _cur, _isin, _note in (
        ("de.mdax", "MDAX, medium companies", "DE", "EUR", "FR0011857234", ""),
        ("de.tecdax", "TecDAX, technology", "DE", "EUR", "DE000ETF9082", ""),
        ("fr.cac40", "CAC 40", "FR", "EUR", "FR0007052782", ""),
        ("it.ftsemib", "FTSE MIB", "IT", "EUR", "FR0010010827", ""),
        ("gb.mid_small", "UK medium and small companies", "GB", "GBP", "LU2182388152", ""),
        ("gr.msci", "MSCI Greece", "GR", "EUR", "FR0010405431", "The index was FTSE/ATHEX until 2019-01-18."),
        ("jp.topix", "TOPIX", "JP", "JPY", "FR0010377028", ""),
        ("au.asx200", "S&P/ASX 200", "AU", "EUR", "LU0496786905", "")):
    fund(f"{_id}_fund", f"{_name} (fund, NAV)", _geo, _cur, f"amundi:{_isin}", _note, _DIST)
_SMALL = "A small fund: it can move less than its index."
for _geo, _id, _name, _key in (("RO", "bet", "BET", "ExpatRomaniaBET"), ("BG", "sofix", "SOFIX", "ExpatBulgariaSOFIX"), ("CZ", "px", "PX", "ExpatCzechPX"),
                               ("PL", "wig20", "WIG20", "ExpatPolandWIG20"), ("MK", "mbi10", "MBI10", "ExpatMacedoniaMBI10")):
    fund(f"{_geo.lower()}.{_id}_fund", f"{_name} (fund, NAV)", _geo, "EUR", f"expat:{_key}", _SMALL)


def spdr(id, name, ticker, note="", geo="US"):
    fund(id, f"{name} (fund {ticker}, NAV)", geo, "USD", f"ssga:{ticker}/NAV", note, _DIST)


for _id, _name, _ticker in (("sp500", "S&P 500", "SPY"), ("sp400", "S&P 400, medium companies", "MDY"), ("sp500_growth", "S&P 500, growth", "SPYG"),
                            ("sp500_value", "S&P 500, value", "SPYV"), ("sp500_dividend", "S&P 500, high dividends", "SPYD")):
    spdr(f"us.{_id}_fund", _name, _ticker)

# ---------------------------------------------------------------- sectors
for _id, _name, _ticker, _note in (
        ("technology", "Technology", "XLK", ""), ("communication", "Communication services", "XLC", ""), ("consumer_discretionary", "Consumer discretionary", "XLY", ""),
        ("consumer_staples", "Consumer staples", "XLP", ""), ("energy", "Energy", "XLE", ""), ("financials", "Financials", "XLF", "It paid out its real estate part in September 2016."),
        ("health", "Health care", "XLV", ""), ("industrials", "Industrials", "XLI", ""), ("materials", "Materials", "XLB", ""), ("real_estate", "Real estate", "XLRE", ""),
        ("utilities", "Utilities", "XLU", "")):
    spdr(f"us.sector.{_id}", _name, _ticker, _note)
for _id, _name, _ticker in (
        ("semis", "Semiconductors", "XSD"), ("software", "Software and services", "XSW"), ("telecom_equipment", "Telecom and network equipment", "XTL"), ("aerospace", "Aerospace and defence", "XAR"),
        ("transport", "Airlines, freight and railways", "XTN"), ("homebuilders", "Homebuilders", "XHB"), ("banks", "Banks", "KBE"), ("regional_banks", "Regional banks", "KRE"),
        ("insurance", "Insurance", "KIE"), ("retail", "Retail", "XRT"), ("metals_mining", "Metals and mining", "XME"), ("oil_gas_production", "Oil and gas production", "XOP"),
        ("oil_services", "Oil and gas services", "XES"), ("biotech", "Biotechnology", "XBI"), ("pharma", "Pharmaceuticals", "XPH"), ("medical_equipment", "Medical equipment", "XHE"),
        ("medical_services", "Medical services", "XHS")):
    spdr(f"us.sector.{_id}", _name, _ticker, "Each company has about the same weight.")
for _id, _name, _isin in (
        ("technology", "Technology", "LU1834988518"), ("telecom", "Telecommunications", "LU1834988609"), ("consumer_discretionary", "Consumer discretionary", "LU1834988781"),
        ("consumer_staples", "Consumer staples", "LU1834985845"), ("energy", "Energy", "LU1834988278"), ("banks", "Banks", "LU1834983477"), ("insurance", "Insurance", "LU1834987973"),
        ("health", "Health care", "LU1834986900"), ("industrials", "Industrials", "LU1834987890"), ("materials", "Basic materials, with chemicals", "LU1834983634"),
        ("basic_resources", "Basic resources, mining and steel", "LU1834983550"), ("utilities", "Utilities", "LU1834988864")):
    fund(f"eu.sector.{_id}", f"{_name} (fund STOXX Europe 600, NAV)", "EU", "EUR", f"amundi:{_isin}")
fund("eu.sector.real_estate", "Real estate (fund FTSE EPRA Nareit, NAV)", "EU", "EUR", "amundi:LU1681039480")
for _id, _name, _key in (("banks", "Banks", "BA"), ("insurance", "Insurance", "VS"), ("food", "Food, drinks and tobacco", "NGT"), ("health", "Health care", "GW")):
    add(f"eq.ch.sector.{_id}", f"{_name}, SIX index without dividends", "index points", "CH", f"snb:capchstocki/{_key}", note=_SNB + " New sector indices from 2024-10-23.")

# ---------------------------------------------------------------- themes
_NEW = "A new fund, so the history is short."
for _id, _name, _geo, _cur, _isin, _note, _text in (
        ("semis", "Semiconductors", "WORLD", "EUR", "LU1900066033@2021-11-04", "Before this history the fund had an index of Taiwan.", _ACC),
        ("memory", "Memory chips", "WORLD", "USD", "LU2023678282@2026-07-20", "It follows the memory index since about 2026-07-20: its daily moves show it, the publisher gives no date.", _ACC),
        ("robotics_ai", "Robotics and artificial intelligence", "WORLD", "EUR", "LU1861132840", "New index of the same theme from 2023-06-12.", _ACC),
        ("data_centres", "Data centres", "WORLD", "USD", "IE000GA7JQV8", _NEW, _ACC),
        ("electrification", "Electricity grids and equipment", "WORLD", "USD", "IE0004LE6CM5", _NEW, _ACC),
        ("china_tech", "China technology", "CN", "USD", "LU1681044050@2023-06-12", "Before this history the fund had the index MSCI China.", _ACC),
        ("smart_mobility", "Electric and autonomous cars", "WORLD", "USD", "LU2023679090", "", _ACC),
        ("new_energy", "Renewable energy", "WORLD", "EUR", "FR0010524777", "New index of the same theme from 2021-11-24.", _DIST),
        ("hydrogen", "Hydrogen", "WORLD", "EUR", "FR0010930644@2023-09-27", "Before this history the fund had the index MSCI Europe Energy.", _ACC),
        ("bioenergy", "Bioenergy", "WORLD", "EUR", "LU1681046006@2023-06-12", "Before this history the fund had the index MSCI World Energy.", _ACC),
        ("water", "Water", "WORLD", "EUR", "FR0010527275", "New index of the same theme from 2021-10-26.", _DIST),
        ("luxury", "Luxury goods", "WORLD", "USD", "LU1681048713", "", _ACC),
        ("defence_europe", "European defence", "EU", "EUR", "LU3038520774", "", _ACC),
        ("gold_miners", "Gold mines", "WORLD", "USD", "LU2611731824", "", _DIST),
        ("critical_metals", "Critical metals and rare earths", "WORLD", "USD", "IE000UV2SV13", _NEW, _ACC),
        ("real_estate", "Real estate of developed countries", "WORLD", "EUR", "LU1437018838", "", _ACC)):
    fund(f"theme.{_id}", f"{_name} (fund, NAV)", _geo, _cur, f"amundi:{_isin}", _note, _text)
for _id, _name, _ticker, _geo in (
        ("space", "Space and deep sea", "ROKT", "US"), ("future_security", "Cyber security, drones and surveillance", "FITE", "US"), ("clean_power", "Clean power", "CNRG", "US"),
        ("innovation", "New technologies, all themes", "KOMP", "US"), ("natural_resources", "Energy, metals and agriculture", "GNR", "WORLD")):
    spdr(f"theme.{_id}", _name, _ticker, "Only companies with shares on US exchanges." if _geo == "US" else "", _geo)
for _id, _name, _ticker in (("video_games", "Video games and e-sports", "ESPO"), ("agribusiness", "Agribusiness: machines, seeds, fertilisers, food", "MOO")):
    fund(f"theme.{_id}", f"{_name} (fund {_ticker}, NAV)", "WORLD", "USD", f"vaneck:{_ticker}", "", _DIST)

# ---------------------------------------------------------------- share prices of all countries, monthly
_AVG = "Average of the month, a broad national index."
for _c in ("AUS AUT BEL BGR BRA CAN CHE CHN COL CRI CZE DEU DNK EA20 ESP EST FIN FRA GBR GRC HRV HUN IDN IND IRL ISL ISR ITA JPN KOR LTU LUX LVA MEX NLD NOR NZL POL PRT ROU RUS "
           "SVK SVN SWE TUR USA ZAF").split():
    _g = "EA" if _c == "EA20" else ISO2[_c]
    add(f"eq.{_g.lower()}.shares", "Share prices", "index 2015=100", _g, f"oecd:OECD.SDD.STES,DSD_STES@DF_FINMARK/{_c}.M.SHARE.IX._Z._Z._Z._Z.N", freq="1m", agg="avg", note=_AVG)
for _c in "ARG CHL HKG MUS MYS PHL THA".split():
    _g = ISO2[_c]
    add(f"eq.{_g.lower()}.shares", "Share prices", "index 2010=100", _g, f"imf:IMF.STA,MFS_FMP/{_c}.EQTS.PA_IX.M", freq="1m", agg="avg",
        note=_AVG + (" The level has a break in January 2014." if _g == "AR" else ""))
for _c in "BGD BIH KWT MAR MKD MNE QAT TTO UKR".split():
    _g = ISO2[_c]
    add(f"eq.{_g.lower()}.shares", "Share prices", "index 2010-12=100", _g, f"imf:IMF.STA,MFS_FMP/{_c}.EQTS.EOP_IX.M", freq="1m", note="End of the month, a broad national index. The IMF gets some values three to five months later.")
add("eq.tw.shares", "Share prices", "index 1966=100", "TW", "datagovtw:6099/領先指標構成項目.csv/股價指數(Index1966=100)", freq="1m", agg="avg", note="Average of the month, all shares on the exchange (TAIEX).")

# ---------------------------------------------------------------- valuation, size and volatility
add("eq.us.sp500_avg", "S&P 500, average of the month", "index points", "US", "shiller:price", "ecb:FM/M.US.USD.DS.EI.S_PCOMP.HSTA", freq="1m", agg="avg", note="Without dividends. The newest month is an estimate until it is complete.")
add("eq.ea.eurostoxx50_avg", "Euro Stoxx 50, average of the month", "index points", "EA", "ecb:FM/M.U2.EUR.DS.EI.DJES50I.HSTA", freq="1m", agg="avg", note="Without dividends.")
add("eq.us.sp500_earnings", "S&P 500, reported profit of the last 12 months", "USD per index unit", "US", "shiller:earnings", freq="1q", note="Robert Shiller. Nominal.")
add("eq.us.sp500_dividend", "S&P 500, dividends of the last 12 months", "USD per index unit", "US", "shiller:dividend", freq="1q", note="Robert Shiller. Nominal.")
add("eq.us.cape", "S&P 500, price to real profit of ten years (CAPE)", "ratio", "US", "shiller:cape", freq="1m", note="Robert Shiller. The newest profits are estimates.")
add("eq.us.erp", "S&P 500, equity risk premium in the price", "%", "US", "damodaran:ERP (T12 m with sustainable payout)", freq="1m", note="Aswath Damodaran, start of the month: expected return minus the yield of 10-year Treasury bonds.")
add("eq.cn.csi300_pe", "CSI 300, price to profit of the last 12 months", "ratio", "CN", "csi:000300/peg")
for _g in "AE AT AU BG BR CA CH CL CN CO CZ DE EG ES GR HK HR HU ID IL JP KR KW KZ MA MX MY NG NZ PE PH PK PL QA RO SA SG SI TH TR US VN ZA".split():
    add(f"eq.{_g.lower()}.market_cap_gdp", "Market value of listed companies", "% of GDP", _g, f"worldbank:{_g}/CM.MKT.LCAP.GD.ZS", freq="1y",
        note="The World Bank has no value for 2025 yet." if _g == "IL" else "")
add("eq.world.market_cap_gdp", "Market value of listed companies", "% of GDP", "WORLD", "worldbank:1W/CM.MKT.LCAP.GD.ZS", freq="1y")
add("eq.us.market_cap", "Market value of US listed companies", "USD mn", "US", "dbnomics:FED/Z1/LM883164115.Q", freq="1q", note="Financial accounts of the Federal Reserve Board.")
add("eq.de.market_cap", "Market value of German listed companies", "EUR mn", "DE", "bundesbank:BBSHI/M.UML.KW.B.A.A._Z.A._T", freq="1m")
add("eq.us.vix_futures_fund", "VIX futures, S&P 500 (fund, NAV)", "USD per share", "US", "amundi:LU0832435464",
    note="A rise shows fear. The fund loses value with time, so only the moves of some weeks have a meaning. No free source permits to store the VIX.")
add("eq.es.ibex_volatility", "IBEX 35, volatility in the prices of options", "% a year", "ES", "bde:si_1_2/DPUDTGC110BB", note="Options with the next expiry.")
add("eq.es.ibex_volatility_3m", "IBEX 35, volatility of the last 3 months", "% a year", "ES", "bde:si_1_2/DPUDTGC000VR")

# ---------------------------------------------------------------- who buys: flows
_Z1 = "Financial accounts of the Federal Reserve Board, flow of the quarter, not a yearly rate."
for _id, _name, _code in (("issuance", "New shares minus buybacks of companies, without banks", "FU103164105"), ("purchases.etf", "Purchases of shares by exchange traded funds", "FU563064100"),
                          ("purchases.mutual_funds", "Purchases of shares by mutual funds", "FU653064100"), ("purchases.households", "Purchases of shares by households, direct", "FU153064105"),
                          ("purchases.foreign", "Purchases of US shares by foreign investors", "FU263064105")):
    add(f"eq.us.{_id}", _name, "USD mn", "US", f"dbnomics:FED/Z1/{_code}.Q", freq="1q", agg="sum", adj="NSA", note=_Z1)
add("eq.us.margin_loans", "Loans of brokers to customers (margin)", "USD mn", "US", "dbnomics:FED/Z1/FL663067003.Q", freq="1q", note="Financial accounts of the Federal Reserve Board. With other claims on customers.")
for _id, _ticker, _name in (("sp500_fund", "SPY", "S&P 500"), ("sector.technology", "XLK", "technology"), ("sector.financials", "XLF", "financials"), ("sector.energy", "XLE", "energy")):
    add(f"eq.us.{_id}.shares", f"Number of shares of the fund {_ticker}, {_name}", "shares", "US", f"ssga:{_ticker}/Shares Outstanding", note="More shares: money flows into the fund. Before a split, in present shares.")

# ---------------------------------------------------------------- companies: ticker, country, ISIN, name. EU: a company of more than one country
_XETRA = """
nvda US US67066G1040 NVIDIA
amd US US0079031078 AMD
intc US US4581401001 Intel
avgo US US11135F1012 Broadcom
qcom US US7475251036 Qualcomm
mrvl US US5738741041 Marvell
txn US US8825081040 Texas Instruments
mu US US5951121038 Micron
sndk US US80004C2008 Sandisk
asml NL NL0010273215 ASML
amat US US0382221051 Applied Materials
lrcx US US5128073062 Lam Research
klac US US4824801009 KLA
ifx DE DE0006231004 Infineon
stm EU NL0000226223 STMicroelectronics
smci US US86800U3023 Super Micro
dell US US24703L2025 Dell
anet US US0404132054 Arista Networks
vrt US US92537N1081 Vertiv
su FR FR0000121972 Schneider Electric
crwv US US21873S1087 CoreWeave
msft US US5949181045 Microsoft
googl US US02079K3059 Alphabet
amzn US US0231351067 Amazon
meta US US30303M1027 Meta
aapl US US0378331005 Apple
orcl US US68389X1054 Oracle
ibm US US4592001014 IBM
sap DE DE0007164600 SAP
crm US US79466L3024 Salesforce
now US US81762P1021 ServiceNow
pltr US US69608A1088 Palantir
adbe US US00724F1012 Adobe
csco US US17275R1023 Cisco
nflx US US64110L1061 Netflix
ttwo US US8740541094 Take-Two
rblx US US7710491033 Roblox
u US US91332U1016 Unity Software
tsla US US88160R1014 Tesla
vow3 DE DE0007664039 Volkswagen
bmw DE DE0005190003 BMW
mbg DE DE0007100000 Mercedes-Benz
p911 DE DE000PAG9113 Porsche AG
stla EU NL00150001Q9 Stellantis
race IT NL0011585146 Ferrari
rno FR FR0000131906 Renault
f US US3453708600 Ford
gm US US37045V1008 General Motors
con DE DE0005439004 Continental
dtg DE DE000DTR0CK8 Daimler Truck
ba US US0970231058 Boeing
air EU NL0000235190 Airbus
ge US US3696043013 GE Aerospace
saf FR FR0000073272 Safran
rr GB GB00B63H8491 Rolls-Royce
mtx DE DE000A0D9PT0 MTU Aero Engines
hona US US43849R1059 Honeywell Aerospace
hon US US4385162056 Honeywell International
rtx US US75513E1010 RTX
lmt US US5398301094 Lockheed Martin
rhm DE DE0007030009 Rheinmetall
hag DE DE000HAG0005 Hensoldt
bae GB GB0002634946 BAE Systems
ldo IT IT0003856405 Leonardo
lha DE DE0008232125 Lufthansa
cvx US US1667641005 Chevron
shel GB GB00BP6MXD84 Shell
tte FR FR0000120271 TotalEnergies
bp GB GB0007980591 BP
eni IT IT0003132476 Eni
omv AT AT0000743059 OMV
enr DE DE000ENER6Y0 Siemens Energy
eoan DE DE000ENAG999 E.ON
rwe DE DE0007037129 RWE
vws DK DK0061539921 Vestas
nesn CH CH0038863350 Nestlé
bn FR FR0000120644 Danone
mdlz US US6092071058 Mondelez
ko US US1912161007 Coca-Cola
pep US US7134481081 PepsiCo
mcd US US5801351017 McDonald's
wmt US US9311421039 Walmart
adm US US0394831020 Archer Daniels Midland
de US US2441991054 Deere
bayn DE DE000BAY0017 Bayer
sdf DE DE000KSAG888 K+S
szu DE DE0007297004 Südzucker
kws DE DE0007074007 KWS Saat
lly US US5324571083 Eli Lilly
novo DK DK0062498333 Novo Nordisk
mc FR FR0000121014 LVMH
sie DE DE0007236101 Siemens
bas DE DE000BASF111 BASF
dte DE DE0005557508 Deutsche Telekom
jpm US US46625H1005 JPMorgan Chase
brk_b US US0846707026 Berkshire Hathaway
dbk DE DE0005140008 Deutsche Bank
cbk DE DE000CBK1001 Commerzbank
alv DE DE0008404005 Allianz
muv2 DE DE0008430026 Munich Re
db1 DE DE0005810055 Deutsche Börse
ebs AT AT0000652011 Erste Group
rbi AT AT0000606306 Raiffeisen Bank International
"""
for _line in _XETRA.strip().splitlines():
    _ticker, _geo, _isin, _name = _line.split(" ", 3)
    add(f"co.{_ticker}", f"{_name}, share price", "EUR per share", _geo, f"xetra:{_isin}", note="Closing auction on Xetra in Frankfurt.")
    add(f"co.{_ticker}.gettex", f"{_name}, share price on gettex", "EUR per share", _geo, f"sparcero:{_isin}/xetra",
        note="Last trade in Munich by 17:35 Frankfurt time. Adjusted for share splits.")
for _site, _geo, _rows in (
        ("zagreb", "HR", (("koei", "HRKOEIRA0009", "Končar, electrical equipment"), ("kodt", "HRKODTRA0007", "Končar D&ST, transformers"), ("dlkv", "HRDLKVRA0006", "Dalekovod, power lines"),
                          ("span", "HRSPANRA0007", "Span, information technology"), ("ernt", "HRERNTRA0000", "Ericsson Nikola Tesla"), ("ht", "HRHT00RA0005", "Hrvatski Telekom"),
                          ("podr", "HRPODRRA0004", "Podravka, food and medicines"), ("atgr", "HRATGRRA0003", "Atlantic Grupa, food"), ("adpl", "HRADPLRA0006", "AD Plastik, car parts"),
                          ("rivp", "HRRIVPRA0000", "Valamar Riviera, tourism"), ("arnt", "HRARNTRA0004", "Arena Hospitality, tourism"), ("adrs2", "HRADRSPA0009", "Adris, preference share, insurance and tourism"),
                          ("zaba", "HRZABARA0009", "Zagrebačka banka"), ("ina", "HRINA0RA0007", "INA, oil and gas"))),
        ("ljubljana", "SI", (("krkg", "SI0031102120", "Krka, medicines"), ("nlbr", "SI0021117344", "NLB, bank"), ("petg", "SI0031102153", "Petrol, fuels"),
                             ("lkpg", "SI0031101346", "Luka Koper, port"), ("zvtg", "SI0021111651", "Zavarovalnica Triglav, insurance")))):
    for _ticker, _isin, _name in _rows:
        add(f"co.{_ticker}", f"{_name}, share price", "EUR per share", _geo, f"zse:{_site}/share/{_isin}", note="Last price of the day" + (". The exchange converts the prices before 2023 from kuna." if _geo == "HR" else "."))
for _ticker, _name in (("OTP", "OTP, bank"), ("MOL", "MOL, oil and gas"), ("RICHTER", "Richter, medicines")):
    add(f"co.{_ticker.lower()}", f"{_name}, share price", "HUF per share", "HU", f"bse_hu:{_ticker}")
for _id, _code, _name in (("tsm", 2330, "TSMC"), ("mediatek", 2454, "MediaTek"), ("umc", 2303, "UMC"), ("ase", 3711, "ASE Technology"), ("nanya", 2408, "Nanya, memory chips"), ("honhai", 2317, "Hon Hai (Foxconn)"),
                          ("quanta", 2382, "Quanta, AI servers"), ("wistron", 3231, "Wistron, AI servers"), ("wiwynn", 6669, "Wiwynn, AI servers"), ("delta", 2308, "Delta Electronics, power supplies")):
    add(f"co.{_id}", f"{_name}, share price", "TWD per share", "TW", f"twse:share/{_code}", note="The source gives only the last trading day.")
    add(f"co.{_id}.sales", f"{_name}, sales", "TWD thousand", "TW", f"twse:revenue/{_code}", freq="1m", agg="sum", adj="NSA", note="The source gives only the last two months and the same month of the year before.")

# ---------------------------------------------------------------- sales of the chip industry
for _id, _name, _key in (("", "Sales of chips", "Worldwide"), (".americas", "Sales of chips to America", "Americas"), (".europe", "Sales of chips to Europe", "Europe"), (".japan", "Sales of chips to Japan", "Japan"),
                         (".asia_pacific", "Sales of chips to China and other Asia", "Asia Pacific")):
    add(f"world.semi_sales{_id}", _name, "USD thousand", "WORLD", f"wsts:{_key}", freq="1m", agg="sum", topic="Economic activity", adj="NSA", note="World Semiconductor Trade Statistics (WSTS), sales of the month.")

FORECASTS = [F("eq.us.sp500_avg.livingston", "eq.us.sp500_avg", "level", "1m", "poll", "Livingston Survey of the Philadelphia Fed, last day of the month", "livingston:SPIF")]
