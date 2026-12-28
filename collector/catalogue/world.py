"""The world outside the EU, the former Yugoslavia and the United States: prices, wages, activity, surveys, trade, money, and world totals.

Wide sources (IMF, OECD, Eurostat, BIS, World Bank) give the same series for many countries. National sources are used where they are
faster, have more detail or are the only source. Not here: rates, yields, equities, currencies, commodities, calendar, IMF outlook.
"""
from ..geo import GEO, eurostat
from ..model import F, S

SERIES = []
_YEARS = "?startPeriod=1980&detail=dataonly"      # IMF: without it the answer has all attributes and is 50 times larger
_SLOW_IMF = "Collected by the IMF, which gets some countries up to six months late."
_SLOW_OECD = "Some countries come to the OECD three months late."
_SLOW_WB = "The World Bank publishes this five to nine months late. No faster free source was found."
CUR = dict(zip("AE AR AU BR CH CL CN CO CR DZ EG GE GH HK ID IL IN JP KE KR KW KZ MA MX MY NG NO NZ PE PH PK RU SA TH UA VN ZA".split(),
               "AED ARS AUD BRL CHF CLP CNY COP CRC DZD EGP GEL GHS HKD IDR ILS INR JPY KES KRW KWD KZT MAD MXN MYR NGN NOK NZD PEN PHP PKR RUB SAR THB UAH VND ZAR".split()))


def add(geo, id, name, refs, **kw):
    SERIES.append(S(f"{geo.lower()}.{id}", name, geo=geo, refs=refs, **kw))


def many(id, name, unit, refs, second={}, late={}, note="", **kw):
    """The same series for many countries. refs and second = {country: ref}; unit = text or {country: text}; late = {country: note}."""
    for g, r in refs.items():
        add(g, id, name, [r, second[g]] if g in second else r, unit=unit[g] if isinstance(unit, dict) else unit, note=late.get(g, note), **kw)


def _each(pattern, geos, name):
    return {g: pattern.format(name(g)) for g in geos.split()}


def imf(data, geos):
    return _each("imf:IMF.STA," + data + _YEARS, geos, lambda g: GEO[g].iso3)


def oecd(data, geos):
    return _each("oecd:" + data, geos, lambda g: GEO[g].iso3 or g)


def kei(data, geos):
    """OECD, key economic indicators. Series with the same data share one request."""
    return oecd("OECD.SDD.STES,DSD_KEI@DF_KEI/{}." + data, geos)


def eu(data, geos):
    return _each("eurostat:" + data + "&geo={}", geos, eurostat)


def bis(data, geos):
    return _each("bis:" + data, geos, str)


def gem(data, geos, periods="1980M01:2050M12"):
    """World Bank, Global Economic Monitor. Without periods it answers with totals of years."""
    return _each("worldbank:{}/" + data + "@15&date=" + periods, geos, lambda g: GEO[g].iso3)


def china(freq, *codes, shift=""):
    return f"nbschina:{freq}/" + "+".join(codes) + shift


def lcu(text, geos):
    return {g: text.format(CUR[g]) for g in geos}


# ---------------------------------------------------------------- consumer prices
_price = dict(freq="1m", agg="avg", topic="Inflation", adj="NSA")
HICP = "prc_hicp_minr?unit=I25&freq=M&coicop18="
for _id, _name, _code, _geos in (
        ("", "Consumer prices, HICP", "TOTAL", "CH NO IS TR GE"), (".core", "HICP without energy, food, alcohol and tobacco", "TOT_X_NRG_FOOD", "CH NO IS TR GE"),
        (".services", "HICP services", "SERV", "CH NO IS TR"), (".goods", "HICP industrial goods without energy", "IGD_NNRG", "CH NO TR"),
        (".food", "HICP food, alcohol and tobacco", "FOOD", "CH NO IS TR GE"), (".energy", "HICP energy", "NRG", "CH NO IS TR GE")):
    many("cpi" + _id, _name, "index 2025=100", eu(HICP + _code, _geos), **_price)
CPI = "CPI/{}.CPI._T.IX.M"
many("cpi_national", "Consumer prices, national index", {"CH": "index Dec 2025=100", "NO": "index 2025=100", "IS": "index May 1988=100", "TR": "index 2025=100"},
     {**imf(CPI, "CH IS TR"), "NO": "ssb:14710?ContentsCode=KpiIndMnd"}, second=imf(CPI, "NO"), note="The headline number in the country. " + _SLOW_IMF, **_price)
add("NO", "cpi_national.core", "Consumer prices without taxes and energy, CPI-ATE", "ssb:14706?KPIavledetSerie=KPI-JAE&ContentsCode=KPIJustIndMnd", unit="index 2025=100",
    note="The core index of the central bank.", **_price)

# National indices with their base periods. The IMF names wrong base periods for BD, BY, CA, CH and EG: these are calculated from the data.
_BASE = {g: b for b, gs in {
    "2010": "MY AZ RU", "Dec 2010": "UA", "2015": "TN", "2016": "BO", "July 2015 to June 2016": "PK", "Dec 2016": "AR ET", "July 2016 to June 2017": "UG",
    "Dec 2007": "VE", "2017": "MA", "Dec 2017": "PY", "2018": "PH OM JO", "July 2018": "MX", "Dec 2018": "CO", "July 2018 to June 2019": "EG", "Feb 2019": "KE", "Apr 2019": "BH",
    "Oct 2019 to Sep 2020": "HK DO", "2020": "KR CN UZ TZ", "Dec 2020": "KZ AO", "2021": "GH", "July 2021 to June 2022": "BD", "Mar 2021 to Mar 2022": "IR", "Dec 2021": "PE",
    "2022": "ID IQ", "Oct 2022": "UY", "2023": "TH SA CL CI SN MN MZ", "July 2023 to July 2024": "NP", "2024": "IN VN SG AE IL NG PA GT", "Dec 2024": "ZA",
    "Sep 2025": "AU", "Nov 2025": "BY", "2026": "EC", "June 2026": "CR MD", "2001": "DZ", "2009": "ZM", "2013": "KW", "Dec 2013": "LB", "Dec 1993": "BR", "2002": "CA",
}.items() for g in gs.split()}
_PSA = "psa:2M/PI/CPI/2018NEW/0012M4ACP{}.px?Geolocation=0&Commodity Description={}&Year=*&Period=*"
_MOSPI = "mospi:cpi/getCPIData/index?base_year=2024&state_code=1&sector_code=3&division_code="
_NATIONAL = {       # the publisher itself, where it is faster than the IMF or has the longer history
    "CA": "statcan:41690973", "TH": "tpso:Cpig/2566/TG/00000", "MY": "dosm:cpi_headline/index?division=overall", "SG": "singstat:M213751/1", "PH": _PSA.format(22, 0),
    "HK": "censtatd:510-60001?freq=M&sv=CC_CM_1920&svDesc=Index", "BR": "ibge:month/1737/2266"}
_imf_cpi = imf(CPI, " ".join(_BASE))
many("cpi", "Consumer prices", {g: f"index {b}=100" for g, b in _BASE.items()}, {**_imf_cpi, **_NATIONAL},
     second={**{g: _imf_cpi[g] for g in _NATIONAL}, "IN": _MOSPI + "0", "AR": "datosar:148.3_INIVELNAL_DICI_M_26"}, note=_SLOW_IMF, **_price)
_parts = {      # country: base period, source, (part, name, code)
    "GB": ("2015", "ons:economy/inflationandpriceindices/timeseries/{}/mm23", (
        ("", "Consumer prices", "d7bt"), (".core", "Consumer prices without energy, food, alcohol and tobacco", "dkc6"), (".services", "Services prices", "d7f5"),
        (".goods", "Goods prices", "d7f4"), (".food", "Food prices", "d7bu"), (".energy", "Energy prices", "dk9t"))),
    "CA": ("2002", "statcan:{}", (
        (".core", "Consumer prices without food and energy", "41691233"), (".food", "Food prices", "41690974"), (".energy", "Energy prices", "41691239"),
        (".goods", "Goods prices", "41691222"), (".services", "Services prices", "41691230"), (".shelter", "Housing costs", "41691050"))),
    "JP": ("2025", "estat:{}", (
        ("", "Consumer prices", "000040482943/All items"), (".core", "Consumer prices without fresh food and energy", "000040482943/All items, less fresh food and energy"),
        (".x_fresh_food", "Consumer prices without fresh food", "000040482943/All items, less fresh food"), (".food", "Food prices", "000040482943/Food"),
        (".energy", "Energy prices", "000040482943/Energy"), (".services", "Services prices", "000040482946/Services"), (".goods", "Goods prices", "000040482946/Goods"),
        (".tokyo", "Consumer prices in Tokyo", "000040482965/All items"), (".tokyo.x_fresh_food", "Consumer prices in Tokyo without fresh food", "000040482965/All items, less fresh food"),
        (".tokyo.core", "Consumer prices in Tokyo without fresh food and energy", "000040482965/All items, less fresh food and energy"))),
    "TW": ("2021", "datagovtw:{}(指數基期：民國110年=100)", (
        ("", "Consumer prices", "6019/總指數"), (".core", "Consumer prices without vegetables, fruit and energy", "8237/總指數(不含蔬果及能源)【即核心物價】"),
        (".food", "Food prices", "6019/一.食物類"), (".energy", "Energy prices", "8237/能源(含燃氣、電費、油料費)"))),
    "TH": ("2023", "tpso:Cpig/2566/TG/{}", ((".core", "Consumer prices without raw food and energy", "93000"), (".food", "Food prices", "10000"), (".energy", "Energy prices", "92000"))),
    "MY": ("2010", "dosm:cpi_{}", ((".core", "Core consumer prices", "core/index?division=overall"), (".food", "Food prices", "headline/index?division=01"))),
    "SG": ("2024", "singstat:M213891/{}", ((".core", "Core consumer prices of the central bank", "1"), (".services", "Services prices", "2"))),
    "PH": ("2018", "{}", ((".core", "Core consumer prices", _PSA.format(30, 0)), (".food", "Food prices", _PSA.format(22, 1)))),
    "HK": ("Oct 2019 to Sep 2020", "censtatd:{}", ((".core", "Consumer prices without the effect of one-off government measures", "510-60002?freq=M&sv=UA_CM_1920&svDesc=Index"),)),
    "AR": ("Dec 2016", "datosar:{}", ((".core", "Core consumer prices", "148.3_INUCLEONAL_DICI_M_19"),)),
    "IN": ("2024", _MOSPI + "{}", ((".food", "Food prices", "1@24"),)),
}
for _g, (_base, _source, _rows) in _parts.items():
    for _id, _name, _code in _rows:
        _refs = [_source.format(_code)] + ([f"dbnomics:ONS/MM23/{_code.upper()}.M"] if _g == "GB" else [])
        add(_g, "cpi" + _id, _name, _refs, unit=f"index {_base}=100", note="The central bank watches this index." if _id == ".x_fresh_food" else "", **_price)
many("cpi.food", "Food prices", {g: f"index {_BASE[g]}=100" for g in _BASE}, imf("CPI/{}.CPI.CP01.IX.M", "UA PK BD VN MA DZ"), note=_SLOW_IMF, **_price)
_NEW, _OLD = "OECD.SDD.TPS,DSD_PRICES_COICOP2018@DF_PRICES_C2018_ALL/{}.M.N.CPI.IX.", "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL/{}.M.N.CPI.IX."
for _id, _name, _code, _new, _old in ((".core", "Consumer prices without food and energy", "_TXCP01_NRG", "CR CL MX", "CO KR IL AU OECD G7"), (".food", "Food prices", "CP01", "CR CL MX ZA SA", "CO KR IL AU OECD G7"),
                                      (".energy", "Energy prices", "CP045_0722", "CR CL MX", "CO KR IL OECD G7"), (".services", "Services prices", "SERV", "MX", "CO KR IL AU")):
    many("cpi" + _id, _name, "index 2015=100", {**oecd(_NEW + _code + ".N._Z", _new), **oecd(_OLD + _code + ".N._Z", _old)}, note="The basket has the same definition for all countries of the OECD.", **_price)
many("cpi", "Consumer prices", "index 2015=100", oecd(_OLD + "_T.N._Z", "OECD G7 G20"), **_price)
for _g, _id, _name, _code in (
        ("WORLD", "", "", "G001"), ("ADV", "", "", "G110"), ("EMG", "", "", "G200"), ("WORLD", ".africa", ", Africa", "U002"), ("WORLD", ".americas", ", Americas", "U019"),
        ("WORLD", ".asia", ", Asia", "U142"), ("WORLD", ".europe", ", Europe", "U150"), ("WORLD", ".oceania", ", Australia and Oceania", "U009")):
    add(_g, "cpi" + _id, "Consumer prices" + _name, f"imf:IMF.STA,CPI_WCA/{_code}.CPI._T.IX.M" + _YEARS, unit="index 2017=100", note="Mean of the national indices, calculated by the IMF.", **_price)
_quarter = {**_price, "freq": "1q"}
add("NZ", "cpi", "Consumer prices", *imf("CPI/{}.CPI._T.IX.Q", "NZ").values(), unit="index Apr to June 2017=100", note="New Zealand has no full monthly index.", **_quarter)
add("AU", "cpi_quarterly", "Consumer prices, quarterly index", *imf("CPI/{}.CPI._T.IX.Q", "AU").values(), unit="index Sep 2025=100", note="The monthly index starts only in April 2024.", **_quarter)

# Rates, where no index is published
_rate = dict(unit="%", freq="1m", agg="avg", topic="Inflation", adj="NSA")
_CPI26, _CPI21, _CPI16, _CPI11 = "5c7452825c7c4dcba391db5ca7f335c5.", "809d2522b0fe4be89142650341b19083.", "9d4eec43537742a7ab5d63db97fa2f51.", "954cfd7597e34b919ec71caf6aeead51."
for _id, _name, *_codes in (
        ("cpi_yoy", "Consumer prices", _CPI26 + "53180dfb9c14411ba4b762307c85920c", _CPI21 + "4ae9047687934a6390984c21d6ddab96", _CPI16 + "e5c318ffdbbc4d38898e52b52267eb25", _CPI11 + "4c1065dd4e984b25a21190c843551697"),
        ("cpi_yoy.food", "Food prices", _CPI26 + "42c2d9b5d1b749c4b68c2cbd2e3d4a42", _CPI21 + "fce9ac527a74442ea0031eb6b37f52ad", _CPI16 + "00f5d26484104d8b8cced5f1658890aa", _CPI11 + "fc58c0bcc74b4ade96c93f803cfa0020"),
        ("cpi_yoy.core", "Consumer prices without food and energy", _CPI26 + "71be3d43d2fb44188199840272463ae0", _CPI21 + "c2050e97c49a4763a6d0f0f38bf0b4ed"),
        ("cpi_yoy.services", "Services prices", _CPI26 + "c87191b714554e9eba8c2c062abfabb4", _CPI21 + "e330ad10ab224cfda1f25db93bf04d01"),
        ("cpi_yoy.goods", "Goods prices", _CPI26 + "61a170ad7fa44fa4b2ff60fd708e516e", _CPI21 + "24371d6f24ce4f11921cb6194bb1e96b"),
        ("ppi_yoy", "Producer prices", "60e8b361f11c4a878c652a6487a25561.150633e52b9a470a9a9fd1b296dd6c5b")):
    add("CN", _id, _name + ", yearly change", [china("month", *_codes, shift="/-100")] + (["bis:WS_LONG_CPI/M.CN.771"] if _id == "cpi_yoy" else []), **_rate)
for _g, _id, _name, _ref in (
        ("RU", "cpi_yoy", "Consumer prices, yearly change", ["cbr_infl:inflation", "bis:WS_LONG_CPI/M.RU.771"]), ("RU", "cpi_yoy.trend", "Trend inflation of the central bank", "cbr_infl:trend/Trend inflation estimates (5-year rolling window)2"),
        ("UA", "cpi_yoy.core", "Core consumer prices, yearly change", "nbu_infl:prices_price_ci_/PCCM_"), ("NG", "cpi_yoy", "Consumer prices, yearly change", "cbn_infl:allItemsYearOn"),
        ("NG", "cpi_yoy.core", "Consumer prices without farm products and energy, yearly change", "cbn_infl:allItemsLessFrmProdAndEnergyYearOn"), ("NG", "cpi_yoy.food", "Food prices, yearly change", "cbn_infl:foodYearOn"),
        ("BR", "cpi_yoy.food", "Food and drink prices, yearly change", "ibge:month/7060/2265?315=7170"), ("CA", "cpi_yoy.trim", "Core inflation of the central bank, trimmed mean", "boc:CPI_TRIM"),
        ("CA", "cpi_yoy.median", "Core inflation of the central bank, median", "boc:CPI_MEDIAN")):
    add(_g, _id, _name, _ref, **_rate)
for _id, _name, _row in (("cpi_mom", "Consumer prices, monthly change", "Consumer goods and services"), ("cpi_mom.core", "Core consumer prices, monthly change", "Core CPI")):
    add("RU", _id, _name, "cbr_infl:momentum/" + _row, **{**_rate, "adj": "SA"})

# ---------------------------------------------------------------- producer prices
for _g, _base, _ref, _note in (
        ("GB", "2015", "ons:economy/inflationandpriceindices/timeseries/gb7s/ppi", "Output prices of manufacturing, home market, without duty."), ("CA", "Jan 2020", "statcan:1230995983", ""),
        ("JP", "2020", "boj:PR01/PRCG20_2200000000", "Corporate goods price index."), ("IN", "Apr 2022 to Mar 2023", "mospi:wpi/getWpiRecords/index_value?base_year=2022-23&major_group_code=1000000000", "Wholesale prices."),
        ("TW", "2021", "datagovtw:148439/總指數(指數基期：民國110年=100)", ""), ("TH", "2021", "tpso:Ppi/2564/CPA/0000", ""), ("MY", "2010", "dosm:ppi/index?series=abs", ""),
        ("PH", "2018", "psa:2M/PI/PPI/PPIM/0012M4CPPI2.px?Industry Group/Division=0&Item=0&Year=*&Month=*", "Manufacturing."), ("BR", "Dec 2018", "ibge:month/6903/10008?842=46608", "")):
    add(_g, "ppi", "Producer prices", _ref, unit=f"index {_base}=100", note=_note, **_price)
many("ppi", "Producer prices", "index 2021=100", eu("sts_inppd_m?indic_bt=PRC_PRR_DOM&nace_r2=B-E36&s_adj=NSA&unit=I21&freq=M", "CH NO TR UA"), note="Industry, home market.", **_price)
add("JP", "ppi.services", "Producer prices of services", "boj:PR02/PRCS20_5200000000", unit="index 2020=100", **_price)

# ---------------------------------------------------------------- wages and jobs
_pay = dict(topic="Inflation", agg="avg")
_SLOW_PAY = "The OECD gets this three to nine months late. The statistics offices themselves need a key or refuse automatic access."
_EARN = "ons:employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/{}/emp"
for _g, _id, _name, _unit, _freq, _adj, _ref, _note in (
        ("GB", "", "Weekly pay without bonuses", "GBP per week", "1m", "SA", _EARN.format("kai7"), "Mean of 3 months."), ("GB", ".total", "Weekly pay with bonuses", "GBP per week", "1m", "SA", _EARN.format("kab9"), "One month."),
        ("CA", "", "Weekly earnings", "CAD per week", "1m", "SA", "statcan:54027306", ""), ("JP", "", "Cash earnings with bonuses, per worker", "index 2020=100", "1m", "NSA", "estat:000032189720/TL", ""),
        ("JP", ".regular", "Scheduled cash earnings, per worker", "index 2020=100", "1m", "NSA", "estat:000032189732/TL", ""), ("JP", ".real", "Real cash earnings, per worker", "index 2020=100", "1m", "NSA", "estat:000032189738/TL", ""),
        ("BR", "", "Real income from work, per worker", "BRL per month, constant prices", "1m", "NSA", "ibge:month/6390/5933", "Mean of 3 months.")):
    add(_g, "wages" + _id, _name, _ref, unit=_unit, freq=_freq, adj=_adj, note=_note, **_pay)
many("wages", "Hourly wages, labour cost index", "index 2020=100", eu("lc_lci_r2_q?s_adj=SCA&unit=I20&nace_r2=B-S&lcstruct=D11", "NO IS"), freq="1q", adj="SA", **_pay)
many("wages", "Hourly earnings in manufacturing", "index 2015=100", kei("M.H_EARN.IX.C.Y._Z", "MX IL"), freq="1m", adj="SA", note=_SLOW_PAY, **_pay)
many("wages", "Hourly earnings in manufacturing", "index 2015=100", kei("Q.H_EARN.IX.C.Y._Z", "KR AU NZ"), freq="1q", adj="SA", note=_SLOW_PAY, **_pay)
many("ulc", "Unit labour cost", "index 2015=100", kei("Q.ULC.IX._T.Y._Z", "AU CA CH JP NO NZ KR"), freq="1q", adj="SA", note="Some countries come to the OECD one quarter late.", **_pay)

_activity = dict(freq="1m", agg="avg", topic="Economic activity", adj="SA")
_ONS_JOBS = "ons:employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/{}"
_UNEMP = "M.UNEMP.PT_LF._T.Y._Z"
many("unemp", "Unemployment rate", "%", {**kei(_UNEMP, "AU KR JP IL MX CO CL CR TR IS"), "GB": _ONS_JOBS.format("mgsx/lms"), "CA": "statcan:2062815", "NO": "ssb:13760?Kjonn=0&Alder=15-74&Justering=S&ContentsCode=ArbledProsArbstyrk"},
     second=kei(_UNEMP, "GB CA NO"), note=_SLOW_OECD, late={"GB": "Mean of 3 months. The date is the middle month."}, **_activity)
for _g, _name, _ref, _adj, _note in (
        ("CN", "Urban unemployment rate", china("month", "ee3b7046b390415b9b7745e3d16f6052.3888eac6062945a79c8a27e5f13d4953"), "NSA", ""), ("TW", "Unemployment rate", "datagovtw:6099/落後指標構成項目.csv/失業率(%)", "SA", ""),
        ("IN", "Unemployment rate, age 15 and more", "mospi:plfs/getData/value?indicator_code=3&frequency_code=3&state_code=99&age_code=1&gender_code=3&sector_code=3", "NSA", "Monthly survey since April 2025."),
        ("MY", "Unemployment rate", "dosm:lfs_month_sa/u_rate", "SA", ""), ("HK", "Unemployment rate", "censtatd:210-06101?freq=M3M&sv=SAUR&svDesc=(%)&SEX=", "SA", "Mean of 3 months."),
        ("PH", "Unemployment rate", "psa:1B/LFS/0021B3FKEI2.px?Year=*&Month=*&Rates=2&Sex=0", "NSA", ""), ("BR", "Unemployment rate", ["ibge:month/6381/4099", "bcb:24369"], "NSA", "Mean of 3 months."),
        ("RU", "Unemployment rate", imf("LS/{}.U.PT.M", "RU")["RU"], "NSA", _SLOW_IMF), ("TH", "Unemployment rate", imf("LS/{}.U.PT.M", "TH")["TH"], "NSA", _SLOW_IMF),
        ("ZA", "Unemployment rate", gem("UNEMPSA_", "ZA")["ZA"], "SA", _SLOW_WB), ("EG", "Unemployment rate", gem("UNEMPSA_", "EG")["EG"], "SA", _SLOW_WB)):
    add(_g, "unemp", _name, _ref, unit="%", note=_note, **{**_activity, "adj": _adj})
add("CN", "unemp.youth", "Urban unemployment rate, age 16 to 24, without students", china("month", "ee3b7046b390415b9b7745e3d16f6052.bd6da1abb26046c2acb38aa701d90e86"), unit="%",
    note="New definition since December 2023.", **{**_activity, "adj": "NSA"})
many("unemp", "Unemployment rate", "%", {**kei("Q.UNEMP.PT_LF._T.Y._Z", "CH NZ"), "SG": "singstat_q:M182342/1"}, **{**_activity, "freq": "1q"})
add("AR", "unemp", "Unemployment rate", "datosar:42.3_EPH_PUNTUATAL_0_M_30", unit="fraction (0.01 = 1 %)", note="Large cities. Published about 80 days after the end of the quarter.", **{**_activity, "freq": "1q", "adj": "NSA"})
many("employment", "Employment", "thousand persons", {**kei("M.EMP.PS._T.Y._Z", "AU KR JP"), "CA": "statcan:2062811", "GB": "ons:employmentandlabourmarket/peopleinwork/employmentandemployeetypes/timeseries/mgrz/lms"},
     late={"GB": "Mean of 3 months. The date is the middle month."}, **_activity)
add("GB", "vacancies", "Vacant jobs", "ons:employmentandlabourmarket/peopleinwork/employmentandemployeetypes/timeseries/ap2y/unem", unit="thousand", note="Mean of 3 months. The date is the middle month.", **_activity)

# ---------------------------------------------------------------- GDP
_gdp = dict(freq="1q", agg="sum", topic="Economic activity")
_SA = "MX CR JP IN KR ID TH PH SA IL AU NZ CL CO AR ZA MA"
many("gdp", "Real GDP", lcu("{}, constant prices", CUR), imf("QNEA/{}.B1GQ.Q.SA.XDC.Q", _SA), adj="SA", note=_SLOW_IMF, **_gdp)
many("gdp", "Real GDP", lcu("{}, constant prices", CUR), imf("QNEA/{}.B1GQ.Q.NSA.XDC.Q", "PK GE"), adj="NSA", note=_SLOW_IMF, **_gdp)
many("gdp", "Real GDP", lcu("{} mn, constant prices", CUR), gem("NYGDPMKTPSAKN", "RU UA KZ VN AE KW EG NG KE GH PE", "1980Q1:2050Q4"), adj="SA", note=_SLOW_WB, **_gdp)
for _g, _unit, _adj, _refs in (
        ("GB", "GBP mn, constant prices", "SA", ["ons:economy/grossdomesticproductgdp/timeseries/abmi/ukea", "dbnomics:ONS/UKEA/ABMI.Q"]), ("NO", "NOK mn, prices of 2023", "SA", "ssb:09190?Makrost=bnpb.nr23_9&ContentsCode=FastePriserSesJust"),
        ("TW", "TWD mn, prices of 2021", "SA", "datagovtw:6689/金額(新臺幣百萬元)、連鎖實質值(2021為參考年)_1.國內生產毛額:2--3合計"), ("SG", "SGD mn, prices of 2015", "SA", "singstat_q:M015662/1"),
        ("MY", "MYR mn, prices of 2015", "SA", "dosm:gdp_qtr_real_sa/value?series=abs"), ("HK", "HKD mn, prices of 2024", "NSA", "censtatd:310-31001?freq=Q&sv=CON&svDesc=HK$ million")):
    add(_g, "gdp", "Real GDP", _refs, unit=_unit, adj=_adj, **_gdp)
add("NO", "gdp.mainland", "Real GDP without oil, gas and shipping", "ssb:09190?Makrost=bnpb.nr23_9fn&ContentsCode=FastePriserSesJust", unit="NOK mn, prices of 2023", adj="SA", **_gdp)
_level = {**_gdp, "agg": "avg", "adj": "SA"}
many("gdp", "Real GDP", "index 2020=100", eu("namq_10_gdp?na_item=B1GQ&unit=CLV_I20&s_adj=SCA&freq=Q", "CH IS TR"), late={"TR": "Eurostat gets it one quarter later than the first publication."}, **_level)
add("CA", "gdp", "Real GDP", "statcan:62305752", unit="CAD mn, prices of 2017, annual rate", **_level)
add("BR", "gdp", "Real GDP", "ibge:quarter/1621/584?11255=90707", unit="index 1995=100", **_level)
for _g, _code in (("WORLD", "G001"), ("ADV", "G110"), ("EMG", "G200")):
    add(_g, "gdp", "Real GDP", f"imf:IMF.STA,QGDP_WCA/{_code}.B1GQ_S1_Q.IX.Q" + _YEARS, unit="index 2015=100", note="Calculated by the IMF from the countries with quarterly data.", **_level)
_growth = dict(unit="%", freq="1q", agg="avg", topic="Economic activity")
many("gdp_yoy", "Real GDP, yearly change", refs=kei("Q.B1GQ_Q.GR._T.Y.GY", "G20 G7 OECD TR NZ"), adj="SA", late=dict.fromkeys(("TR", "NZ"), "The level comes one quarter later."), **_growth)
_BREAKS = "The published level has breaks in 2016, 2021 and 2026, so the official rate is used."
add("CN", "gdp_yoy", "Real GDP, yearly change", china("quarter", "f9b694c9b79e4ce5958bc88c6410fa67.170e7f00f8c24ede863c0526b42ae81f", shift="/-100"), adj="NSA", note=_BREAKS, **_growth)
add("CN", "gdp_qoq", "Real GDP, change from the quarter before", china("quarter", "2b0aa179980e41b8b636037ebae01d91.88bcaf76058e49b08a45b14a204b2d3d"), adj="SA", note=_BREAKS, **_growth)
add("CN", "gdp_nominal", "GDP at current prices", china("quarter", "28d936104e304aa191e338eb82b6dc09.d22612f09aeb4241bc557ef0ac61b3ba"), unit="CNY 100 mn", adj="NSA", **_gdp)
for _g, _unit, _ref, _note in (("GB", "2024", "ons:economy/grossdomesticproductgdp/timeseries/ecy2/mgdp", ""), ("BR", "2022", "bcb:24364", "Activity index of the central bank, IBC-Br."), ("AR", "2004", "datosar:143.3_NO_PR_2004_A_31", "Activity index EMAE. The data platform gets it about one month after the publication.")):
    add(_g, "gdp_monthly", "Monthly real GDP", _ref, unit=f"index {_unit}=100", note=_note, **_activity)
for _id, _name, _code in (("gdp_monthly", "Monthly real GDP", "65201210"), ("ip", "Industrial production", "65201219"), ("construction", "Construction output", "65201258")):
    add("CA", _id, _name, "statcan:" + _code, unit="CAD mn, prices of 2017, annual rate", **_activity)

# ---------------------------------------------------------------- output and sales
_IP = "Industrial production"
many("ip", _IP, "index 2021=100", eu("sts_inpr_m?indic_bt=PRD&nace_r2=B-D&s_adj=SCA&unit=I21&freq=M", "NO TR UA CH"), late={"CH": "Published once in a quarter."}, **_activity)
many("ip", _IP, "index 2015=100", kei("M.PRVM.IX.BTE.Y._Z", "JP KR MX IN CL CO IL"), note=_SLOW_OECD, **_activity)
many("ip", "Manufacturing production", "index 2015=100", kei("M.PRVM.IX.C.Y._Z", "ZA ID"), note=_SLOW_OECD, **_activity)
many("ip", _IP, "index 2015=100", kei("Q.PRVM.IX.BTE.Y._Z", "AU NZ"), **{**_activity, "freq": "1q"})
many("ip", _IP, "USD, constant prices", gem("IPTOTSAKD", "RU KZ VN TH PK EG PE"), note=_SLOW_WB, late={"VN": _SLOW_WB + " The level has breaks in 2013 and 2017."}, **_activity)
for _g, _name, _base, _ref, _adj, _note in (
        ("GB", _IP, "2024", "ons:economy/economicoutputandproductivity/output/timeseries/k222/diop", "SA", ""), ("BR", _IP, "2022", ["ibge:month/8888/12607?544=129314", "bcb:28503"], "SA", ""),
        ("TW", _IP, "2021", "datagovtw:6099/同時指標構成項目.csv/工業生產指數(Index2021=100)", "NSA", ""), ("SG", "Manufacturing production", "2025", "singstat:M355352/1", "SA", ""),
        ("MY", _IP, "2015", "dosm:ipi/index_sa?series=abs", "SA", ""), ("PH", "Manufacturing production", "2018", "psa:2G/MNFG/MISSI/2018/0032G4CMPO2.px?Industry Group/Division=0&Item=0&Year=*&Month=*", "NSA", ""),
        ("AR", _IP, "2004", "datosar:453.1_SERIE_DESEADA_0_0_24_58", "SA", "The data platform gets it about one month after the publication.")):
    add(_g, "ip", _name, _ref, unit=f"index {_base}=100", note=_note, **{**_activity, "adj": _adj})
_RETAIL = "Retail sales volume, without motor vehicles"
many("retail", _RETAIL, "index 2021=100", eu("sts_trtu_m?indic_bt=VOL_SLS&nace_r2=G47&s_adj=SCA&unit=I21&freq=M", "CH NO TR"), **_activity)
many("retail", _RETAIL, "index 2015=100", kei("M.TOVM.IX.G47.Y._Z", "JP KR CA MX ZA IL CO"), note=_SLOW_OECD, **_activity)
add("NZ", "retail", _RETAIL, *kei("Q.TOVM.IX.G47.Y._Z", "NZ").values(), unit="index 2015=100", **{**_activity, "freq": "1q"})
for _g, _name, _base, _ref in (("GB", "Retail sales volume, with fuel", "2024", "ons:businessindustryandtrade/retailindustry/timeseries/j5ek/drsi"), ("BR", "Retail sales volume", "2022", ["ibge:month/8880/7170?11046=56734", "bcb:28473"]),
                               ("SG", "Retail sales volume", "2025", "singstat:M602202/1"), ("MY", "Wholesale and retail sales volume", "2015", "dosm:iowrt/volume_sa?series=abs"),
                               ("HK", "Retail sales volume", "Oct 2019 to Sep 2020", "censtatd:620-67021?freq=M&sv=SA_VOL_IDX_RS&svDesc=Index")):
    add(_g, "retail", _name, _ref, unit=f"index {_base}=100", **_activity)
add("BR", "services", "Services output", "ibge:month/5906/7168?11046=56726", unit="index 2022=100", **_activity)
many("construction", "Construction output", "index 2021=100", eu("sts_copr_m?unit=I21&s_adj=SCA&nace_r2=F", "NO TR"), **_activity)
many("construction", "Construction output", "index 2015=100", kei("M.PRVM.IX.F.Y._Z", "KR MX CL GB ZA"), **_activity)
many("permits", "Building permits, number of dwellings", "index 2015=100", kei("M.NODW.IX.F41.Y._Z", "NO AU CA CO IL ZA"), note=_SLOW_OECD, **_activity)
add("CA", "housing_starts", "Housing starts", "statcan:52300157", unit="thousand homes, annual rate", **_activity)
_CARS = "OECD.SDD.STES,DSD_STES@DF_INDSERV/{}.M.TOCAPA.VEH.G45.N._Z._Z.N"
many("car_registrations", "New passenger cars registered", "cars", oecd(_CARS, "GB AU CA TR JP"), freq="1m", agg="sum", topic="Economic activity", adj="NSA", note=_SLOW_OECD)
add("ZA", "car_registrations_index", "New passenger cars registered", "oecd:OECD.SDD.STES,DSD_STES@DF_INDSERV/ZAF.M.TOCAPA.IX.G45.Y._Z._Z.N",
    unit="index 2015=100", note=_SLOW_OECD, **_activity)

# ---------------------------------------------------------------- housing
_house = dict(agg="avg", topic="Economic activity", adj="NSA")
many("hpi", "House prices", "index 2010=100", bis("WS_SPP/Q.{}.N.628", "CH NO IS TR RU CA MX CN JP KR IN HK ID MY TH PH IL AU NZ BR CL CO PE ZA MA"), freq="1q", note="Collected by the BIS. Some countries come there one or two quarters late.", **_house)
add("GB", "hpi", "House prices", "landreg:united-kingdom/House price index All property types", unit="index Jan 2023=100", freq="1m", note="The last months are revised often.", **_house)
add("SG", "hpi", "Prices of private homes", "singstat_q:M212261/1", unit="index Jan to Mar 2009=100", freq="1q", **_house)
add("GB", "mortgage_approvals", "Mortgages approved for house purchase", "boe:iadb/LPMVTVX", unit="mortgages", freq="1m", agg="sum", topic="Credit", adj="SA")
add("GB", "loan_rate_house", "Quoted mortgage rate, fixed for two years, 75% loan to value", "boe:iadb/IUMBV34", unit="%", freq="1m", agg="last", topic="Credit", adj="NSA")

# ---------------------------------------------------------------- foreign trade
_trade = dict(freq="1m", agg="sum", topic="Economic activity")
_OECD_TRADE = "JP KR IN ID TR ZA GB CH NO IS CA MX CR BR CL CO AR RU SA AU NZ IL"
_CN_TRADE = "7e11b47c828d4e4e925f1c5a98305558."
_PSA_TRADE = "psa:2L/IMT/SAV/0012L4DVSA0.px?Major Type of Goods={}&Year=*&Period=*"
for _id, _name, _kei, _itg, _gem, _cn, _tw, _hk, _my, _ph in (
        ("exports", "Exports of goods", "EX", "XG.FOB_USD", "DXGSRMRCHSACD", "9e38b39f55a7461ea195508c1bb7dbdc", "出口總值", "TX", "exports", 0),
        ("imports", "Imports of goods", "IM", "MG.CIF_USD", "DMGSRMRCHSACD", "86a340fee806409ebdf4d0069bd23f29", "進口總值", "IM", "imports", 4)):
    many(_id, _name, "USD bn", kei(f"M.{_kei}.USD._T.Y._Z", _OECD_TRADE), adj="SA", note=_SLOW_OECD, **_trade)
    many(_id, _name, "USD", imf("ITG/{}." + _itg + ".M", "VN TH BD KZ"), adj="NSA", note=_SLOW_IMF, **_trade)
    many(_id, _name, "USD mn", gem(_gem, "PK EG MA KE"), adj="SA", note=_SLOW_WB, **_trade)
    add("PH", _id, _name, _PSA_TRADE.format(_ph), unit="USD", adj="SA", **_trade)
    add("CN", _id, _name, china("month", _CN_TRADE + _cn), unit="USD thousand", adj="NSA", **_trade)
    add("TW", _id, _name, f"datagovtw:8378/按美元計算/ {_tw}", unit="USD mn", adj="NSA", **_trade)
    add("HK", _id, _name, f"censtatd:410-50001?freq=M&sv=VAL_{_hk}&svDesc=HK$ million", unit="HKD mn", adj="NSA", **_trade)
    add("MY", _id, _name, f"dosm:trade_sitc_1d/{_my}?section=overall", unit="MYR", adj="NSA", **_trade)
add("SG", "exports", "Exports of goods without oil, made in Singapore", "singstat:M451301/1", unit="SGD thousand", adj="NSA", note="The number that the market watches.", **_trade)
add("SG", "imports", "Imports of goods", "singstat:M451002/2", unit="SGD thousand", adj="SA", **_trade)
for _id, _name, _unit, _key in (("exports_20d", "Exports in the first 20 days of the month", "USD mn", "exports"), ("imports_20d", "Imports in the first 20 days of the month", "USD mn", "imports"),
                                ("exports_20d.chips", "Exports of chips in the first 20 days of the month", "USD mn", "chips"), ("exports_20d.chips_yoy", "Exports of chips in the first 20 days, yearly change", "%", "chips_yoy")):
    add("KR", _id, _name, "kcs:" + _key, unit=_unit, adj="NSA", note="The first hard number for world trade each month. Not adjusted for working days.", **{**_trade, "agg": "avg"})
add("GB", "trade_balance", "Trade balance, goods and services", "ons:economy/nationalaccounts/balanceofpayments/timeseries/ikbj/mret", unit="GBP mn", adj="SA", **_trade)
_ca = dict(freq="1q", topic="Economic activity")
many("current_account", "Current account balance", "% of GDP", kei("Q.CA_GDP.PT_B1GQ._T.Y._Z", "JP KR CN IN ID CA MX CR BR CL CO AR CH NO IS GB TR IL SA ZA AU NZ"), agg="avg", adj="SA", note="Some countries come to the OECD one or two quarters late.", **_ca)
many("current_account.usd", "Current account balance", "USD", imf("BOP/{}.NETCD_T.CAB.USD.Q", "CN JP MY SG TH VN PH HK PK BD KZ UA QA IQ EG NG MA DZ GH PE EC"), agg="sum", adj="NSA", note=_SLOW_IMF, **_ca)
add("TW", "current_account.usd", "Current account balance", "datagovtw:10823/A.經常帳", unit="USD mn", agg="sum", adj="NSA", **_ca)
add("JP", "current_account.jpy", "Current account balance", "boj:BP01/BPBP6JYNCB", unit="JPY 100 mn", adj="NSA", **_trade)

# World trade and world industry, from the World Trade Monitor
_cpb = dict(unit="index 2021=100", **_activity)
for _id, _name, _code in (("trade_volume", "World trade in goods, volume", "tgz_w1_qnmi_sn"), ("trade_price", "World trade in goods, prices in USD", "tgz_w1_pdmi_sn")):
    add("WORLD", _id, _name, "cpb:trade_out/" + _code, **_cpb)
for _g, _id, _name, _a in (
        ("ADV", "", "", "i1"), ("EMG", "", "", "d1"), ("EA", "", "", "e6"), ("US", "", "", "us"), ("GB", "", "", "gb"), ("JP", "", "", "jp"), ("CN", "", "", "cn"),
        ("WORLD", ".asia_advanced", ", advanced Asia without Japan", "a3"), ("WORLD", ".asia_emerging", ", emerging Asia without China", "a5"), ("WORLD", ".latin_america", ", Latin America", "l1"),
        ("WORLD", ".africa_mideast", ", Africa and Middle East", "f3"), ("WORLD", ".east_europe", ", Eastern Europe and Central Asia", "t1")):
    add(_g, "exports_volume" + _id, "Exports of goods, volume" + _name, f"cpb:trade_out/xgz_{_a}_qnmi_sn", **_cpb)
    add(_g, "imports_volume" + _id, "Imports of goods, volume" + _name, f"cpb:trade_out/mgz_{_a}_qnmi_sn", **_cpb)
    if _id or _g in ("ADV", "EMG", "CN"):
        add(_g, "ip" + _id, "Industrial production" + _name, f"cpb:inpro_out/ipz_{_a}_qnmi_sp", **_cpb)
add("WORLD", "ip", "Industrial production", "cpb:inpro_out/ipz_w1_qnmi_sp", **_cpb)

# ---------------------------------------------------------------- surveys
_OECD_CLI = "OECD.SDD.STES,DSD_STES@DF_CLI/{}.M."
_CLI = _OECD_CLI + "LI.IX._Z.AA.IX._Z.H"
many("cli", "Composite leading indicator", "index, trend=100", oecd(_CLI, "US CA MX BR GB DE FR IT ES TR CN JP KR IN ID AU ZA G7 G20"), note="Made to show turning points of the economy 6 to 9 months early.", **_activity)
for _id, _name, _code in (("asia5", "five large Asian economies", "A5M"), ("nafta", "US, Canada and Mexico", "NAFTA"), ("europe4", "Germany, France, Italy and United Kingdom", "G4E")):
    add("WORLD", "cli." + _id, "Composite leading indicator, " + _name, "oecd:" + _CLI.format(_code), unit="index, trend=100", **_activity)
_SAME = "The OECD scales the national survey so that countries are comparable."
many("cci", "Consumer confidence", "index, long-term average=100", oecd(_OECD_CLI + "CCICP.IX._Z.AA.IX._Z.H", "GB CH TR CA MX BR CL CO JP KR ID IL AU G7 G20 OECD"), note=_SAME, **_activity)
many("bci", "Business confidence in industry", "index, long-term average=100", oecd(_OECD_CLI + "BCICP.IX._Z.AA.IX._Z.H", "GB CH TR MX CR BR CL CO KR CN IL G7 G20 OECD"), note=_SAME, **_activity)
add("CN", "cci", "Consumer confidence", *kei("M.CCICP.PB._Z.Y._Z", "CN").values(), unit="index, neutral=100", **_activity)
many("cci", "Consumer confidence, balance of answers", "%", kei("Q.CCICP.PB._Z.Y._Z", "ZA NZ IN"), **{**_activity, "freq": "1q"})
many("bci", "Business confidence in industry, balance of answers", "%", kei("Q.BCICP.PB.C.Y._Z", "ZA NZ AU NO CA ID"), **{**_activity, "freq": "1q"})
add("TR", "esi", "Economic sentiment", *eu("ei_bssi_m_r2?indic=BS-ESI-I&s_adj=SA&freq=M", "TR").values(), unit="index, average=100", **_activity)
_pmi = dict(unit="index, 50=no change", **_activity)
_FACTORY, _OTHER = "93ffbb1aa85740d3aa2618371508b606.", "7a64a6e25aec4a8e9dde044ecd9e2cce."
for _id, _name, _code in (
        ("pmi_mfg", "Purchasing managers, manufacturing", _FACTORY + "a09aa989bdcf4cffa2021795722eb916"), ("pmi_mfg.orders", "Purchasing managers, new orders", _FACTORY + "4151df33b53f4d02ae9f51fe402f1a50"),
        ("pmi_mfg.export_orders", "Purchasing managers, new export orders", _FACTORY + "fb245388740743d0974af1b00cfd27bb"), ("pmi_mfg.output_prices", "Purchasing managers, output prices", _FACTORY + "105a73cd48cc47d4a914ebccdedf24ec"),
        ("pmi_mfg.input_prices", "Purchasing managers, input prices", _FACTORY + "f8d4068c475844bb9485f9363935119e"), ("pmi_other", "Purchasing managers, services and construction", _OTHER + "88a150208f6e4a1db8babe41ae700f66"),
        ("pmi_construction", "Purchasing managers, construction", _OTHER + "97a152f401d64409892a7fdbe22b0225"), ("pmi_srv", "Purchasing managers, services", _OTHER + "6f77d579993b454d9e61776b7113a672"),
        ("pmi_composite", "Purchasing managers, all industries", "455378e1c3264a32875768a35ba5de76.55cdc89fa122446aa263912bdf14a540")):
    add("CN", _id, _name, china("month", _code), note="Official survey of the statistics office.", **_pmi)
add("TW", "pmi_mfg", "Purchasing managers, manufacturing", "datagovtw:6100/PMI", **_pmi)
add("TW", "pmi_other", "Purchasing managers, other industries", "datagovtw:6100/NMI", **{**_pmi, "adj": "NSA"})
add("TW", "export_orders", "Export orders, share of companies with a rise", "datagovtw:6099/領先指標構成項目.csv/外銷訂單動向指數(以家數計)", note="The amount of the orders is published by the ministry of economic affairs, which refuses automatic access.", **_pmi)
add("TW", "monitoring_score", "Business cycle score of the government", "datagovtw:6099/景氣指標與燈號.csv/景氣對策信號綜合分數", unit="points from 9 to 45", note="Below 17: weak. From 23 to 31: stable. From 38: overheated.", **_activity)

_tankan = dict(freq="1q", agg="last", geo="JP")
_WEIGHT = "Share of companies with 'favourable' minus share with 'unfavourable'."
_DI = dict(unit="percentage points", topic="Economic activity", note=_WEIGHT, **_tankan)
for _id, _name, _code, _more in (
        ("bci", "Tankan, large manufacturers", "TK99F1000601GCQ01000", {}), ("bci.services", "Tankan, large companies of other industries", "TK99F2000601GCQ01000", {}), ("bci.all", "Tankan, all companies", "TK99F0000601GCQ00000", {}),
        ("bci.small", "Tankan, small companies", "TK99F0000601GCQ03000", {}), ("bci.staff", "Tankan, companies with too many employees", "TK99F0000608GCQ00000", {"note": "Share of companies with too many employees minus share with too few."}),
        ("bci.output_prices", "Tankan, output prices of large manufacturers", "TK99F1000614GCQ01000", {"topic": "Inflation", "note": "Share of companies with higher prices minus share with lower prices."}),
        ("bci.input_prices", "Tankan, input prices of large manufacturers", "TK99F1000615GCQ01000", {"topic": "Inflation", "note": "Share of companies with higher prices minus share with lower prices."})):
    SERIES.append(S("jp." + _id, _name, refs="boj_tankan:" + _code, **{**_DI, **_more}))
SERIES.append(S("exp.jp.tankan_infl_1y", "Companies: consumer price inflation in one year", unit="%", topic="Inflation", refs="boj_tankan:TK99F0000204HCQ00000", **_tankan))
FORECASTS = [F(f"{_s}.tankan", _s, "level", "1q", "poll", "Bank of Japan, Tankan", f"boj_tankan:{_code}") for _s, _code in (("jp.bci", "TK99F1000601GCQ11000"), ("jp.bci.services", "TK99F2000601GCQ11000"))]

# ---------------------------------------------------------------- China: activity, property, output
_cn = dict(topic="Economic activity", adj="NSA")
_YTD = "Growth of the year to date against the same months of the year before."
_NOJAN = "January and February are not published separately."
for _id, _name, _code, _shift in (
        ("ip_yoy", "Industrial production, yearly change", "3f2e14f0542348ed9fe02476eca3450b.ef1b1765960d45a29b4d7c4ca91be916", ""), ("services_yoy", "Services production, yearly change", "2eb7c0ebd79a4225887d5ea68c7aed4c.3fc5439f03ec46a5a76e8032036e8c17", ""),
        ("retail_yoy", "Retail sales, yearly change", "d0cb882c7f27443ab6b3ef9421901961.aaac57d54d2e465d91bc9f3ea1a8618e", "")):
    add("CN", _id, _name, china("month", _code, shift=_shift), unit="%", freq="1m", agg="avg", note=_NOJAN, **_cn)
add("CN", "retail", "Retail sales", china("month", "d0cb882c7f27443ab6b3ef9421901961.1142a3a03e9045959e606a21822641ac"), unit="CNY 100 mn", freq="1m", agg="avg", note=_NOJAN, **_cn)
for _id, _name, _code in (
        ("investment_ytd", "Fixed investment", "5129067b149d4ddfbec1ffc478d35bfb.7e570cf8071c4734a7d78d9f0a70fbe1"), ("investment_ytd.private", "Fixed investment of private companies", "5129067b149d4ddfbec1ffc478d35bfb.287f55a9520d43a9b3e045860a49fedd"),
        ("property.investment_ytd", "Investment in property", "9206137ccf03460daa74b7799e0f3c31.205e08cba8c2409980db58c98da91b6f"), ("property.starts_ytd", "Started floor space", "cac0766314e045ea82f69886aabd31b0.d0bfd7e4b56a4bb98cea7cfd141475d9"),
        ("property.completions_ytd", "Completed floor space", "cac0766314e045ea82f69886aabd31b0.526de94de84b4b08a898d94a212d18b8"), ("property.sales_ytd", "Sold floor space of new homes", "e9bb62c29eaa49f0b6e88548fc3924aa.206c52536182472aae8e01b52aaeb201"),
        ("property.sales_value_ytd", "Sales value of new buildings", "9756d668012e4c96807ef1ea1749319c.2de1944906984790bc41d58d7c0cb885"), ("property.funds_ytd", "Funds of property developers", "4c5a2c305155451f99abf94e42305ba2.e3c3d04b40fc41348a82eb8b6fdcb28b"),
        ("profits_ytd", "Profits of industrial companies", "d760d189206642ce8afad57640408e09.7f30595d047445e0a3880ab928795892")):
    add("CN", _id, _name + ", growth in the year to date", china("month", _code), unit="%", freq="1m", agg="last", note=_YTD, **_cn)
for _id, _name, _code in (("gov_revenue_ytd", "Government revenue", "0083b57bb6b44d4d964b87a89192344e.03e60611a6be446099bef411599bceb0"), ("gov_spending_ytd", "Government spending", "37564a0046c14c059382e3ad26a0d94f.8dc84fd764df46a294e54a7662b1a38a")):
    add("CN", _id, _name + ", growth in the year to date", china("month", _code), unit="%", freq="1m", agg="last", note=_YTD, **{**_cn, "topic": "Public finance"})
for _id, _name, _unit, _topic, _code in (
        ("steel", "Output of crude steel", "10 000 tonnes", "Economic activity", "c72e324de29447e1a6917acd99c2d5ac.5f6643b26ae348baa1443f084cb3010e"), ("cement", "Output of cement", "10 000 tonnes", "Economic activity", "266c750660954ea088db882a78103733.7bdff70c9a094d34b0250c4611312e38"),
        ("metals", "Output of ten nonferrous metals", "10 000 tonnes", "Commodities", "2315d2792e91403a8f74d132e61c68a9.1a16966584594bc9bacc9c31b332e5f2"), ("coal", "Output of coal", "10 000 tonnes", "Energy", "0f433422e93141f49f3445bae65d0ff3.8f384e0069b34e5c89def94fdc58272e"),
        ("electricity", "Output of electricity", "100 mn kWh", "Energy", "1abb1cfea75847b8bf1a0e395d85966b.baafe3a9a09d4b39a366e5b625574aea"), ("refineries", "Crude oil processed by refineries", "10 000 tonnes", "Energy", "6d78bca5325c4207a5a9b37dd4be0cd9.67e10008c4ed472bb007c28e5a4b3832"),
        ("cars", "Output of motor vehicles", "10 000 vehicles", "Economic activity", "508bcbda312b4b1d9a6aba48f6c5c7eb.043652ba8bf34fd59c1092facd0c60d4"), ("electric_cars", "Output of electric and hybrid vehicles", "10 000 vehicles", "Economic activity", "8dedd34d41004a03ae790313a34cb27f.69dea360563d42f39881a070de56dbee"),
        ("chips", "Output of integrated circuits", "100 mn units", "Geostrategy", "decec4300f1249e89e409a64ac403ad8.09008937b0f148b7ac12855a9dbf8913"), ("robots", "Output of industrial robots", "robots", "Economic activity", "06fe9ca508d546c6800cc111112fa375.b8b61050c1ea400189696189b74cfc82"),
        ("solar", "Output of solar cells", "10 000 kW", "Energy", "b26bbe4fca814e9197de24852d2011d5.97951619231f4be6bee905d904d30bc2")):
    add("CN", "output." + _id, _name, china("month", _code), unit=_unit, freq="1m", agg="avg", topic=_topic, adj="NSA", note=_NOJAN)
for _id, _name, _code in (("capacity_use", "Capacity utilisation of industry", "57ae79552303418087eee8f4f35b4368"), ("capacity_use.mfg", "Capacity utilisation of manufacturing", "b26d4afe7263486a8573e2d4f55b2f65")):
    add("CN", _id, _name, china("quarter", "56a7def4ab0749d8800eab2415f90b54." + _code), unit="%", freq="1q", agg="avg", **_cn)

# ---------------------------------------------------------------- money, credit and public finance
_stock = dict(freq="1m", agg="last", topic="Credit")
_BANKS = "MFS_DC/{}.DCORP_"
many("m3", "Broad money", lcu("{}", CUR), imf(_BANKS + "L_BM.XDC.M", "NO CH UA MX IN ID TH MY PK HK KZ AU NZ BR AR CL CO AE KW IL EG MA DZ KE"), adj="NSA", note=_SLOW_IMF, **_stock)
many("credit", "Bank credit to the private sector", lcu("{}", CUR), imf(_BANKS + "A_ACO_PS.XDC.M", "NO CH UA MX IN ID TH MY PK HK KZ AU NZ BR AR CL CO AE KW IL EG MA DZ KE"), adj="NSA", note=_SLOW_IMF, **_stock)
many("m3", "Broad money", "index 2015=100", kei("M.MABM.IX._Z.Y._Z", "KR ZA"), adj="SA", **_stock)
_MONEY = "82130c6621a745cda3d64b090e733383."
for _g, _id, _name, _unit, _adj, _ref in (
        ("CN", "m2", "Money supply M2", "CNY 100 mn", "NSA", china("month", _MONEY + "f3c0ae453a54424489af41de315ec592")), ("CN", "m1", "Money supply M1", "CNY 100 mn", "NSA", china("month", _MONEY + "add08d4a1ca049158166f126e169edde")),
        ("JP", "m2", "Money supply M2", "JPY 100 mn", "NSA", "boj:MD02/MAM1NAM2M2MO"), ("JP", "loans", "Bank loans", "JPY 100 mn", "NSA", "boj:MD13/FAAPOBAL1"),
        ("TW", "m2", "Money supply M2", "TWD mn", "NSA", "datagovtw:6024/貨幣總計數 -Ｍ２-原始值"), ("TW", "m1", "Money supply M1B", "TWD mn", "NSA", "datagovtw:6024/貨幣總計數 -Ｍ１Ｂ-原始值"),
        ("CA", "m2", "Money supply M2", "CAD mn", "SA", "statcan:41552796"), ("GB", "m4", "Money supply M4", "GBP mn", "SA", "boe:iadb/LPMAUYN"), ("BR", "credit.total", "Bank credit, all borrowers", "BRL mn", "NSA", "bcb:20539")):
    add(_g, _id, _name, _ref, unit=_unit, adj=_adj, **_stock)
for _g, _id, _name, _ref in (("GB", "lending.consumer", "Net consumer credit", "boe:iadb/LPMB3PS"), ("GB", "lending.house", "Net mortgage lending", "boe:iadb/LPMVTVJ")):
    add(_g, _id, _name, _ref, unit="GBP mn", freq="1m", agg="sum", topic="Credit", adj="SA")
add("BR", "loan_rate", "Interest rate of new loans", "bcb:20714", unit="%", **_stock)
add("BR", "bad_loans", "Loans more than 90 days late, share of all loans", "bcb:21082", unit="%", **_stock)
add("BR", "gov_debt", "General government gross debt", "bcb:13762", unit="% of GDP", **{**_stock, "topic": "Public finance"})
add("GB", "gov_balance_gbp", "Government balance", "ons:economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/j5ii/pusf", unit="GBP mn", freq="1m", agg="sum", topic="Public finance", adj="NSA",
    note="Public sector without public sector banks. Minus means that the government borrows.")
