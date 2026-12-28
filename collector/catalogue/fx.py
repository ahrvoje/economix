"""Currencies: exchange rates, effective rates, reserves, capital flows across borders, purchasing power, crypto assets."""
from ..geo import GEO, eurostat
from ..model import F, S

SERIES = []


def add(id, name, unit, freq, agg, geo, refs, note="", topic="Currencies", tol=0.005):
    SERIES.append(S(id, name, unit, freq, agg, topic, geo, refs, "", note, tol))


# ---------------------------------------------------------------- exchange rates
# Currency, country, name. The first list has a reference rate of the ECB, the others do not.
ECB = """
JPY JP yen
GBP GB pound sterling
CHF CH Swiss franc
SEK SE Swedish krona
NOK NO Norwegian krone
DKK DK Danish krone
ISK IS Icelandic krona
PLN PL zloty
CZK CZ Czech koruna
HUF HU forint
RON RO Romanian leu
TRY TR Turkish lira
AUD AU Australian dollar
NZD NZ New Zealand dollar
CAD CA Canadian dollar
CNY CN renminbi
HKD HK Hong Kong dollar
KRW KR won
INR IN Indian rupee
IDR ID rupiah
MYR MY ringgit
PHP PH Philippine peso
SGD SG Singapore dollar
THB TH baht
BRL BR real
MXN MX Mexican peso
ZAR ZA rand
ILS IL shekel
"""
OTHER = """
TWD TW Taiwan dollar
VND VN dong
CLP CL Chilean peso
COP CO Colombian peso
PEN PE sol
ARS AR Argentine peso
NGN NG naira
EGP EG Egyptian pound
KES KE Kenyan shilling
SAR SA Saudi riyal
AED AE UAE dirham
RUB RU rouble
UAH UA hryvnia
KZT KZ tenge
RSD RS Serbian dinar
BAM BA convertible mark
MKD MK denar
ALL AL lek
"""
WORLD = """
PKR PK Pakistani rupee
BDT BD taka
LKR LK Sri Lankan rupee
KHR KH riel
MNT MN tugrik
GEL GE lari
AMD AM dram
AZN AZ Azerbaijani manat
BYN BY Belarusian rouble
MDL MD Moldovan leu
UZS UZ sum
IQD IQ Iraqi dinar
IRR IR Iranian rial
LBP LB Lebanese pound
KWD KW Kuwaiti dinar
MAD MA Moroccan dirham
DZD DZ Algerian dinar
TND TN Tunisian dinar
LYD LY Libyan dinar
ETB ET birr
GHS GH cedi
AOA AO kwanza
TZS TZ Tanzanian shilling
UGX UG Ugandan shilling
ZMW ZM Zambian kwacha
CDF CD Congolese franc
MZN MZ metical
VES VE bolivar
BOB BO boliviano
PYG PY guarani
UYU UY Uruguayan peso
CRC CR colon
DOP DO Dominican peso
GTQ GT quetzal
"""
# Second sources for the price of the dollar: release H.10 of the Federal Reserve, or the BIS
H10 = dict(ZAR="SF", BRL="BZ", CAD="CA", CNY="CH", DKK="DN", HKD="HK", INR="IN", JPY="JA", MYR="MA", MXN="MX", NOK="NO", SGD="SI", KRW="KO",
           SEK="SD", CHF="SZ", TWD="TA", THB="TH", LKR="SL")
H10_USD = dict(EUR="EU", GBP="UK", AUD="AL", NZD="NZ")              # these are US dollars for one unit
BIS = "CLP COP PEN SAR AED RUB UAH RSD MKD ALL KWD DZD UYU".split()
FIX = "Reference rate of the ECB, set at about 14:15 CET."
CROSS = "Cross rate from the reference rates of the ECB, set at about 14:15 CET."
BANK = "Indicative rate from institutional or market sources, collected by Banca d'Italia."
MEAN = "Average of the official rates of the central banks that publish this currency, calculated by Frankfurter. It can change slightly for two days."
HOUR = " The second source is set at another hour of the day, so a difference of 1% is permitted."
NOTES = dict(DKK=" ERM II: 7.46038 for 1 EUR, band 2.25%.", HKD=" Peg: 7.75 to 7.85 for 1 USD.", SAR=" Peg: 3.75 for 1 USD.", AED=" Peg: 3.6725 for 1 USD.", BAM=" Currency board: 1.95583 for 1 EUR.")
NOTES |= dict.fromkeys("IRR LYD DZD VES ETB IQD".split(), " In the parallel market the dollar costs more.")
NOTES["IRR"] += " The step in January 2026 is the end of the old official rate of 42,000, not a move of the market. Uncertain: in September 2026 Banca d'Italia had a rate 28% higher, in November both agreed."
NOTES["VES"] += " New unit since October 2021, worth a million old ones: older rates are left out."
NOTES["IQD"] += " Until February 2004 this is the old official rate of 0.31, which the market did not use."
NOTES["LBP"] = " The official rate followed the market only in two steps, in 2023 and in 2024."
NO_BANK = "RUB BYN IRR".split()              # Banca d'Italia has no present rate of these


def rows(table):
    return [line.split(" ", 2) for line in table.strip().splitlines()]


def other(pair, c, *second):
    """Sources and note for a currency without a reference rate of the ECB. The average is the second source if there is no better one."""
    mean = f"frankfurter:all/{pair}"
    refs = (mean, *second) if c in NO_BANK else (f"bdifx:{pair}", *(second or (mean,)))
    return refs, (MEAN if c in NO_BANK else BANK) + NOTES.get(c, "") + (HOUR.replace("1%", "2%") if len(refs) > 1 else "")


add("fx.eurusd", "EUR/USD", "USD per EUR", "1d", "last", "EA", ("ecb:EXR/D.USD.EUR.SP00.A", "frb:H10/RXI$US_N.B.EU", "frankfurter:cnb/EUR/USD"), FIX + HOUR, tol=0.01)
for c, geo, name in rows(ECB):
    add(f"fx.eur{c.lower()}", f"EUR/{c}, {name}", f"{c} per EUR", "1d", "last", geo, (f"ecb:EXR/D.{c}.EUR.SP00.A", f"frankfurter:cnb/EUR/{c}"), FIX + NOTES.get(c, "") + HOUR, tol=0.01)
    if c in H10_USD:
        add(f"fx.{c.lower()}usd", f"{c}/USD, {name}", f"USD per {c}", "1d", "last", geo, (f"bdifx:{c}/USD", f"frb:H10/RXI$US_N.B.{H10_USD[c]}"), CROSS + HOUR, tol=0.01)
    else:
        second = ("bcb:1",) if c == "BRL" else ()
        second += (f"frb:H10/RXI_N.B.{H10[c]}",) if c in H10 else (f"frankfurter:cnb/USD/{c}",)
        add(f"fx.usd{c.lower()}", f"USD/{c}, {name}", f"{c} per USD", "1d", "last", geo, (f"bdifx:USD/{c}", *second), CROSS + NOTES.get(c, "") + HOUR, tol=0.01)
for c, geo, name in rows(OTHER) + rows(WORLD):
    second = ("bcra:5",) if c == "ARS" else (f"frb:H10/RXI_N.B.{H10[c]}",) if c in H10 else (f"bis:WS_XRU/D.{geo}.{c}.A",) if c in BIS else ()
    add(f"fx.usd{c.lower()}", f"USD/{c}, {name}", f"{c} per USD", "1d", "last", geo, *other(f"USD/{c}", c, *second), tol=0.02)
for c, geo, name in rows(OTHER):
    add(f"fx.eur{c.lower()}", f"EUR/{c}, {name}", f"{c} per EUR", "1d", "last", geo, *other(f"EUR/{c}", c), tol=0.02)
add("fx.audjpy", "AUD/JPY, Australian dollar in yen", "JPY per AUD", "1d", "last", "AU", "frankfurter:ecb/AUD/JPY", CROSS + " Market barometer of the appetite for risk.")
for c, name in (("USD", "US dollar"), ("EUR", "euro")):
    add(f"fx.{c.lower()}cny.fixing", f"Central parity of the renminbi against the {name}", f"CNY per 100 {c}", "1d", "last", "CN", f"safe:parity/{c}",
        "Set each morning by the People's Bank of China. The market rate can move not more than 2% from the parity with the dollar.")

# Decades of history for the monthly to yearly scales: end of month, units of the currency for one dollar
for c, area, name in (("EUR", "DE", "euro, German mark before 1999"), ("JPY", "JP", "yen"), ("GBP", "GB", "pound sterling"), ("CHF", "CH", "Swiss franc"), ("CAD", "CA", "Canadian dollar"),
                      ("AUD", "AU", "Australian dollar"), ("NZD", "NZ", "New Zealand dollar"), ("SEK", "SE", "Swedish krona"), ("CNY", "CN", "renminbi"), ("INR", "IN", "Indian rupee"), ("KRW", "KR", "won"), ("ZAR", "ZA", "rand"), ("MXN", "MX", "Mexican peso")):
    add(f"fx.usd{c.lower()}.long", f"USD/{c}, {name}, long history", f"{c} per USD", "1m", "last", "EA" if c == "EUR" else area, f"bis:WS_XRU/M.{area}.{c}.E", "End of the month.")

# Forecasts are averages of a quarter or of a year. These series have the same basis, so an estimate and its outcome can be compared.
for id, name, unit, geo, ref in (("fx.eurusd", "EUR/USD", "USD per EUR", "EA", "ecb:EXR/M.USD.EUR.SP00.A"), ("fx.eurczk", "EUR/CZK, Czech koruna", "CZK per EUR", "CZ", "ecb:EXR/M.CZK.EUR.SP00.A"),
                                 ("fx.eurnok", "EUR/NOK, Norwegian krone", "NOK per EUR", "NO", "ecb:EXR/M.NOK.EUR.SP00.A"), ("fx.usdrub", "USD/RUB, rouble", "RUB per USD", "RU", "bis:WS_XRU/M.RU.RUB.A")):
    add(f"{id}.avg", f"{name}, average of the period", unit, "1m", "avg", geo, ref, "Average of the daily rates, for the comparison with forecasts.")
for c, name in (("USD", "dollar"), ("EUR", "euro")):
    add(f"jp.tankan_{c.lower()}jpy", f"Exchange rate of the {name} that large manufacturers assume", f"JPY per {c}", "1q", "last", "JP", f"tankanfx:{c}",
        "Tankan survey of the Bank of Japan, for the fiscal year from April to March. If the market rate is higher, exporters earn more than planned.")

# ---------------------------------------------------------------- effective exchange rates
for key, code, name in (("broad", "B", "broad"), ("afe", "N", "advanced foreign economies"), ("eme", "O", "emerging market economies")):
    add(f"us.usd_index.{key}", f"US dollar index of the Federal Reserve, {name}, nominal", "index Jan 2006=100", "1d", "last", "US", f"frb:H10/JRXWTF{code}_N.B",
        "New York noon rates, published each Monday for the week before.")
for n, code in ((17, "E02"), (40, "E03")):
    add(f"ea.eer{n}", f"Effective exchange rate of the euro, nominal, {n} partners", "index Q1 1999=100", "1d", "last", "EA", f"ecb:EXR/D.{code}.EUR.EN00.A", "Daily index of the ECB.")
    add(f"ea.eer{n}.real", f"Effective exchange rate of the euro, real (consumer prices), {n} partners", "index Q1 1999=100", "1m", "avg", "EA", f"ecb:EXR/M.{code}.EUR.ERC0.A", "Monthly index of the ECB.")
EER = """AE AR AT AU BA BE BG BR CA CH CL CN CO CY CZ DE DK DZ EE ES FI FR GB GR HK HR HU ID IE IL IN IS IT JP KR LT LU LV MA MK MT MX MY NL NO NZ PE PH PL PT
RO RS RU SA SE SG SI SK TH TR TW US XM ZA""".split()
for area in EER:
    geo = "EA" if area == "XM" else area
    add(f"{geo.lower()}.neer", "Effective exchange rate, nominal, 64 economies", "index 2020=100", "1d", "last", geo, f"bis:WS_EER/D.N.B.{area}", "An increase is an appreciation. The data are about one week late.")
    add(f"{geo.lower()}.reer", "Effective exchange rate, real (consumer prices), 64 economies", "index 2020=100", "1m", "avg", geo, f"bis:WS_EER/M.R.B.{area}", "An increase is a loss of price competitiveness.")
for area in "US XM JP GB CH CA AU KR MX SE".split():
    geo = "EA" if area == "XM" else area
    add(f"{geo.lower()}.reer_narrow", "Effective exchange rate, real, since 1964, 27 economies", "index 2020=100", "1m", "avg", geo, f"bis:WS_EER/M.R.N.{area}", "Long history for the comparison with past cycles.")

for geo in "EU EA BE BG CZ DK DE EE IE GR ES FR HR IT CY LV LT LU HU MT NL AT PL PT RO SI SK FI SE NO CH GB TR US JP CN KR CA MX BR AU".split():
    add(f"{geo.lower()}.reer_ulc", "Effective exchange rate, real (unit labour costs), 37 industrial countries", "index 2020=100", "1q", "avg", geo,
        f"eurostat:ert_eff_ic_q?freq=Q&exch_rt=REER_IC37_ULCT&unit=I20&geo={'EA21' if geo == 'EA' else eurostat(geo)}", "An increase shows that wages grow faster than productivity, compared with the trade partners.")

# ---------------------------------------------------------------- official reserves
IL = "imf:IMF.STA,IL/{}.{}.M"
CODES = {"WORLD": "G001", "ADV": "G110", "EMG": "G200", "XK": "KOS"}           # Kosovo has another code at the IMF than in geo.py
LATE = {"CN": "The IMF has no data after June 2026: see cn.fx_reserves.safe for the present value.", "VN": "Vietnam reports about four months late.",
        "IQ": "Iraq reports about four months late.", "UZ": "Uzbekistan reports about five months late.", "GH": "Ghana reports about five months late.",
        "RU": "The IMF has no data after November 2025."}
LATE |= dict.fromkeys("TW KE CL KW BA AL".split(), "Reported about three months late.")
RESERVES = """WORLD ADV EMG US JP CN CH IN TW SA KR SG BR GB IL TH MX PL ID AE TR MY CZ PH NO DK CA SE HU RO AU NZ ZA AR UA KZ EG NG VN CL KW IQ QA DZ MA PK BD KE GH AO
GE AZ JO UZ UY MN TN EC CR GT DE FR IT AT GR BG SI HR RS BA MK ME AL XK""".split()
GOLD = """WORLD US DE IT FR RU CN CH IN JP NL TR PL PT UZ SA GB KZ ES AT TH BE DZ IQ EG PH SG BR SE ZA MX GR KR RO HU AU ID KW QA AE JO CZ RS BG TW PK DK AR GH FI MK AL SI""".split()
for geo in RESERVES:
    add(f"{geo.lower()}.fx_reserves", "Official reserves without gold", "USD", "1m", "last", geo, IL.format(CODES.get(geo) or GEO[geo].iso3, "RXF11_REVS.USD"), LATE.get(geo, ""))
for geo in GOLD:
    add(f"{geo.lower()}.gold_reserves", "Official gold reserves", "troy ounces", "1m", "last", geo, IL.format(CODES.get(geo) or GEO[geo].iso3, "RGV_REVS.FTO"),
        ("1 tonne = 32150.7 troy ounces. " + (LATE.get(geo, "") if geo != "CN" else "")).strip())
add("cn.fx_reserves.safe", "Foreign exchange reserves", "USD 100 mn", "1m", "last", "CN", "safe:reserves/fx", "Published on the 7th day of the next month. Without gold, SDR and the reserve position in the IMF.")
add("hk.fx_reserves", "Foreign currency reserve assets of the Exchange Fund", "USD mn", "1m", "last", "HK",
    "hkma:monthly-statistical-bulletin/ef-fc-resv-assets/fc-resv-assests/fc_resv_assets_total")
add("ru.fx_reserves", "International reserves without gold", "USD mn", "1m", "last", "RU", "cbr:mrrfXML/p2", "Value on the first day of the month. Sanctions blocked about 300 billion dollars of it in 2022.")
add("ru.reserves_total", "International reserves with gold", "USD bn", "1w", "last", "RU", "cbr:mrrf7DXML/val", "Sanctions blocked about 300 billion dollars of it in 2022.")
add("ar.reserves_daily", "International reserves of the central bank with gold", "USD mn", "1d", "last", "AR", "bcra:1", "Gross reserves. They can contain currency swaps.")
add("br.reserves_daily", "International reserves with gold", "USD mn", "1d", "last", "BR", "bcb:13621", "Cash concept.")
for code, geo, name in (("USD", "US", "US dollar"), ("EUR", "EA", "euro"), ("JPY", "JP", "yen"), ("GBP", "GB", "pound sterling"), ("CNY", "CN", "renminbi"), ("AUD", "AU", "Australian dollar"),
                        ("CAD", "CA", "Canadian dollar"), ("CHF", "CH", "Swiss franc"), ("OTHC", "WORLD", "other currencies")):
    add(f"world.reserve_share.{code.lower().replace('othc', 'other')}", f"Share of the {name} in the reserves of the world".replace("the other", "other"), "%", "1q", "last", geo,
        f"imf:IMF.STA,COFER/G001.AFXRA.CI_{code}.SHRO_PT.Q", "COFER survey of the IMF, share of the allocated reserves, published three months after the quarter.")
add("world.reserves.cofer", "Foreign exchange reserves of the world", "USD", "1q", "last", "WORLD", "imf:IMF.STA,COFER/G001.TFXRA.CI_T.NV_USD.Q", "COFER survey of the IMF.")

# How large are the reserves? Yearly indicators of the World Bank
WB = "The World Bank publishes a year in the next year; Bosnia and Herzegovina is later."
for geo in """US CN JP IN KR BR MX ID TR SA AE ZA AR EG NG PK BD VN TH MY PH KE GH UA KZ GE CL CO PE UY PL CZ HU RO IL MA TN JO RS BA MK ME AL HR""".split():
    add(f"{geo.lower()}.reserves_months", "Official reserves with gold, in months of imports", "months of imports", "1y", "last", geo, f"worldbank:{geo}/FI.RES.TOTL.MO", WB)
for geo in "CN IN BR MX ID TR ZA AR EG NG PK BD VN TH PH KE GH UA KZ GE CO PE MA TN JO RS BA MK ME AL".split():
    add(f"{geo.lower()}.short_debt_reserves", "Short-term external debt in % of official reserves", "%", "1y", "last", geo, f"worldbank:{geo}/DT.DOD.DSTC.IR.ZS", WB, "Risks")
for geo in "HR RS BA MK ME AL XK BG RO MD UA GE AM UZ IN PK BD LK NP PH MX GT SV HN CO EG MA TN JO LB NG KE GH".split():
    add(f"{geo.lower()}.remittances_gdp", "Personal remittances received", "% of GDP", "1y", "last", geo, f"worldbank:{geo}/BX.TRF.PWKR.DT.GD.ZS", WB, "Economic activity")
for geo in """US JP CN DE CH NO SG HK KR NL SA RU IN BR MX TR ID ZA AR EG AU CA NZ GB FR IT ES PT GR IE IL PL CZ HU RO BG AT SI HR RS BA MK ME AL XK UA EA""".split():
    add(f"{geo.lower()}.niip_usd", "Net international investment position", "USD", "1q", "last", geo, f"imf:IMF.STA,IIP/{'G163' if geo == 'EA' else CODES.get(geo) or GEO[geo].iso3}.NETAL_P.NIIP.USD.Q",
        "Foreign assets minus foreign liabilities at the end of the quarter. Published three to six months after the quarter; Egypt, Ireland and Russia are later.")

# ---------------------------------------------------------------- capital flows across borders
TIC = "Survey of the US Treasury (TIC), published about 45 days after the month. Holdings are assigned to the country of the custodian, not of the owner."
for geo, name in (("JP", "Japan"), ("GB", "United Kingdom"), ("CN", "China, Mainland"), ("BE", "Belgium"), ("CA", "Canada"), ("KY", "Cayman Islands"), ("LU", "Luxembourg"), ("FR", "France"), ("IE", "Ireland"),
                  ("TW", "Taiwan"), ("CH", "Switzerland"), ("SG", "Singapore"), ("HK", "Hong Kong"), ("NO", "Norway"), ("IN", "India"), ("BR", "Brazil"), ("SA", "Saudi Arabia"), ("KR", "Korea, South"),
                  ("BM", "Bermuda"), ("IL", "Israel")):
    add(f"{geo.lower()}.ust_holdings", "Holdings of US Treasury securities", "USD bn", "1m", "last", geo, f"tic:holders/{name}", TIC + " Only the largest 20 holders have numbers.", "Bonds")
add("world.ust_holdings", "Foreign holdings of US Treasury securities, total", "USD bn", "1m", "last", "WORLD", "tic:holders/Grand Total", TIC, "Bonds")
add("world.ust_holdings.official", "Foreign holdings of US Treasury securities, official holders", "USD bn", "1m", "last", "WORLD", "tic:holders/Foreign Official", TIC, "Bonds")
for key, column, name, topic in (("equities", "for_lt_eqty_pos", "US equities", "Equities"), ("corporate_bonds", "for_lt_corp_pos", "US corporate bonds", "Credit"), ("agency_bonds", "for_lt_agcy_pos", "US agency bonds", "Bonds")):
    add(f"us.foreign_holdings.{key}", f"Foreign holdings of {name}", "USD mn", "1m", "last", "US", f"tic:securities/{column}", TIC, topic)
for key, number, name in (("total", 30, "all, with bank deposits"), ("private", 31, "private investors"), ("official", 32, "official investors"), ("long_term", 19, "long-term securities, net"),
                          ("treasuries_private", 5, "Treasury bonds, private investors"), ("treasuries_official", 10, "Treasury bonds, official investors"), ("equities_private", 8, "equities, private investors")):
    add(f"us.tic_flows.{key}", f"Net capital flows into the US: {name}", "USD mn", "1m", "sum", "US", f"tic:flows/{number}", "Survey of the US Treasury (TIC), published about 45 days after the month.")
for key, code, name in (("treasuries", "RESH4FG", "Treasury securities held in custody for foreign official accounts"), ("total", "RESH4F", "All securities held in custody for foreign official accounts"),
                        ("reverse_repo", "RESPPLLRF", "Reverse repo pool of foreign official accounts"), ("swap_lines", "RESH4SCS", "Dollar swap lines with other central banks"),
                        ("repo", "RESPPALGTRF", "Dollar repo with foreign central banks (FIMA)")):
    add(f"us.fed_foreign.{key}", f"Federal Reserve: {name}", "USD mn", "1w", "last", "US", f"frb:H41/{code}_N.WW", "Wednesday level, release H.4.1.", "Money markets")
GLI = "The BIS publishes it about four months after the end of the quarter."
for id, code, geo, name, unit in (("world.usd_credit", "USD.3P", "WORLD", "US dollar credit to non-banks outside the US", "USD mn"), ("emg.usd_credit", "USD.4T", "EMG", "US dollar credit to non-banks in emerging economies", "USD mn"),
                                  ("world.eur_credit", "EUR.3P", "WORLD", "Euro credit to non-banks outside the euro area", "EUR mn"), ("world.jpy_credit", "JPY.3P", "WORLD", "Yen credit to non-banks outside Japan", "JPY mn")):
    add(id, name, unit, "1q", "last", geo, f"bis:WS_GLI/Q.{code}.N.A.I.B.{code[:3]}", GLI, "Credit")
BPS = "ecb:BPS/M.N.U2.W1.S1.S1.T.{}.FA.P.{}.EUR._T.M.N.ALL"
for key, side, item, name in (("out", "A", "F._Z", "Purchases of foreign securities by residents"), ("in", "L", "F._Z", "Purchases of euro area securities by non-residents"), ("net", "N", "F._Z", "Net portfolio investment (assets minus liabilities)"),
                              ("in_equity", "L", "F5._Z", "Purchases of euro area equity by non-residents"), ("in_debt", "L", "F3.T", "Purchases of euro area debt securities by non-residents"),
                              ("out_equity", "A", "F5._Z", "Purchases of foreign equity by residents"), ("out_debt", "A", "F3.T", "Purchases of foreign debt securities by residents")):
    add(f"ea.portfolio_flows.{key}", name, "EUR mn", "1m", "sum", "EA", BPS.format(side, item), "Balance of payments of the ECB, not adjusted for season, about 50 days after the month. Changing composition of the euro area.")
for key, side, item, name in (("out_equity", "assets", "equity", "Purchases of foreign equity by residents"), ("out_bonds", "assets", "bonds", "Purchases of foreign long-term bonds by residents"),
                              ("in_equity", "liabilities", "equity", "Purchases of Japanese equity by non-residents"), ("in_bonds", "liabilities", "bonds", "Purchases of Japanese long-term bonds by non-residents")):
    add(f"jp.portfolio_flows.{key}", name + ", net", "JPY 100 mn", "1w", "sum", "JP", f"mofjp_fx:week/{side}/{item}", "Weeks from Sunday to Saturday, published on the next Thursday.")
for key, item, name in (("balance", "Balance", "total"), ("goods", "Trade in goods", "trade in goods"), ("capital", "Capital and Financial Account", "capital and financial account"),
                        ("direct", "Direct investment", "direct investment"), ("portfolio", "Portfolio investment", "portfolio investment")):
    add(f"cn.fx_settlement.{key}", f"Net sales of foreign exchange by customers to banks: {name}", "USD 100 mn", "1m", "sum", "CN", f"safe:settlement/{item}",
        "A negative value shows that companies and households buy foreign exchange: pressure on the renminbi.")

# ---------------------------------------------------------------- interventions and liquidity of central banks
add("jp.fx_intervention", "Foreign exchange interventions of the Ministry of Finance", "JPY 100 mn", "1q", "sum", "JP", "mofjp_fx:intervention/quarter",
    "Sum of the absolute amounts. Since 2022 all of them were purchases of yen.", "Central banks")
add("ch.fx_intervention", "Foreign exchange transactions of the Swiss National Bank", "CHF mn", "1q", "sum", "CH", "snb:snbfxtr/T0", "A positive value is a purchase of foreign exchange. Published three months after the quarter.", "Central banks")
add("ch.sight_deposits", "Sight deposits at the Swiss National Bank, total", "CHF mn", "1w", "last", "CH", "snb:snbgwdchfsgw/TG", "Average of the week. An increase can show interventions against the franc.", "Central banks")
add("ch.reserves_currency", "Foreign currency reserves of the Swiss National Bank", "USD mn", "1m", "last", "CH", "snb:snbimfra/T2,T1", "Reserve template of the IMF: currencies only.", "Central banks")
add("hk.aggregate_balance", "Aggregate balance of the banks at the monetary authority", "HKD mn", "1d", "last", "HK", "hkma:daily-monetary-statistics/daily-figures-interbank-liquidity/closing_balance",
    "It decreases when the authority defends the weak side of the peg with the dollar (7.85).", "Money markets")

# ---------------------------------------------------------------- parallel markets
for c, code in dict(ARS="ARG", NGN="NGA", KES="KEN", INR="IND", ZAR="ZAF", BRL="BRA", MXN="MEX", COP="COL", IDR="IDN", PHP="PHL", THB="THA", UAH="UKR", TND="TUN", MWK="MWI").items():
    geo = next(g for g, x in GEO.items() if x.iso3 == code)
    add(f"{geo.lower()}.fx_parallel_premium", "Premium of the dollar in the parallel market over the official rate", "%", "1m", "avg", geo, f"imfparallel:{c}.{code}.BIT_SHD_PT.M",
        "Estimate of IMF staff from the trade in crypto assets.", "Risks")

# ---------------------------------------------------------------- purchasing power
for geo in "US EA GB CH JP CN KR TW IN ID MY PH SG TH VN HK AU NZ CA MX BR AR CL CO PE ZA EG TR SA AE IL PL CZ HU RO SE NO DK UA PK".split():
    code = "EUZ" if geo == "EA" else GEO[geo].iso3
    note = "Published in January and July."
    add(f"{geo.lower()}.bigmac", "Price of a Big Mac", "USD", "1q", "last", geo, f"economist:{code}/dollar_price", note)
    if geo != "US":
        add(f"{geo.lower()}.bigmac_adj", "Big Mac index: valuation against the dollar, adjusted for GDP per person", "fraction, 0.1 = 10% too expensive", "1q", "last", geo, f"economist:{code}/USD_adjusted", note)
CURRENCY = {geo: c for c, geo, _ in rows(ECB) + rows(OTHER) + rows(WORLD)} | dict.fromkeys(("DE", "FR", "IT", "HR", "SI", "BG"), "EUR")
add("ea.ppp", "Purchasing power parity of the currency", "EUR per international dollar", "1y", "last", "EA", "oecd:OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE4/A.EA20.S1.S1.PPP_B1GQ.F21._Z._Z.XDC_USD._Z.N.T001",
    "Rate at which GDP has the same price as in the US. Euro area with 20 members.")
for geo in """DE FR IT HR SI BG JP GB CH SE NO DK IS PL CZ HU RO TR AU NZ CA CN HK KR IN ID MY PH SG TH BR MX ZA IL VN CL CO PE AR NG EG KE SA AE RU UA KZ RS BA MK AL PK BD""".split():
    add(f"{geo.lower()}.ppp", "Purchasing power parity of the currency", f"{CURRENCY[geo]} per international dollar", "1y", "last", geo, f"worldbank:{geo}/PA.NUS.PPP",
        "Rate at which GDP has the same price as in the US. " + WB)
for geo in "BE BG CZ DK DE EE IE GR ES FR HR IT CY LV LT LU HU MT NL AT PL PT RO SI SK FI SE IS NO CH GB BA ME MD MK GE AL RS TR UA XK US JP".split():
    for suffix, code, name in (("", "E011", "Price level of consumer goods and services"), (".food", "A0101", "Price level of food")):
        if suffix and geo in ("US", "JP"):
            continue                # no values
        add(f"{geo.lower()}.price_level{suffix}", name, "index EU27=100", "1y", "last", geo, f"eurostat:prc_ppp_ind_1?freq=A&indic_ppp=PLI_EU27_2020&ppp_cat18={code}&geo={eurostat(geo)}",
            "Household consumption in the comparison of purchasing power by Eurostat.", "Inflation")

# ---------------------------------------------------------------- crypto assets
for c, name, asset in (("BTC", "Bitcoin", "btc"), ("ETH", "Ether", "eth"), ("SOL", "Solana", "sol"), ("XRP", "XRP", "xrp")):
    add(f"fx.{c.lower()}usd", name, "USD", "1d", "last", "WORLD", (f"coinmetrics:{asset}/PriceUSD", f"coinbase:{c}-USD"),
        "Price at 00:00 UTC at the end of the day. The second source is the last trade on one exchange, so 1.5% difference is permitted.", tol=0.015)
for asset, name in (("btc", "Bitcoin"), ("eth", "Ether"), ("xrp", "XRP")):
    add(f"world.crypto.{asset}_value", f"Market value of {name}", "USD", "1d", "last", "WORLD", f"coinmetrics:{asset}/CapMrktCurUSD", "Price multiplied by the present supply.")
for peg, name in (("USD", "US dollar"), ("EUR", "euro")):
    add(f"world.crypto.stablecoins_{peg.lower()}", f"Supply of stablecoins with a fixed value in {name}", "USD", "1d", "last", "WORLD", f"defillama:pegged{peg}")
add("world.crypto.fear_greed", "Crypto Fear and Greed Index", "index, 0 fear to 100 greed", "1d", "last", "WORLD", "alternativeme:fng", "Volatility, momentum, social media, share of bitcoin and searches.", "Risks")

FORECASTS = [
    F("fx.eurusd.ecb_spf", "fx.eurusd.avg", "level", "1q", "poll", "ECB Survey of Professional Forecasters, average of the quarter", "ecbspf:USD/q"),
    F("fx.eurusd.ecb_spf_years", "fx.eurusd.avg", "level", "1y", "poll", "ECB Survey of Professional Forecasters, average of the year", "ecbspf:USD/y"),
    F("fx.eurczk.cnb", "fx.eurczk.avg", "level", "1y", "official", "Czech National Bank, average of the year", "cnbfc:CZK/EUR exchange rate"),
    F("fx.eurnok.ssb", "fx.eurnok.avg", "level", "1y", "model", "Statistics Norway, average of the year", "ssb:12880?ContentsCode=NOKperEuro"),
    F("fx.usdrub.cbr_survey", "fx.usdrub.avg", "level", "1y", "poll", "Bank of Russia, survey of analysts, average of the year", "cbrsurvey:USD / RUB rate"),
    F("fx.usdbrl.bcb_focus", "fx.usdbrl", "level", "1y", "poll", "Banco Central do Brasil, Focus survey, average of December", "bcbfocus:Câmbio"),
]
