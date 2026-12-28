"""Croatia in depth, the former Yugoslavia (SI BA RS ME MK XK) and the ring around it (IT AT HU RO BG GR AL).

The families have the same names, units and Eurostat tables as in the module europe, so one request serves both modules.
National offices and central banks give what Eurostat does not have, or has later. Policy rates, yields, equities,
currencies and energy prices of these countries are in other modules.
"""
from ..geo import eurostat
from ..model import S

EU = "HR SI IT AT HU RO BG GR"
CANDIDATES = "BA RS ME MK XK AL"
HICP_AREAS = "HR SI RS ME MK XK IT AT HU RO BG GR AL"        # all except Bosnia and Herzegovina
SURVEYS = "HR SI RS ME MK IT AT HU RO BG GR AL"
LARGE = "HR SI RS IT AT HU RO"                               # economies with more detail

M90 = "Published about 90 days after the end of the month."
Q100 = "Published about 100 days after the end of the quarter."
Q110 = "Published about 110 days after the end of the quarter."
LATER = "One quarter later than the EU countries."

SERIES = []


def add(id, name, unit, freq, agg, topic, refs, adj="", note="", tol=0.005):
    """The country is a part of the ID: hr.cpi, exp.hr.prices"""
    geo = id.split(".")[id.startswith("exp.")].upper()
    SERIES.append(S(id, name, unit, freq, agg, topic, geo, refs, adj, note, tol))


def many(id, name, unit, freq, agg, topic, data, geos, adj="", note="", late={}, second=lambda g: None, tol=0.005):
    """One Eurostat table row for many countries. {} in the ID is the country. late has the notes of countries that publish later."""
    for g in geos.split():
        refs = [r for r in (f"eurostat:{data}&geo={eurostat(g)}", second(g)) if r]
        add(id.format(g.lower()), name, unit, freq, agg, topic, refs, adj, late.get(g, note), tol)


def ecb(key, geos=EU, hr=None):
    """The mirror at the ECB. {} in the key is the country. hr replaces it for Croatia."""
    return lambda g: hr if hr and g == "HR" else f"ecb:{key.format(g)}" if g in geos.split() else None


def survey(column):
    return lambda g: f"ecfin:main_indicators_sa_nace2/MONTHLY/{eurostat(g)}.{column}"


DZS = "pxweb:hr/"
PRICES = DZS + "Cijene/Indeksi potrošačkih cijena/Indeksi potrošačkih cijena – ECOICOP, ver. 2/"
CPI = PRICES + "ME_PS09.px?ECOICOP, ver. 2={}&Indikatori=4&Mjesec=*"
PAY = DZS + "Tržište rada/Zaposlenost i plaće - administrativni izvori/Od 2025/"
TOURISM = DZS + "Turizam/Dolasci i noćenja turista u komercijalnim smještajnim objektima/BS_TU11.px?Turist={}&Dolasci i noćenja={}&Godina=*&Mjesec=*"

# ---------------------------------------------------------------- consumer prices
_price = dict(unit="index 2025=100", freq="1m", agg="avg", topic="Inflation", adj="NSA")
HICP = "prc_hicp_minr?unit=I25&coicop18="
many("{}.cpi", "Consumer prices, HICP", data=HICP + "TOTAL", geos=HICP_AREAS, **_price,
     second=ecb("HICP/M.{}.N.000000.4D0.INX", hr=PRICES + "ME_PS11.px?ECOICOP, ver. 2=00&Indikatori=4&Mjesec=*"))
many("{}.cpi.core", "HICP without energy, food, alcohol and tobacco", data=HICP + "TOT_X_NRG_FOOD", geos=HICP_AREAS, **_price, second=ecb("HICP/M.{}.N.XEF000.4D0.INX"))
for _id, _name, _code in (("services", "HICP services", "SERV"), ("food", "HICP food, alcohol and tobacco", "FOOD"), ("energy", "HICP energy", "NRG")):
    many("{}.cpi." + _id, _name, data=HICP + _code, geos=HICP_AREAS, **_price)
many("{}.cpi.goods", "HICP industrial goods without energy", data=HICP + "IGD_NNRG", geos="HR IT", **_price)
many("{}.cpi.administered", "HICP administered prices", data=HICP + "AP", geos="HR SI RS HU", **_price)
add("hr.cpi_national", "Consumer prices, national index", refs=[CPI.format("00"), "hnb:J1/Consumer price indices (2025=100) > Total"], **_price)
add("hr.cpi_national.core", "National index without energy, food, beverages and tobacco", refs="hnb:J2/Index, 2025 = 100 > Overall index excluding energy, food, beverages and tobacco", **_price)
for _id, _name in (("goods", "Goods"), ("services", "Services")):
    add(f"hr.cpi_national.{_id}", f"National index, {_id}", refs=f"hnb:J1/Consumer price indices (2025=100) > {_name}", **_price)
for _code, _id, _name in (
        ("01", "food", "food and non-alcoholic drinks"), ("02", "alcohol_tobacco", "alcohol and tobacco"), ("03", "clothing", "clothing and shoes"),
        ("04", "housing", "housing, water, electricity and gas"), ("05", "household", "furniture and household equipment"), ("06", "health", "health"),
        ("07", "transport", "transport"), ("08", "communication", "information and communication"), ("09", "recreation", "recreation and culture"),
        ("10", "education", "education"), ("11", "restaurants", "restaurants and hotels"), ("12", "finance", "insurance and finance"),
        ("13", "other", "personal care and other"), ("PA1008", "energy", "energy")):
    add(f"hr.cpi_national.{_id}", f"National index, {_name}", refs=CPI.format(_code), **_price)
for _g in ("HU", "RO", "RS"):
    add(f"{_g.lower()}.cpi_national", "Consumer prices, national index", "index 2010=100", "1m", "avg", "Inflation", f"bis:WS_LONG_CPI/M.{_g}.628", "NSA",
        "The central bank has its target for this index, not for the HICP.")
_ba = {**_price, "unit": "index 2015=100", "note": "Eurostat has no price index for this country."}
add("ba.cpi", "Consumer prices, national index", refs="bhas:PRI_01/CPI >2015/00 > General Index", **_ba)
add("ba.cpi.food", "National index, food and non-alcoholic drinks", refs="bhas:PRI_01/CPI >2015/01 > FOOD AND NON-ALCOHOLIC BEVERAGES", **_ba)

# ---------------------------------------------------------------- producer, import, farm and construction prices
_ppi = dict(unit="index 2021=100", freq="1m", agg="avg", topic="Inflation", adj="NSA")
many("{}.ppi", "Producer prices of industry, domestic market", data="sts_inppd_m?unit=I21&s_adj=NSA&nace_r2=B-E36", geos="HR SI RS ME MK IT AT HU RO BG GR AL", **_ppi,
     late={"AL": "One month later than the other countries."},
     second={"HR": DZS + "Industrija/Indeks proizvođačkih cijena/BS_PP11.px?DJELATNOSTI=Ukupno&GODINA=*&MJESEC=*"}.get)
for _id, _name, _code in (("core", "Producer prices of industry without energy", "B_C_X_MIG_NRG"), ("intermediate", "Producer prices, intermediate goods", "MIG_ING"),
                          ("consumer", "Producer prices, non-durable consumer goods", "MIG_NDCOG"), ("energy", "Producer prices, energy", "MIG_NRG")):
    many("{}.ppi." + _id, _name, data="sts_inppd_m?unit=I21&s_adj=NSA&nace_r2=" + _code, geos="HR IT", **_ppi)
add("ba.ppi", "Producer prices of industry, domestic and foreign markets", refs="bhas:PRI_04/PPI/TOTAL INDEX > GENERAL INDEX", **_ppi)
_quarter = {**_ppi, "freq": "1q"}
add("xk.ppi", "Producer prices of industry", refs="pxweb:xk/ASKdata/Prices/Producer Price Index/PPI01new.px?Variables=0&Year/quarter=*", **_quarter)
many("{}.import_prices", "Import prices of industrial products", data="sts_inpi_m?s_adj=NSA&unit=I21&cpa2_1=CPA_B-D&indic_bt=PRC_IMP", geos="HR IT", **_ppi)
many("{}.ppi.services", "Producer prices of services", data="sts_sepp_q?s_adj=NSA&unit=I21&nace_r2=H-N_X_K&indic_bt=PRC_PRR", geos="HR IT", **_quarter)
many("{}.construction_prices", "Prices of new residential buildings, builder to owner", data="sts_copi_q?s_adj=NSA&unit=I21&indic_bt=PRC_PRR&cpa2_1=CPA_F41001_X_410014", geos="HR", **_quarter)
_quarter = {**_quarter, "unit": "index 2020=100"}
many("{}.farm_prices", "Prices of farm products at the producer", data="apri_pi_outq?freq=Q&p_adj=NI&unit=I20&am_item=AM140000", geos="HR", **_quarter)

# ---------------------------------------------------------------- wages and labour cost
_quarter["adj"] = "SA"
many("{}.gdp_deflator", "GDP deflator", data="namq_10_gdp?unit=PD20_EUR&s_adj=SCA&na_item=B1GQ", geos="HR IT", **_quarter)
many("{}.wages", "Hourly wages, labour cost index", data="lc_lci_r2_q?s_adj=SCA&unit=I20&nace_r2=B-S&lcstruct=D11", geos=EU + " RS", **_quarter)
many("{}.labour_cost", "Hourly labour cost, labour cost index", data="lc_lci_r2_q?s_adj=SCA&unit=I20&nace_r2=B-S&lcstruct=D1_D4_MD5", geos="HR IT", **_quarter)
many("{}.ulc", "Unit labour cost", data="namq_10_lp_ulc?unit=I20&s_adj=SCA&na_item=NULC_PER", geos=EU + " RS", late={"RS": LATER}, **_quarter)
many("{}.productivity", "Real GDP per person employed", data="namq_10_lp_ulc?unit=I20&s_adj=SCA&na_item=RLPR_PER", geos=EU + " RS", late={"RS": LATER}, **{**_quarter, "topic": "Economic activity"})
_pay = dict(freq="1m", agg="avg", topic="Inflation", adj="NSA")
_eur = {**_pay, "unit": "EUR per month"}
add("hr.wages.net", "Average net wage", refs=["dzs:basic/Average net earnings in euros", "hnb:J4/Nominal amount in euro", PAY + "T01.px?DJELATNOST=000&GODINA=*&PERIOD=*&PLAĆA=2"], **_eur)
add("hr.wages.gross", "Average gross wage", refs=["dzs:basic/Average gross earnings in euros", PAY + "T01.px?DJELATNOST=000&GODINA=*&PERIOD=*&PLAĆA=1"], **_eur)
add("hr.wages.median", "Median net wage", refs=PAY + "T08.px?PERCENTILI=6&GODINA=*&PERIOD=*&PLAĆA=2", **_eur)
add("hr.wages_yoy.real", "Real net wages, yearly change", refs="dzs:basic/Real growth of net earnings", **{**_pay, "unit": "%"})
_rsd = {**_pay, "unit": "RSD per month"}
add("rs.wages.net", "Average net wage", refs=["sors:2403040101IND01", "nbs:SBRS05/Average net wages, total"], **_rsd)
add("rs.wages.gross", "Average gross wage", refs=["sors:2403040101IND02", "nbs:SBRS05/Average gross wages, total"], **_rsd)
add("rs.wages.median", "Median net wage", refs="sors:2403040107IND01", **_rsd)
add("ba.wages.net", "Average net wage", refs="bhas:LAB_01/NPL BPL/UKNPL > TOTAL NETT EARNINGS", **_pay, unit="BAM per month", note=M90)
add("ba.wages.gross", "Average gross wage", refs="bhas:LAB_01/NPL BPL/UKBPL > TOTAL GROSS EARNINGS", **_pay, unit="BAM per month", note=M90)
_mk = "pxweb:mk/MakStat/PazarNaTrud/Plati/MesecnaBrutoNeto/"
add("mk.wages.net", "Average net wage", refs=_mk + "175_PazTrud_Mk_neto_ml.px?Сектори=100&Месец=*", **_pay, unit="MKD per month")
add("mk.wages.gross", "Average gross wage", refs=_mk + "125_PazTrud_Mk_bruto_ml.px?Сектор=100&Месец=*", **_pay, unit="MKD per month")
add("me.wages.net", "Average net wage", refs="monstat:rad.neto/uk", **_eur, note="The page of the office starts in 2025.")
add("me.wages.gross", "Average gross wage", refs="monstat:rad.bruto/uk", **_eur, note="The page of the office starts in 2025.")
_al = "instat:wages/Average monthly wage per employee and approved minimum wage/"
add("al.wages.gross", "Average gross wage", refs=_al + "Average monthly wage gross per employee", **{**_pay, "freq": "1q"}, unit="ALL per month")
add("al.wages.median", "Median gross wage", refs=_al + "Median gross monthly wage", **{**_pay, "freq": "1q"}, unit="ALL per month")
_xk = "pxweb:xk/ASKdata/Labour market/Niveli i Pagave/tab01.px?Variabla=0&Bruto/neto={}&Viti=*"
add("xk.wages.net", "Average net wage", refs=_xk.format(1), **{**_eur, "freq": "1y"})
add("xk.wages.gross", "Average gross wage", refs=_xk.format(0), **{**_eur, "freq": "1y"})

# ---------------------------------------------------------------- GDP
_gdp = dict(unit="EUR mn, prices of 2020", freq="1q", agg="sum", topic="Economic activity", adj="SA")
_late = dict.fromkeys("BA RS MK AL".split(), LATER)
many("{}.gdp", "Real GDP", data="namq_10_gdp?unit=CLV20_MEUR&s_adj=SCA&na_item=B1GQ", geos="HR SI BA RS ME MK IT AT HU RO BG GR AL", late=_late, **_gdp,
     second=ecb("MNA/Q.Y.{}.W2.S1.S1.B.B1GQ._Z._Z._Z.EUR.LR.N"))
for _id, _name, _item in (("consumption", "Real consumption of households", "P31_S14_S15"), ("government", "Real consumption of government", "P3_S13"),
                          ("investment", "Real fixed investment", "P51G"), ("exports", "Real exports of goods and services", "P6"), ("imports", "Real imports of goods and services", "P7")):
    many("{}.gdp." + _id, _name, data="namq_10_gdp?unit=CLV20_MEUR&s_adj=SCA&na_item=" + _item, geos=LARGE, late=_late, **_gdp)
for _id, _name, _item in (("consumption", "consumption of households", "P31_S14_S15"), ("government", "consumption of government", "P3_S13"), ("investment", "fixed investment", "P51G"),
                          ("stocks", "changes in stocks", "P52_P53"), ("exports", "exports", "P6"), ("imports", "imports", "P7")):
    many("{}.gdp_contrib." + _id, f"Part of quarterly GDP growth from {_name}", data="namq_10_gdp?unit=CON_PPCH_PRE&s_adj=SCA&na_item=" + _item, geos="HR IT",
         **{**_gdp, "unit": "percentage points", "agg": "avg"})
for _id, _name, _code in (("industry", "industry", "B-E"), ("construction", "construction", "F"), ("trade_tourism", "trade, transport and tourism", "G-I"), ("it", "information and communication", "J")):
    many("{}.gva." + _id, f"Real value added of {_name}", data="namq_10_a10?unit=CLV20_MEUR&s_adj=SCA&na_item=B1G&nace_r2=" + _code, geos="HR", **_gdp)
many("{}.gdp.nominal", "GDP at current prices", data="namq_10_gdp?unit=CP_MEUR&s_adj=SCA&na_item=B1GQ", geos="HR", **{**_gdp, "unit": "EUR mn"})
_growth = dict(unit="%", freq="1q", agg="avg", topic="Economic activity", adj="NSA")
add("rs.gdp_yoy", "Real GDP, yearly change", refs="sors:0902020102IND01?IDStavkeBDP=40&IDVrPod=5", **_growth, note="Earlier than the level at Eurostat.")
_xk = "pxweb:xk/ASKdata/National and government accounts/"
add("xk.gdp_yoy", "Real GDP, yearly change", refs=_xk + "National accounts/Quarterly national accounts/gdp09_1.px?Variabla=0&Viti/tremujori=*", **_growth)
add("xk.gdp.nominal", "GDP at current prices", "EUR thousand", "1q", "sum", "Economic activity",
    _xk + "National accounts/Quarterly national accounts/BPV_CurrentT05_AL.px?Kategoria e shpenzimeve=B1GQ&Tremujori=*", "NSA",
    "The table says EUR million, but its values are EUR thousand.")

# ---------------------------------------------------------------- output, sales, construction
_volume = dict(unit="index 2021=100", freq="1m", agg="avg", topic="Economic activity", adj="SA")
_quarter = {**_volume, "freq": "1q"}
_LAST = {"AL": "One month later than the other countries.", "GR": "One month later than the other countries."}
many("{}.ip", "Industrial production", data="sts_inpr_m?unit=I21&s_adj=SCA&nace_r2=B-D", geos="HR SI BA RS ME MK IT AT HU RO BG GR AL", late={"AL": _LAST["AL"]}, **_volume,
     second={"HR": DZS + "Industrija/Indeks industrijske proizvodnje/BS_IN13.px?DJELATNOSTI=Total&GODINA=*&MJESEC=*"}.get)
for _id, _name, _code in (("manufacturing", "Production of manufacturing", "C"), ("capital", "Production of capital goods", "MIG_CAG"), ("intermediate", "Production of intermediate goods", "MIG_ING"),
                          ("consumer", "Production of non-durable consumer goods", "MIG_NDCOG"), ("energy", "Production of energy", "MIG_NRG_X_E")):
    many("{}.ip." + _id, _name, data="sts_inpr_m?unit=I21&s_adj=SCA&nace_r2=" + _code, geos="HR", **_volume)
many("{}.industry_turnover", "Turnover of industry", data="sts_intv_m?nace_r2=B_C&s_adj=SCA&unit=I21&indic_bt=NETTUR", geos="HR", note=M90, **_volume)
many("{}.industry_turnover.domestic", "Turnover of industry, domestic market", data="sts_intvd_m?nace_r2=B_C&s_adj=SCA&unit=I21&indic_bt=NETTUR_DOM", geos="HR", note=M90, **_volume)
many("{}.industry_turnover.foreign", "Turnover of industry, foreign markets", data="sts_intvnd_m?nace_r2=B_C&s_adj=SCA&unit=I21&indic_bt=NETTUR_NDOM", geos="HR", note=M90, **_volume)
add("xk.manufacturing_turnover", "Turnover volume of manufacturing", refs="pxweb:xk/ASKdata/Short-term statistics/Short-term Industry Statistics/Statistikat Afatshkurtëra të Industrisë mujore/tab01.px?Sektori=1&Viti/muaji=*",
    **{**_volume, "adj": "NSA"}, note="The office has no index of industrial production.")
many("{}.construction", "Construction output", data="sts_copr_m?unit=I21&s_adj=SCA&nace_r2=F", geos="HR SI MK IT AT HU RO BG", late={"MK": _LAST["AL"]}, **_volume)
many("{}.construction", "Construction output", data="sts_copr_q?indic_bt=PRD&nace_r2=F&s_adj=SCA&unit=I21", geos="RS ME GR AL", **_quarter)
add("ba.construction", "Construction output", refs="bhas:CON_01/BIH IPC/Index of production in construction - Total > Seasonal adjusted Index", **_quarter)
many("{}.retail", "Retail sales volume, without motor vehicles", data="sts_trtu_m?unit=I21&s_adj=SCA&nace_r2=G47&indic_bt=VOL_SLS", geos="HR SI RS ME MK IT AT HU RO BG GR AL", late=_LAST, **_volume,
     second={"HR": DZS + "Trgovina na malo/Indeks prometa trgovine na malo/BS_TR26.px?DJELATNOSTI=G47&GODINA=*&MJESEC=*"}.get)
for _id, _name, _code in (("food", "food, drinks and tobacco", "G47_FOOD"), ("nonfood", "products without food and fuel", "G47_NFOOD_X_G473"), ("fuel", "motor fuel", "G473")):
    many("{}.retail." + _id, f"Retail sales volume, {_name}", data=f"sts_trtu_m?unit=I21&s_adj=SCA&nace_r2={_code}&indic_bt=VOL_SLS", geos="HR", **_volume)
add("ba.retail", "Retail sales volume, without motor vehicles", refs="bhas:STS_01/RTI volume/ukupno 47 > Seasonal adjusted Index > Total retail trade", **_volume)
many("{}.services", "Services output", data="sts_sepr_m?unit=I21&s_adj=SCA&nace_r2=G-N_X_K", geos=EU, note=M90, **_volume)
_permits = "sts_cobp_q?indic_bt=BPRM_DW&cpa2_1=CPA_F41001_X_410014&unit=I21&s_adj="
many("{}.permits", "Building permits, number of dwellings", data=_permits + "SCA", geos="HR SI RS IT AT HU GR", late=dict.fromkeys("RS IT AT GR".split(), "One quarter later than the other countries."), **_quarter)
many("{}.permits", "Building permits, number of dwellings", data=_permits + "NSA", geos="ME MK RO BG AL", **{**_quarter, "adj": "NSA"})
_count = dict(freq="1m", agg="sum", topic="Economic activity", adj="NSA")
add("hr.permits.number", "Building permits issued", "permits", refs="dzs:permits/Total > Number of permits", **_count)
add("hr.permits.dwellings", "Dwellings in the building permits issued", "dwellings", refs="dzs:dwellings/Total", **_count)
for _g in "SI IT AT HU RO GR".split():
    add(f"{_g.lower()}.car_registrations", "New passenger cars registered", "cars",
        refs="oecd:OECD.SDD.STES,DSD_STES@DF_INDSERV/{}.M.TOCAPA.VEH.G45.N._Z._Z.N".format({"SI": "SVN", "IT": "ITA", "AT": "AUT", "HU": "HUN", "RO": "ROU", "GR": "GRC"}[_g]), **_count)
add("hr.car_registrations", "New passenger cars registered", "cars", refs="dzs:vehicles/First registration of new vehicles > Passenger cars", **_count, note=M90)
add("hr.car_registrations.used", "Used passenger cars, first registration in the country", "cars", refs="dzs:vehicles/First registration of used vehicles > Passenger cars", **_count, note=M90)

# ---------------------------------------------------------------- tourism and transport
many("{}.tourist_nights", "Nights in tourist accommodation", "nights", data="tour_occ_nim?c_resid=TOTAL&unit=NR&nace_r2=I551-I553", geos="SI ME IT AT HU BG GR AL", note=M90, **_count)
for _table, _id, _name, _unit, _code in (("tour_occ_nim", "nights", "Nights", "nights", 2), ("tour_occ_arm", "arrivals", "Arrivals", "persons", 1)):
    for _part, _who, _guest, _t in (("", "", "TOTAL", 0), (".domestic", " of residents", "DOM", 1), (".foreign", " of guests from abroad", "FOR", 2)):
        add(f"hr.tourist_{_id}{_part}", f"{_name}{_who} in tourist accommodation", _unit,
            refs=[TOURISM.format(_t, _code), f"eurostat:{_table}?c_resid={_guest}&unit=NR&nace_r2=I551-I553&geo=HR"], **_count)
add("ba.tourist_nights", "Nights in tourist accommodation", "nights", refs="bhas:TUR_01/TUR 01/UK NT > Total number of nights", **_count)
add("me.tourist_nights.all", "Nights in tourist accommodation, with private rooms", "nights", refs="monstat:tur.mj.uk/noc", **_count, note="The page of the office starts in 2025.")
many("{}.flights", "Commercial flights", "flights", data="avia_tf_cm?schedule=TOTAL&unit=NR", geos="HR SI BA RS ME MK IT AT HU RO BG GR AL", **_count)
add("hr.air_passengers", "Passengers at airports", "thousand persons", refs="dzs:airports/Traffic of passengers", **_count)
add("hr.sea_passengers", "Passengers in seaports", "thousand persons", refs="dzs:seaports/Traffic of passengers", **_count)
add("hr.port_goods", "Goods in seaports", "thousand tonnes", refs="dzs:seaports/Traffic of goods", **_count)
_boxes = DZS + "Transport i komunikacije/Promet u morskim lukama/WPX05.px?Godina=*&Mjesec=*&Luka=HRRJK&Veličina kontejnera=0&Smjer={}&Broj kontejnera (u TEU)=1"
add("hr.containers.loaded", "Containers in the port of Rijeka, loaded on ships", "TEU", refs=_boxes.format(1), **_count, note=M90)
add("hr.containers.unloaded", "Containers in the port of Rijeka, unloaded from ships", "TEU", refs=_boxes.format(2), **_count, note=M90)

# ---------------------------------------------------------------- labour market
_rate = dict(unit="%", freq="1m", agg="avg", topic="Economic activity", adj="SA")
_MISSING = "The country sends its data one or two months later than the others."
many("{}.unemp", "Unemployment rate", data="une_rt_m?s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T", geos=EU + " BA MK", late={"BA": _MISSING}, **_rate, second=ecb("LFSI/M.{}.S.UNEHRT.TOTAL0.15_74.T"))
many("{}.unemp", "Unemployment rate", data="une_rt_q?s_adj=SA&age=Y15-74&unit=PC_ACT&sex=T", geos="RS", **{**_rate, "freq": "1q"})
_survey = {**_rate, "freq": "1q", "adj": "NSA"}
add("me.unemp", "Unemployment rate", refs="monstat:rad.ars.q/s_uk", **_survey)
add("al.unemp", "Unemployment rate, 15 to 64 years", refs="instat:employment-and-unemployment-from-lfs/Labour Force Survey, Unemployment rate/15-64 years", **_survey)
add("al.employment_rate", "Employment rate, 15 to 64 years", refs="instat:employment-and-unemployment-from-lfs/Labour Force Survey, Employment rate/15-64 years", **_survey)
add("xk.unemp", "Unemployment rate, 15 to 64 years", refs="pxweb:xk/ASKdata/Labour market/Anketa e Fuqisë Punëtore/Quarterly labour market/tab20.px?Papunësia=1&Grup mosha=0&Gjinia=2&Viti/tremujori=*",
    **_survey, note="The office publishes this survey up to 9 months after the end of the quarter.")
many("{}.unemp.youth", "Unemployment rate, younger than 25 years", data="une_rt_m?s_adj=SA&age=Y_LT25&unit=PC_ACT&sex=T", geos=EU + " BA MK", late=dict.fromkeys("HR SI RO BA MK".split(), "The months of a quarter come together, after the quarter."), **_rate)
_people = dict(freq="1q", agg="avg", topic="Economic activity")
_jobs = "namq_10_pe?unit=THS_PER&na_item=EMP_DC&s_adj="
many("{}.employment", "Employment", "thousand persons", data=_jobs + "SCA", geos="HR SI RS ME MK IT AT HU RO BG", late={"RS": LATER, "MK": LATER}, adj="SA", **_people)
many("{}.employment", "Employment", "thousand persons", data=_jobs + "SA", geos="GR", adj="SA", **_people)
many("{}.employment", "Employment, labour force survey", "thousand persons", data="lfsi_emp_q?indic_em=EMP_LFS&s_adj=SA&sex=T&age=Y15-74&unit=THS_PER", geos="BA", adj="SA", **_people)
add("hr.employment.registered", "Persons in employment, administrative sources", "persons", "1m", "avg", "Economic activity", "dzs:employment/Total persons in employment", "NSA")
add("rs.employment.registered", "Persons in employment, administrative sources", "persons", "1m", "avg", "Economic activity", "sors:24021202IND01?IDModalitetRegZap=00", "NSA")
add("hr.unemp.registered_rate", "Registered unemployment rate", refs="dzs:basic/Registered unemployment rate", **{**_rate, "adj": "NSA"})
many("{}.vacancy_rate", "Vacant jobs as a share of all jobs", data="jvs_q_r21?nace_r2_1=B-T&sizeclas=TOTAL&indic_em=JVR&s_adj=SA", geos=EU, **{**_rate, "freq": "1q"})
add("it.job_postings", "Job advertisements on Indeed", "index 2020-02-01=100", "1d", "avg", "Economic activity", "indeed:postings/IT", "SA", "The publisher renews the file only once or twice in a month.")
add("it.wages_yoy.posted", "Wages in job advertisements, yearly change", "fraction (0.01 = 1 %)", "1m", "avg", "Inflation", "indeed:wages/IT", "NSA", "Indeed wage tracker, mean of 3 months. The publisher gives a fraction.")
_moves = DZS + "Stanovništvo/Migracije/SM31.px?Prostorna jedinica=0&Doseljeni/Odseljeni={}&Godina=*"
add("hr.immigration", "Persons who moved into the country", "persons", "1y", "sum", "Economic activity", _moves.format(3))
add("hr.emigration", "Persons who moved abroad", "persons", "1y", "sum", "Economic activity", _moves.format(7))

# ---------------------------------------------------------------- housing
_house = dict(unit="index 2025=100", freq="1q", agg="avg", topic="Economic activity", adj="NSA", note=Q100)
_HPI = DZS + "Cijene/Indeksi cijena stambenih objekata/ME_PS14.px?Kategorije={}&Indikatori=3&Tromjesečje=*"
many("{}.hpi", "House prices", data="prc_hpi_q?purchase=TOTAL&unit=I25_Q", geos="HR SI IT AT HU RO BG", **_house, second=ecb("RESR/Q.{}._T.N._TR.TVAL.4D0.TB.N.IX", hr=_HPI.format(0)))
for _id, _name, _code, _hnb in (("new", "new dwellings", 1, "New dwellings"), ("existing", "existing dwellings", 2, "Existing dwelings"), ("zagreb", "Zagreb", 3, "City of Zagreb"),
                                ("coast", "Adriatic coast", 4, "Adriatic coast"), ("other", "other regions", 5, "Other")):
    add(f"hr.hpi.{_id}", f"House prices, {_name}", refs=[_HPI.format(_code), f"hnb:J3/Basic indices, 2025 = 100 > {_hnb}"], **_house)
for _g in ("GR", "RS", "MK"):
    add(f"{_g.lower()}.hpi", "House prices", refs=f"bis:WS_SPP/Q.{_g}.N.628", **{**_house, "unit": "index 2010=100", "note": "Eurostat has no index for this country. The BIS calculates this base year."})
add("xk.hpi", "House prices", refs="pxweb:xk/ASKdata/Prices/Indeksi i Çmimeve të Pronës Banesore/IPBN01.px?Variables=0&Year/quarter=*", **{**_house, "unit": "index 2018=100", "note": ""})
_metre = dict(unit="EUR per m2", freq="1q", agg="last", topic="Economic activity")
for _id, _name, _place in (("total", "Price of new dwellings sold", "Republic of Croatia"), ("zagreb", "Price of new dwellings sold, Zagreb", "Zagreb"), ("other", "Price of new dwellings sold, other places", "Other settlements")):
    add(f"hr.home_price.{_id}", _name, refs=f"dzs:dwelling prices/{_place}", **_metre, note="Data for half-years, at the first quarter of each half-year. Published about 3 months after its end.")
add("me.home_price.total", "Price of new dwellings", refs="monstat:dwelling prices/Crna Gora", **_metre)
add("me.home_price.podgorica", "Price of new dwellings, Podgorica", refs="monstat:dwelling prices/Podgorica", **_metre)
_sales = {**_count, "freq": "1q", "note": Q100}
many("{}.home_sales", "Dwellings sold to households", "dwellings", data="prc_hpi_hsnq?purchase=TOTAL&unit=NR", geos="HR SI AT HU BG", **_sales)
many("{}.home_sales_value", "Dwellings sold to households, value", "EUR", data="prc_hpi_hsvq?purchase=TOTAL&unit=EUR", geos="HR", **_sales)

# ---------------------------------------------------------------- surveys
_answers = {**_rate}
_index = {**_rate, "unit": "index, average=100"}
_ask = {**_rate, "freq": "1q"}
_asked = {**_rate, "topic": "Inflation"}
many("{}.esi", "Economic sentiment", data="ei_bssi_m_r2?s_adj=SA&indic=BS-ESI-I", geos=SURVEYS, second=survey("ESI"), **_index)
many("{}.cci", "Consumer confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-CSMCI-BAL", geos=SURVEYS, second=survey("CONS"), **_answers)
many("{}.bci", "Industrial confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-ICI-BAL", geos=SURVEYS, second=survey("INDU"), **_answers)
many("{}.bci.services", "Services confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-SCI-BAL", geos=LARGE, second=survey("SERV"), **_answers)
many("{}.bci.retail", "Retail confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-RCI-BAL", geos=LARGE, second=survey("RETA"), **_answers)
many("{}.bci.construction", "Construction confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-CCI-BAL", geos=LARGE, second=survey("BUIL"), **_answers)
many("exp.{}.employment", "Employment expectations of companies", data="ei_bsee_m_r2?s_adj=SA&unit=INX&indic=BS-EEI-I", geos=LARGE, second=survey("EEI"), **_index)
many("exp.{}.prices", "Consumers: prices in the next 12 months, balance of answers", data="ei_bsco_m?s_adj=SA&unit=BAL&indic=BS-PT-NY", geos=LARGE, **_asked)
many("exp.{}.selling_prices", "Industry: selling prices in the next 3 months, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-ISPE", geos="HR IT", **_asked)
many("exp.{}.selling_prices.services", "Services: selling prices in the next 3 months, balance of answers", data="ei_bsse_m_r2?s_adj=SA&unit=BAL&indic=BS-PE3M", geos="HR IT", **_asked)
many("exp.{}.production", "Production expectations of industry, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-IPE", geos="HR IT", **_answers)
many("exp.{}.unemployment", "Consumers: unemployment in the next 12 months, balance of answers", data="ei_bsco_m?s_adj=SA&unit=BAL&indic=BS-UE-NY", geos="HR IT", **_answers)
many("{}.orders_balance", "Order books of industry, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-IOB", geos="HR IT", **_answers)
many("{}.stocks_balance", "Stocks of finished products, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-ISFP", geos="HR IT", **_answers)
many("{}.labour_hoarding", "Companies that keep staff although output falls", data="ei_bslh_m_r2?s_adj=SA&unit=INX&indic=BS-LHI-I", geos="HR IT", **_answers)
many("{}.capacity_use", "Capacity utilisation of industry", data="ei_bsin_q_r2?s_adj=SA&indic=BS-ICU-PC", geos=LARGE, **_ask)
many("{}.demand_shortage", "Industry limited by weak demand, share of companies", data="ei_bsin_q_r2?s_adj=SA&indic=BS-FLP2-PC", geos="HR IT", **_ask)
many("{}.labour_shortage", "Industry limited by lack of staff, share of companies", data="ei_bsin_q_r2?s_adj=SA&indic=BS-FLP3-PC", geos="IT", **_ask)
many("{}.labour_shortage.services", "Services limited by lack of staff, share of companies", data="ei_bsse_q_r2?s_adj=SA&unit=BAL&indic=BS-FLB3-PC", geos="HR IT", **_ask)
for _g in ("HR", "IT"):
    add(f"{_g.lower()}.uncertainty", "Economic uncertainty of companies and consumers, balance of answers", refs=f"ecfin:uncertainty_total_nsa_nace2/AGGREGATE/{_g}.UNC", **{**_answers, "adj": "NSA"})

# ---------------------------------------------------------------- external trade and balance of payments
_trade = dict(unit="EUR mn", freq="1m", agg="sum", topic="Economic activity")
for _id, _name, _flow in (("exports", "Exports of goods", "EXP"), ("imports", "Imports of goods", "IMP"), ("trade_balance", "Trade balance, goods", "BAL_RT")):
    many("{}." + _id, _name, data="ei_eteu27_2020_m?indic=ET-T&unit=MIO-EUR-SA&stk_flow=" + _flow + "&partner=WORLD", geos=EU, adj="SA", **_trade)
    many("{}." + _id, _name, data="ext_st_eftacc?stk_flow=" + _flow + "&indic_et=TRD_VAL&partner=WORLD&sitc06=TOTAL", geos=CANDIDATES, adj="NSA", **_trade, tol=0.07,
         second={"exports": {"RS": "sors:1702IND01?IDVrPod=2"}, "imports": {"RS": "sors:1702IND02?IDVrPod=2"}}.get(_id, {}).get,
         late={"RS": "The national office counts 3 to 5 % more trade than Eurostat."} if _flow != "BAL_RT" else {})
_month = "ext_st_27_2020msbec?stk_flow={}&indic_et=TRD_VAL&partner=WORLD&bclas_bec=TOTAL&geo=HR"
add("hr.exports.nsa", "Exports of goods, not adjusted", refs=["dzs:trade/Export > Mln euro", "eurostat:" + _month.format("EXP")], adj="NSA", **_trade, note=M90)
add("hr.imports.nsa", "Imports of goods, not adjusted", refs=["dzs:trade/Import > Mln euro", "eurostat:" + _month.format("IMP")], adj="NSA", **_trade, note=M90 + " Eurostat counts about 1 % more imports.", tol=0.02)
_gap = dict(freq="1q", topic="Economic activity", adj="NSA", note=Q110)
many("{}.current_account", "Current account balance", "% of GDP", agg="avg", data="bop_gdp6_q?freq=Q&unit=PC_GDP&s_adj=NSA&bop_item=CA&stk_flow=BAL&partner=WRL_REST", geos=EU + " " + CANDIDATES,
     late={"XK": "One quarter later than the other countries."}, **_gap)
_flows = dict(unit="EUR mn", agg="sum", **_gap)
_BOP = "bop_c6_q?currency=MIO_EUR&bop_item={}&sector10=S1&sectpart=S1&stk_flow={}&partner=WRL_REST"
many("{}.services_balance", "Services balance", data=_BOP.format("S", "BAL"), geos=EU + " " + CANDIDATES, **_flows)
many("{}.travel_income", "Income from foreign tourists", data=_BOP.format("SD", "CRE"), geos=EU + " " + CANDIDATES, second={"HR": "hnb:H2/Travel > Credit"}.get, **_flows)
many("{}.travel_spending", "Spending of residents on travel abroad", data=_BOP.format("SD", "DEB"), geos="HR", second={"HR": "hnb:H2/Travel > Debit"}.get, **_flows)
many("{}.it_services_exports", "Exports of IT and telecommunication services", data=_BOP.format("SI", "CRE"), geos="HR SI BA RS MK HU RO BG", **_flows)
many("{}.fdi", "Direct investment from abroad, net inflow", data=_BOP.format("FA__D__F", "LIAB"), geos=EU + " " + CANDIDATES, second={"HR": "hnb:H1/Direct investment > Liabilities"}.get, **_flows)
many("{}.transfers_in", "Current transfers from abroad, mostly remittances", data=_BOP.format("IN2", "CRE"), geos=CANDIDATES, **_flows)
for _id, _name, _hnb, _item in (("total", "Current account balance", "CURRENT ACCOUNT (1+6)", "CA"), ("goods", "Current account, goods", "Goods", "G"), ("income", "Current account, primary income", "Primary income", "IN1"),
                                ("transfers", "Current account, secondary income", "Secondary income", "IN2")):
    add(f"hr.current_account_eur.{_id}", _name, refs=[f"hnb:H1/{_hnb}", f"eurostat:{_BOP.format(_item, 'BAL')}&geo=HR"], **{**_flows, "note": Q110 + " Eurostat can have an earlier version, with a difference of about 1 %."}, tol=0.02)
add("hr.capital_account", "Capital account balance, mostly EU funds", refs="hnb:H1/CAPITAL ACCOUNT", **_flows)
add("hr.niip", "Net international investment position", "EUR mn", "1q", "last", "Economic activity", "hnb:H16/International investment position (net)", note=Q110)
add("hr.external_debt", "Gross external debt", "EUR mn", "1m", "last", "Economic activity", "hnb:H12/GROSS EXTERNAL DEBT POSITION", note="The three months of a quarter come together, about 110 days after its end.")
add("hr.reserve_assets", "Official reserve assets of the central bank", "EUR mn", "1m", "last", "Central banks", "hnb:H8/Official reserve assets")
add("xk.remittances_eur", "Remittances from abroad", "EUR mn", "1m", "sum", "Economic activity", "cbk:remittances/Gjithsej dërgesat e migrantëve", "NSA")
add("al.remittances_eur", "Remittances from abroad, net", "EUR mn", "1q", "sum", "Economic activity", "bankofalbania:705/3/Of which: Workers' remittances", "NSA")

# ---------------------------------------------------------------- public finance
_public = dict(unit="% of GDP", freq="1q", topic="Public finance", note=Q110)
many("{}.gov_debt", "Government gross debt", data="gov_10q_ggdebt?na_item=GD&sector=S13&unit=PC_GDP", geos=EU, agg="last", second=ecb("GFS/Q.N.{}.W0.S13.S1.C.L.LE.GD.T._Z.XDC_R_B1GQ_CY._T.F.V.N._T"), **_public)
many("{}.gov_balance", "Government balance", data="gov_10q_ggnfa?unit=PC_GDP&s_adj=SCA&sector=S13&na_item=B9", geos=EU, agg="avg", adj="SA", **_public)
many("{}.gov_interest", "Government interest payments", data="gov_10q_ggnfa?unit=PC_GDP&s_adj=NSA&sector=S13&na_item=D41PAY", geos=EU, agg="avg", adj="NSA", **_public)
_budget = dict(unit="EUR mn", freq="1q", agg="sum", topic="Public finance", adj="NSA", note=Q110)
for _id, _name, _hnb, _item in (("gov_revenue", "Government revenue", "Total revenue (1.1+1.2)", "TR"), ("gov_expenditure", "Government expenditure", "Total expenditure (2.1+2.2)", "TE"),
                                ("gov_balance_eur", "Government balance, amount", "Net lending (+) / borrowing (–) (1–2)", "B9"), ("gov_interest_eur", "Government interest payments, amount", "2.1.2 Interest", "D41PAY")):
    add(f"hr.{_id}", _name, refs=[f"hnb:I1/{_hnb}", f"eurostat:gov_10q_ggnfa?unit=MIO_EUR&s_adj=NSA&sector=S13&na_item={_item}&geo=HR"], **_budget)
_debt = dict(unit="EUR mn", freq="1m", agg="last", topic="Public finance", note="Published about 100 days after the end of the month.")
add("hr.gov_debt_eur", "Government gross debt, amount", refs="hnb:I3/Total general government debt (1+2)", **_debt)
add("hr.gov_debt_eur.external", "Government gross debt, held by creditors abroad", refs="hnb:I3/External debt of general government", **_debt)
_rs = dict(unit="RSD mn", freq="1m", agg="sum", topic="Public finance", adj="NSA")
add("rs.gov_revenue", "Government revenue", refs="nbs:SBFS01/Consolidated Public Revenues", **_rs)
add("rs.gov_expenditure", "Government expenditure", refs="nbs:SBFS01/Consolidated Public Expenditures", **_rs)
add("rs.gov_balance_rsd", "Government balance, amount", refs="nbs:SBFS01/General Government Fiscal Balance", **_rs)
_xk += "Government accounts/Quarterly government accounts/"
add("xk.gov_revenue", "Government revenue", refs=_xk + "kga01.px?Variables=12&Year=*&Period=*", **{**_budget, "note": ""})
add("xk.gov_expenditure", "Government expenditure", refs=_xk + "kga02.px?ESA2010 përshkrimi=10&tremujoret=*", **{**_budget, "note": ""})
for _g in EU.split():
    for _id, _name, _column in (("paid", "EU funds 2021-2027 paid so far", "total_net_payments"), ("planned", "EU funds 2021-2027 planned", "actual_plan_eu_amt_latest_adop")):
        add(f"{_g.lower()}.eu_funds.{_id}", _name, "EUR", "1y", "last", "Public finance", f"cohesion:pbbz-hmfu/{_column}/{eurostat(_g)}", note="Cohesion policy funds, sum since 2021. The present year is not complete.")

# ---------------------------------------------------------------- households and companies
_sector = dict(freq="1q", agg="avg", topic="Economic activity", adj="SA", note=Q110)
many("{}.saving_rate", "Saving rate of households, share of disposable income", "%", data="nasq_10_ki?s_adj=SCA&na_item=SRG_S14_S15&sector=S14_S15", geos="IT AT HU GR", **_sector)
many("{}.real_income", "Real disposable income of households, per person", "index 2010=100", data="nasq_10_ki?s_adj=SCA&na_item=B6G_R_HAB_2010&sector=S14_S15", geos="IT AT HU GR", **_sector)
many("{}.profit_share", "Profit share of companies, share of value added", "%", data="nasq_10_ki?s_adj=SCA&na_item=B2G_B3G_RAT_S11&sector=S11", geos="IT", **_sector)

# ---------------------------------------------------------------- money, credit and banks
_stock = dict(freq="1m", agg="last", topic="Credit")
_amount = {**_stock, "unit": "EUR mn"}
_new = {**_stock, "unit": "%"}
add("hr.m3", "Money supply M3", refs="hnb:A1/M3", **_amount, note="From 2023: the part of Croatia in the M3 of the euro area.")
add("hr.loans_hh", "Bank loans to households", refs=["hnb:D1/Claims on households", "ecb:BSI/M.HR.N.A.A20.A.1.U6.2250.Z01.E"], **_amount)
add("hr.loans_firms", "Bank loans to companies", refs="ecb:BSI/M.HR.N.A.A20.A.1.U6.2240.Z01.E", **_amount)
add("hr.loans_hh.house", "House loans", refs="hnb:D5c/Housing loans", **_amount)
add("hr.loans_hh.cash", "Cash loans for general purposes", refs="hnb:D5c/General-purpose cash loans", **_amount)
add("hr.deposits_hh", "Bank deposits of households", refs="ecb:BSI/M.HR.N.A.L20.A.1.U6.2250.Z01.E", **_amount)
add("hr.deposits_firms", "Bank deposits of companies", refs="ecb:BSI/M.HR.N.A.L20.A.1.U6.2240.Z01.E", **_amount)
for _id, _name, _table in (("firms", "Bank loans to companies", "SBMS42"), ("hh", "Bank loans to households", "SBMS43")):
    add(f"rs.loans_{_id}", _name, refs=f"nbs:{_table}/TOTAL", **_stock, unit="RSD mn")
for _id, _name, _bank in (("firms", "Bank loans to companies", "Korporatat tjera jofinananciare"), ("hh", "Bank loans to households", "Ekonomitë familjare")):
    add(f"xk.loans_{_id}", _name, refs=f"cbk:corporations/Kredië > {_bank}", **_amount)
for _id, _name, _bank in (("firms", "Bank loans to private companies", "Private non-financial corporations"), ("hh", "Bank loans to households", "Households + Non-profit institutions serving households")):
    add(f"al.loans_{_id}", _name, refs=f"bankofalbania:722/1/{_bank}", **_stock, unit="ALL mn")
_IMF = " The IMF gets the data about 4 months after the end of the month."
for _g, _iso, _cur in (("ba", "BIH", "BAM"), ("mk", "MKD", "MKD")):
    add(f"{_g}.loans_private", "Bank credit to the private sector", refs=f"imf:IMF.STA,MFS_DC/{_iso}.DCORP_A_ACO_PS.XDC.M", **_stock, unit=_cur, note="Companies and households together." + _IMF * (_g == "mk"))
for _g, _iso in (("ba", "BIH"), ("me", "MNE"), ("mk", "MKD")):
    add(f"{_g}.loan_rate", "Interest rate of bank loans", refs=f"imf:IMF.STA,MFS_IR/{_iso}.MFS162_RT_PT_A_PT.M", **_new, note="Companies and households together." + _IMF * (_g == "me"))
    add(f"{_g}.deposit_rate", "Interest rate of bank deposits", refs=f"imf:IMF.STA,MFS_IR/{_iso}.MFS135_RT_PT_A_PT.M", **_new, note="Companies and households together." + _IMF * (_g == "me"))
_COST = "Cost of borrowing as defined by the ECB: new loans of all maturities, in euro."
for _g in EU.split():
    _cur = {"HU": "HUF", "RO": "RON"}.get(_g)
    _what = "A20.A.I.U6" if _cur else "A20T.A.I.U2"
    add(f"{_g.lower()}.loans_firms_yoy", "Bank loans to companies, yearly change", refs=f"ecb:BSI/M.{_g}.N.A.{_what}.2240.Z01.A", **_new, adj="NSA")
    add(f"{_g.lower()}.loans_hh_yoy", "Bank loans to households, yearly change", refs=f"ecb:BSI/M.{_g}.N.A.{_what}.2250.Z01.A", **_new, adj="NSA")
    _homes, _firms, _note = ("A2C.A.R.A.2250." + _cur, "A2A.A.R.A.2240." + _cur, f"New loans in {_cur}.") if _cur else ("A2C.AM.R.A.2250.EUR", "A2I.AM.R.A.2240.EUR", _COST)
    add(f"{_g.lower()}.loan_rate_house", "Interest rate of new house loans", refs=["hnb:G2/Housing loans"] * (_g == "HR") + [f"ecb:MIR/M.{_g}.B.{_homes}.N"], **_new, note=_note)
    add(f"{_g.lower()}.loan_rate_firms", "Interest rate of new loans to companies", refs=f"ecb:MIR/M.{_g}.B.{_firms}.N", **_new, note=_note)
    if not _cur:
        add(f"{_g.lower()}.deposit_rate", "Interest rate of new time deposits of households", refs=["hnb:G1/Households > Time deposits"] * (_g == "HR") + [f"ecb:MIR/M.{_g}.B.L22.A.R.A.2250.EUR.N"], **_new)
for _id, _name, _key in (
        ("deposit_rate.overnight", "Interest rate of overnight deposits of households", "G1/Households > Overnight deposits"),
        ("deposit_rate.firms", "Interest rate of new time deposits of companies", "G1/Non-financial corporations > Time deposits"),
        ("loan_rate_cash", "Interest rate of new cash loans for general purposes", "G2/O/w: General-purpose cash loans"),
        ("loan_rate_firms.large", "Interest rate of new loans to companies above EUR 1 million", "G3/Loans over EUR 1 million"),
        ("loan_rate_firms.small", "Interest rate of new loans to companies up to EUR 0.25 million", "G3/Loans up to EUR 0.25 million")):
    add(f"hr.{_id}", _name, refs=f"hnb:{_key}", **_new)
add("hr.new_loans.house", "New house loans in the month", refs="hnb:G2/Volumes of new business > Housing loans", **{**_amount, "agg": "sum"})
add("hr.new_loans.cash", "New cash loans in the month", refs="hnb:G2/Volumes of new business > O/w: General-purpose cash loans", **{**_amount, "agg": "sum"})
add("rs.loan_rate_house", "Interest rate of new house loans", refs="nbs:SBMS_ks_3/Housing loans > Total (", **_new, note="New loans in RSD and in RSD linked to the euro.")
add("rs.loan_rate_cash", "Interest rate of new cash loans", refs="nbs:SBMS_ks_3/Cash loans > Total RSD", **_new, note="New loans in RSD.")
add("rs.loan_rate_firms", "Interest rate of new loans to companies", refs="nbs:SBMS_ks_4/Total > Total RSD", **_new, note="New loans in RSD.")
add("rs.loan_rate_firms.eur", "Interest rate of new loans to companies, linked to the euro", refs="nbs:SBMS_ks_4/Total > EUR-indexed and EUR", **_new, note="New loans in EUR and in RSD linked to the euro.")
for _id, _name, _label in (("npl", "Bad loans, share of all loans", "Share of non-performing loans in total loans (NPL ratio)"), ("roe", "Return on equity of banks", "Return on equity (ROE)"),
                           ("capital", "Total capital ratio of banks", "Total capital ratio"), ("lcr", "Liquidity coverage ratio of banks", "Liquidity coverage ratio (LCR)")):
    add(f"hr.banks.{_id}", _name, "%", "1q", "last", "Credit", f"hnb:SV2/{_label}")
for _id, _name, _label in (("pension", "Net assets of mandatory pension funds", "mirovinski-fondovi/c-03/Ukupno obvezni mirovinski fondovi"), ("investment", "Net assets of UCITS investment funds", "investicijski-fondovi/b-02/UCITS fondovi")):
    add(f"hr.funds.{_id}", _name, refs=f"hanfa:{_label}", **_stock, unit="EUR thousand")

# ---------------------------------------------------------------- electricity
for _id, _name, _label in (("production", "Electricity production", "Total gross production"), ("hydro", "Electricity from water", "Hydro power plants"), ("wind", "Electricity from wind", "Wind power plants"),
                           ("solar", "Electricity from the sun", "Solar power plants"), ("fossil", "Electricity from fossil fuels", "Thermal power plants and CHP on fossil fuels"),
                           ("imports", "Electricity imports", "Import"), ("exports", "Electricity exports", "Export"), ("use", "Electricity available for the domestic market", "Available for inland market")):
    add(f"hr.power.{_id}", _name, "GWh", "1m", "sum", "Energy", f"dzs:electricity/{_label}", "NSA")
