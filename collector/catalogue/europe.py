"""The euro area (EA), the EU and 19 members: prices, wages, activity, surveys, trade, public finance, money and credit.

IT AT HU RO BG GR SI HR are in another module. Most families come from Eurostat, with a second source where one exists.
"""
from ..geo import GEO, eurostat
from ..model import F, S

EURO = "DE FR ES NL BE PT IE FI LU SK EE LV LT MT CY".split()
CURRENCY = {"CZ": "CZK", "PL": "PLN", "DK": "DKK", "SE": "SEK"}
MEMBERS = [*EURO, *CURRENCY]
ALL = ["EA", "EU", *MEMBERS]
MAIN = "EA EU DE FR ES NL BE PL SE".split()
LARGE = "EA DE FR ES NL PL".split()
DEEP = "EA DE FR ES".split()                 # areas for the finer questions

SERIES = []


def many(id, name, unit, freq, agg, topic, data, geos=ALL, skip="", ea="EA21", second=lambda g: None, note="", late={}, **kw):
    """One Eurostat table row for many areas. {} in the ID is the area. late has the notes of areas that publish later than the others.
    ea is the code of the euro area. EA21 is the present group for the full history. EA is the group at each time: levels jump when
    a country joins (Bulgaria in 2026), so use it only for price indices, which are chain-linked."""
    for g in geos:
        if g not in skip.split():
            refs = [f"eurostat:{data}&geo={ea if g == 'EA' else eurostat(g)}", second(g)]
            SERIES.append(S(id.format(g.lower()), name, unit, freq, agg, topic, g, [r for r in refs if r], note=late.get(g, note), **kw))


def ecb(key, areas=(), **codes):
    """The mirror at the ECB. {} in the key is the area: its own code, or the one given here."""
    return lambda g: f"ecb:{key.format(codes.get(g, g))}" if g in codes or g in areas else None


def survey(column):
    """The European Commission publishes its surveys itself; Eurostat copies them."""
    return lambda g: f"ecfin:main_indicators_sa_nace2/MONTHLY/{g}.{column}"


# ---------------------------------------------------------------- prices
HICP = "prc_hicp_minr?unit=I25&coicop18="
NATIONAL = {"DE": "bundesbank:BBDP1/M.DE.N.HVPI.C.A00000.I.A", "FR": "insee:011812231", "BE": "nbb:DF_HICP_2025/M.BE.000000.2025.HCP.INDICES",
            "IE": "dbnomics:CSO/CPM23/CPM23C01.CP00", "SE": "scb:TAB6594/000007ZZ"}
_price = dict(unit="index 2025=100", freq="1m", agg="avg", topic="Inflation", ea="EA", adj="NSA")
many("{}.cpi", "Consumer prices, HICP", data=HICP + "TOTAL", **_price,
     second=lambda g: NATIONAL.get(g) or ecb("HICP/M.{}.N.000000.4D0.INX", MEMBERS, EA="U2")(g))
for _id, _name, _code, _item, _geos in (
        ("core", "HICP without energy, food, alcohol and tobacco", "TOT_X_NRG_FOOD", "XEF000", ALL),
        ("services", "HICP services", "SERV", "SERV00", ALL),
        ("goods", "HICP industrial goods without energy", "IGD_NNRG", "IGXE00", MAIN),
        ("food", "HICP food, alcohol and tobacco", "FOOD", "FOOD00", ALL),
        ("energy", "HICP energy", "NRG", "NRGY00", ALL)):
    many("{}.cpi." + _id, _name, data=HICP + _code, geos=_geos, **_price, second=ecb("HICP/M.{}.N." + _item + ".4D0.INX", EA="U2"))

_ppi = dict(unit="index 2021=100", freq="1m", agg="avg", topic="Inflation", adj="NSA")
many("{}.ppi", "Producer prices of industry, domestic market", data="sts_inppd_m?unit=I21&s_adj=NSA&nace_r2=B-E36", **_ppi)
for _id, _name, _code in (("core", "Producer prices of industry without energy", "B_C_X_MIG_NRG"), ("intermediate", "Producer prices, intermediate goods", "MIG_ING"),
                          ("consumer", "Producer prices, non-durable consumer goods", "MIG_NDCOG"), ("energy", "Producer prices, energy", "MIG_NRG")):
    many("{}.ppi." + _id, _name, data="sts_inppd_m?unit=I21&s_adj=NSA&nace_r2=" + _code, geos=["EA", "DE"], **_ppi)
many("{}.import_prices", "Import prices of industrial products", data="sts_inpi_m?s_adj=NSA&unit=I21&cpa2_1=CPA_B-D&indic_bt=PRC_IMP",
     geos=DEEP, **_ppi)
many("{}.ppi.services", "Producer prices of services", "index 2021=100", "1q", "avg", "Inflation",
     "sts_sepp_q?s_adj=NSA&unit=I21&nace_r2=H-N_X_K&indic_bt=PRC_PRR", DEEP, adj="NSA",
     note="The total for the euro area comes one quarter later than the countries.")
many("{}.gdp_deflator", "GDP deflator", "index 2020=100", "1q", "avg", "Inflation", "namq_10_gdp?unit=PD20_EUR&s_adj=SCA&na_item=B1GQ", DEEP, adj="SA")

# Prices of the euro area as the ECB looks at them: momentum, contributions, underlying measures
for _id, _name, _item in (("cpi.sa", "Consumer prices, HICP", "000000"), ("cpi.core.sa", "HICP without energy, food, alcohol and tobacco", "XEF000"),
                          ("cpi.services.sa", "HICP services", "SERV00"), ("cpi.goods.sa", "HICP industrial goods without energy", "IGXE00")):
    SERIES.append(S(f"ea.{_id}", _name, "index 2025=100", "1m", "avg", "Inflation", "EA", f"ecb:HICP/M.U2.Y.{_item}.4F0.INX", "SA", "Seasonally adjusted by the ECB."))
for _id, _name, _item in (("services", "services", "SERV00"), ("goods", "industrial goods without energy", "IGXE00"),
                          ("food", "food, alcohol and tobacco", "FOOD00"), ("energy", "energy", "NRGY00")):
    SERIES.append(S(f"ea.cpi_contrib.{_id}", f"Part of HICP inflation from {_name}", "percentage points", "1m", "avg", "Inflation", "EA",
                    f"ecb:HICP/M.U2.N.{_item}.4F0.CTG", "NSA", "The four parts add up to the yearly change of the HICP."))
for _id, _name, _key in (("supercore", "Supercore inflation, core items that react to the output gap", "SPRXEF.4F0.ANR"), ("trimmed", "Trimmed mean inflation, 30 % removed", "TRIM30.4F0.ANR"),
                         ("median", "Weighted median inflation", "WGTMED.4F0.ANR"), ("pcci", "Persistent and common component of inflation, 3 months, annual rate", "PCCI00.4F0.3MM"),
                         ("pcci_x_energy", "Persistent and common component of inflation without energy, 3 months, annual rate", "PCCIXE.4F0.3MM")):
    SERIES.append(S(f"ea.cpi_yoy.{_id}", _name, "%", "1m", "avg", "Inflation", "EA", f"ecb:HICP/M.U2.N.{_key}", "NSA", "Underlying inflation, calculated by the ECB."))
NATIONAL_CPI = "AT BE BG CZ DE DK ES FI FR GR IT MK NL PL PT SE SI SK".split()
for _g in NATIONAL_CPI:
    SERIES.append(S(f"{_g.lower()}.cpi_national", "Consumer prices, national index", "index 2010=100", "1m", "avg", "Inflation",
                    _g, f"bis:WS_LONG_CPI/M.{_g}.628", "NSA", "The central bank targets this index." if _g in ("CZ", "PL") else ""))
SERIES += [
    S("se.cpif", "Consumer prices with fixed interest rate, CPIF", "index 2020=100", "1m", "avg", "Inflation", "SE", "scb:TAB6590/000007ZN", "NSA", "Target of the Riksbank."),
    S("se.cpif.core", "CPIF without energy", "index 2020=100", "1m", "avg", "Inflation", "SE", "scb:TAB6593/000007ZW", "NSA"),
]

# ---------------------------------------------------------------- wages and labour cost
_quarter = dict(unit="index 2020=100", freq="1q", agg="avg", topic="Inflation", adj="SA")
many("{}.wages", "Hourly wages, labour cost index", data="lc_lci_r2_q?s_adj=SCA&unit=I20&nace_r2=B-S&lcstruct=D11", skip="BE", **_quarter)
many("{}.labour_cost", "Hourly labour cost, labour cost index", data="lc_lci_r2_q?s_adj=SCA&unit=I20&nace_r2=B-S&lcstruct=D1_D4_MD5", geos=DEEP, **_quarter)
many("{}.ulc", "Unit labour cost", data="namq_10_lp_ulc?unit=I20&s_adj=SCA&na_item=NULC_PER", geos=LARGE, late={"NL": "One quarter later than the other countries."}, **_quarter)
many("{}.productivity", "Real GDP per person employed", data="namq_10_lp_ulc?unit=I20&s_adj=SCA&na_item=RLPR_PER", geos=LARGE, **{**_quarter, "topic": "Economic activity"})
SERIES += [
    S("ea.wages.per_employee", "Compensation per employee", "index 2020=100", "1q", "avg", "Inflation", "EA", "ecb:MNA/Q.Y.I10.W2.S1.S1._Z.COM_PS._Z._T._Z.IX.V.N", "SA"),
    S("be.wages.per_employee", "Compensation per employee", "index 2020=100", "1q", "avg", "Inflation", "BE", "ecb:MNA/Q.Y.BE.W2.S1.S1._Z.COM_PS._Z._T._Z.IX.V.N", "SA",
      "Belgium has no labour cost index after 2025-Q2."),
    S("ea.wages_yoy.negotiated", "Negotiated wages, yearly change", "%", "1m", "avg", "Inflation", "EA", "ecb:INW/M.U2.N.INWR.000000.4F0.GY.IX", "NSA"),
    S("ea.wage_tracker", "ECB wage tracker, negotiated wages with smoothed one-off payments, yearly change", "%", "1m", "avg", "Inflation", "EA",
      "ecb:EWT/M.U2.N.WT.INWS._T.4F0.GY", "NSA", "The values after today come only from agreements that are already signed. The ECB does not call them a forecast."),
    S("ea.wage_tracker.regular", "ECB wage tracker without one-off payments, yearly change", "%", "1m", "avg", "Inflation", "EA",
      "ecb:EWT/M.U2.N.WT.INWX._T.4F0.GY", "NSA", "The values after today come only from agreements that are already signed. The ECB does not call them a forecast."),
]
for _g in "EA DE FR ES NL IE".split():
    SERIES.append(S(f"{_g.lower()}.wages_yoy.posted", "Wages in job advertisements, yearly change", "fraction (0.01 = 1 %)", "1m", "avg", "Inflation", _g,
                    f"indeed:wages/{_g}", "NSA", "Indeed wage tracker, mean of 3 months. The publisher gives a fraction."))
FORECASTS = [F(f"{_s}.ecb", _s, "level", "1m", "official", "ECB wage tracker, agreements already signed", next(s.refs[0] for s in SERIES if s.id == _s)) for _s in ("ea.wage_tracker", "ea.wage_tracker.regular")]

# ---------------------------------------------------------------- GDP
_gdp = dict(unit="EUR mn, prices of 2020", freq="1q", agg="sum", topic="Economic activity", adj="SA")
many("{}.gdp", "Real GDP", data="namq_10_gdp?unit=CLV20_MEUR&s_adj=SCA&na_item=B1GQ", **_gdp,
     second=ecb("MNA/Q.Y.{}.W2.S1.S1.B.B1GQ._Z._Z._Z.EUR.LR.N", MEMBERS, EA="I10"))
for _id, _name, _item in (("consumption", "Real consumption of households", "P31_S14_S15"), ("government", "Real consumption of government", "P3_S13"),
                          ("investment", "Real fixed investment", "P51G"), ("exports", "Real exports of goods and services", "P6"), ("imports", "Real imports of goods and services", "P7")):
    many("{}.gdp." + _id, _name, data="namq_10_gdp?unit=CLV20_MEUR&s_adj=SCA&na_item=" + _item, geos=LARGE, **_gdp)
for _id, _name, _item in (("consumption", "consumption of households", "P31_S14_S15"), ("government", "consumption of government", "P3_S13"), ("investment", "fixed investment", "P51G"),
                          ("stocks", "changes in stocks", "P52_P53"), ("exports", "exports", "P6"), ("imports", "imports", "P7")):
    many("{}.gdp_contrib." + _id, f"Part of quarterly GDP growth from {_name}", "percentage points", "1q", "avg", "Economic activity",
         "namq_10_gdp?unit=CON_PPCH_PRE&s_adj=SCA&na_item=" + _item, ["EA", "DE", "FR"], adj="SA")
SERIES += [
    S("ie.mdd", "Modified final domestic demand, real", "EUR mn, constant prices", "1q", "sum", "Economic activity", "IE", "cso:NAQ05/NAQ05S02/0155", "SA",
      "Better than GDP for Ireland: it leaves out the operations of multinational companies."),
    S("now.de.activity", "Weekly activity index, growth of 13 weeks against the 13 weeks before", "%", "1w", "last", "Economic activity", "DE",
      "bundesbank:BBDE1/W.DE.Y.WAI.A2N400000.A.N.R00.A", "SA"),
]

# ---------------------------------------------------------------- output, sales, orders
_volume = dict(unit="index 2021=100", freq="1m", agg="avg", topic="Economic activity", adj="SA")
many("{}.ip", "Industrial production", data="sts_inpr_m?unit=I21&s_adj=SCA&nace_r2=B-D", **_volume,
     second={"DE": "bundesbank:BBDE1/M.DE.Y.BAA1.A2P100000.G.C.I21.A", "FR": "insee:010768257"}.get)
for _id, _name, _code in (("chemicals", "chemicals", "C20"), ("pharma", "medicines", "C21"), ("metals", "basic metals", "C24"), ("electronics", "computers and electronics", "C26"),
                          ("machinery", "machinery", "C28"), ("cars", "motor vehicles", "C29")):
    many("{}.ip." + _id, f"Production of {_name}", data="sts_inpr_m?unit=I21&s_adj=SCA&nace_r2=" + _code, geos=["EA", "DE"], **_volume)
_SPAIN = "The monthly index of Spain has a break in 2025-01 (+31 % in one month)"
many("{}.construction", "Construction output", data="sts_copr_m?unit=I21&s_adj=SCA&nace_r2=F", geos="EA EU DE FR NL BE PT FI LU SK CZ PL DK SE".split(), **_volume,
     late=dict.fromkeys(("EA", "EU"), _SPAIN + ", so the growth of the total in 2025 is too high."))
many("{}.construction", "Real value added of construction", "EUR mn, prices of 2020", "1q", "sum", "Economic activity", "namq_10_a10?unit=CLV20_MEUR&s_adj=SCA&nace_r2=F&na_item=B1G", ["ES", "IE"], adj="SA",
     late={"ES": "From the national accounts. " + _SPAIN + ", so it is not used.", "IE": "From the national accounts. The index of Ireland stopped in 2020."})
many("{}.construction", "Construction output", data="sts_copr_q?indic_bt=PRD&nace_r2=F&s_adj=SCA&unit=I21", geos="EE LV LT MT CY".split(), late={"CY": "Published about 6 months after the end of the quarter."}, **{**_volume, "freq": "1q"})
many("{}.retail", "Retail sales volume, without motor vehicles", data="sts_trtu_m?unit=I21&s_adj=SCA&nace_r2=G47&indic_bt=VOL_SLS", **_volume)
many("{}.services", "Services output", data="sts_sepr_m?unit=I21&s_adj=SCA&nace_r2=G-N_X_K", geos=LARGE, **_volume,
     note="Published about 90 days after the end of the month.")
many("{}.permits", "Building permits, number of dwellings", data="sts_cobp_m?indic_bt=BPRM_DW&cpa2_1=CPA_F41001_X_410014&s_adj=SCA&unit=I21",
     geos="EA EU DE FR NL BE PT FI SE".split(), **_volume, note="The totals for the euro area and the EU come about 110 days after the end of the month.",
     late={"NL": "The peak of June 2026 is also in the data of Statistics Netherlands."})
SERIES.append(S("es.permits", "Building permits, number of dwellings", "dwellings", "1m", "sum", "Economic activity", "ES", "bde:be2308/D_1KB52212", "NSA",
                "New buildings with a certificate of the architects, from the ministry. From 2021 to 2025 they rose by 28 %, but the index of Eurostat for Spain by 183 %, so it is not used. "
                "Published up to 90 days after the end of the month."))
many("{}.bankruptcies", "Bankruptcies", data="sts_rb_q?indic_bt=BKRT&nace_r2=B-S_X_O_S94&s_adj=SCA&unit=I21", skip="IE", **{**_volume, "freq": "1q"})
many("{}.registrations", "New business registrations", data="sts_rb_q?indic_bt=REG&nace_r2=B-S_X_O_S94&s_adj=SCA&unit=I21", geos=DEEP, **{**_volume, "freq": "1q"})
for _id, _name, _key in (("orders", "Industrial orders", "AEA1"), ("orders.domestic", "Industrial orders from Germany", "AEB1"),
                         ("orders.foreign", "Industrial orders from abroad", "AEB5"), ("orders.core", "Industrial orders without large orders", "AEM1")):
    SERIES.append(S(f"de.{_id}", _name, geo="DE", refs=f"bundesbank:BBDE1/M.DE.Y.{_key}.A2P300000.F.C.I21.A", **_volume))
SERIES += [
    S("de.ip.energy_intensive", "Production of energy-intensive industries", geo="DE", refs="dbnomics:DESTATIS/42153BM001/X13JDKSB.WZ08-B-10.DG.PRO101", **_volume),
    S("de.truck_toll", "Truck traffic on motorways, toll index", geo="DE", refs="destatis:lkw-maut-fahrleistungsindex/1", **{**_volume, "freq": "1d"}),
    S("de.insolvencies", "Companies in insolvency proceedings", "companies", "1m", "sum", "Economic activity", "DE", "dbnomics:DESTATIS/52411BM001/DG.ISV006", "NSA",
      "Published about 80 days after the end of the month."),
]
_CARS = "OECD.SDD.STES,DSD_STES@DF_INDSERV/{}.M.TOCAPA.VEH.G45.N._Z._Z.N"
for _g in ["EU", *(g for g in MEMBERS if g not in ("MT", "CY"))]:
    SERIES.append(S(f"{_g.lower()}.car_registrations", "New passenger cars registered", "cars", "1m", "sum", "Economic activity", _g,
                    "oecd:" + _CARS.format(GEO[_g].iso3 or _g), "NSA"))
many("{}.flights", "Commercial flights", "flights", "1m", "sum", "Economic activity", "avia_tf_cm?schedule=TOTAL&unit=NR", "EU DE FR ES NL PL".split(), adj="NSA")
many("{}.tourist_nights", "Nights in tourist accommodation", "nights", "1m", "sum", "Economic activity", "tour_occ_nim?c_resid=TOTAL&unit=NR&nace_r2=I551-I553",
     "EU DE FR ES PT CY MT".split(), adj="NSA", note="Published about 90 days after the end of the month.")
many("{}.energy_intensity", "Energy use for each unit of GDP", "kg of oil equivalent per EUR 1000, prices of 2015", "1y", "last", "Energy", "nrg_ind_ei?nrg_bal=EI_GDP_CLV15&unit=KGOE_TEUR", ALL[1:])

# ---------------------------------------------------------------- labour market and housing
_rate = dict(unit="%", agg="avg", topic="Economic activity")
many("{}.unemp", "Unemployment rate", freq="1m", data="une_rt_m?s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T", adj="SA", **_rate,
     second=ecb("LFSI/M.{}.S.UNEHRT.TOTAL0.15_74.T", MEMBERS, EA="I10"), late={"MT": "One month later than the other countries."})
many("{}.unemp.youth", "Unemployment rate, younger than 25 years", freq="1m", data="une_rt_m?s_adj=SA&age=Y_LT25&unit=PC_ACT&sex=T", adj="SA", geos=MAIN, late={"BE": "The months of a quarter come together, after the quarter."}, **_rate)
for _adj, _geos in (("SCA", "EA EU DE ES NL BE IE FI LU SK DK SE EE LV LT CY"), ("SA", "FR PT CZ PL MT")):
    many("{}.employment", "Employment", "thousand persons", "1q", "avg", "Economic activity", f"namq_10_pe?unit=THS_PER&na_item=EMP_DC&s_adj={_adj}", _geos.split(), adj="SA")
for _adj, _geos in (("SA", "EA EU DE FR ES BE IE FI LU SK PL SE MT CY"), ("NSA", "NL CZ EE LV LT DK PT")):
    many("{}.vacancy_rate", "Vacant jobs as a share of all jobs", freq="1q", data=f"jvs_q_r21?nace_r2_1=B-T&sizeclas=TOTAL&indic_em=JVR&s_adj={_adj}", geos=_geos.split(), adj=_adj, **_rate,
         late={"BE": "One quarter later than the other countries.", "PT": "Two quarters later than the other countries.",
               "CZ": "Break in 2025-Q1: from 3.2 to 1.9 in one quarter."})
_BA = "bundesbank:BBDL1/M.DE.Y."
SERIES += [
    S("de.unemp.registered", "Registered unemployed persons", "thousand persons", "1m", "avg", "Economic activity", "DE", _BA + "UNE.UBA000.A0000.A01.D00.0.ABA.A", "SA"),
    S("de.unemp.registered_rate", "Registered unemployment rate", "%", "1m", "avg", "Economic activity", "DE", _BA + "UNE.UBA000.A0000.A01.D00.0.R00.A", "SA"),
    S("de.vacancies", "Vacant jobs at the employment agency", "thousand", "1m", "avg", "Economic activity", "DE", _BA + "VAC.VBA000.A0000.A00.D00.0.ABA.A", "SA"),
]
for _g in "EA DE FR ES NL IE".split():
    SERIES.append(S(f"{_g.lower()}.job_postings", "Job advertisements on Indeed", "index 2020-02-01=100", "1d", "avg", "Economic activity", _g, f"indeed:postings/{_g}", "SA",
                    "The publisher renews the file only once or twice in a month."))
many("{}.hpi", "House prices", "index 2025=100", "1q", "avg", "Economic activity", "prc_hpi_q?purchase=TOTAL&unit=I25_Q", ea="EA", adj="NSA",
     second=ecb("RESR/Q.{}._T.N._TR.TVAL.4D0.TB.N.IX", MEMBERS, EA="U2"), note="Published about 100 days after the end of the quarter.")

# ---------------------------------------------------------------- surveys
_bal = dict(unit="%", agg="avg", topic="Economic activity", adj="SA")
_month, _qtr = {**_bal, "freq": "1m"}, {**_bal, "freq": "1q"}
_STOP = "MT"                          # no industry and services survey in Malta after 2026-04
many("{}.esi", "Economic sentiment", data="ei_bssi_m_r2?s_adj=SA&indic=BS-ESI-I", skip=_STOP, second=survey("ESI"), **{**_month, "unit": "index, average=100"})
many("{}.cci", "Consumer confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-CSMCI-BAL", second=survey("CONS"), **_month)
many("{}.bci", "Industrial confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-ICI-BAL", skip=_STOP, second=survey("INDU"), **_month)
many("{}.bci.services", "Services confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-SCI-BAL", geos=MAIN, second=survey("SERV"), **_month)
many("{}.bci.retail", "Retail confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-RCI-BAL", geos=MAIN, second=survey("RETA"), **_month)
many("{}.bci.construction", "Construction confidence, balance of answers", data="ei_bssi_m_r2?s_adj=SA&indic=BS-CCI-BAL", geos=MAIN, second=survey("BUIL"), **_month)
many("exp.{}.employment", "Employment expectations of companies", data="ei_bsee_m_r2?s_adj=SA&unit=INX&indic=BS-EEI-I", geos=MAIN, second=survey("EEI"), **{**_month, "unit": "index, average=100"})
many("{}.orders_balance", "Order books of industry, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-IOB", geos=DEEP, **_month)
many("{}.stocks_balance", "Stocks of finished products, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-ISFP", geos=DEEP, **_month)
many("exp.{}.production", "Production expectations of industry, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-IPE", geos=DEEP, **_month)
_prices = {**_month, "topic": "Inflation"}
many("exp.{}.prices", "Consumers: prices in the next 12 months, balance of answers", data="ei_bsco_m?s_adj=SA&unit=BAL&indic=BS-PT-NY", geos=MAIN, **_prices)
many("exp.{}.selling_prices", "Industry: selling prices in the next 3 months, balance of answers", data="ei_bsin_m_r2?s_adj=SA&unit=BAL&indic=BS-ISPE", geos=DEEP, **_prices)
many("exp.{}.selling_prices.services", "Services: selling prices in the next 3 months, balance of answers", data="ei_bsse_m_r2?s_adj=SA&unit=BAL&indic=BS-PE3M", geos=DEEP, **_prices)
many("exp.{}.selling_prices.retail", "Retail: selling prices in the next 3 months, balance of answers", data="ei_bsrt_m_r2?s_adj=SA&unit=BAL&indic=BS-RPE", geos=["EA"], **_prices)
many("exp.{}.selling_prices.construction", "Construction: selling prices in the next 3 months, balance of answers", data="ei_bsbu_m_r2?s_adj=SA&indic=BS-CPE-BAL", geos=["EA"], **_prices)
many("exp.{}.unemployment", "Consumers: unemployment in the next 12 months, balance of answers", data="ei_bsco_m?s_adj=SA&unit=BAL&indic=BS-UE-NY", geos=DEEP, **_month)
for _id, _name, _code in (("finances", "own financial situation", "BS-FS-NY"), ("economy", "general economic situation", "BS-GES-NY"),
                          ("purchases", "major purchases", "BS-MP-NY"), ("savings", "savings", "BS-SV-NY")):
    many("exp.{}." + _id, f"Consumers: {_name} in the next 12 months, balance of answers", data="ei_bsco_m?s_adj=SA&unit=BAL&indic=" + _code, geos=["EA"], **_month)
many("{}.labour_hoarding", "Companies that keep staff although output falls", data="ei_bslh_m_r2?s_adj=SA&unit=INX&indic=BS-LHI-I", geos=DEEP, **_month)
many("{}.capacity_use", "Capacity utilisation of industry", data="ei_bsin_q_r2?s_adj=SA&indic=BS-ICU-PC", geos=DEEP, **_qtr)
many("{}.demand_shortage", "Industry limited by weak demand, share of companies", data="ei_bsin_q_r2?s_adj=SA&indic=BS-FLP2-PC", geos=DEEP, **_qtr)
many("{}.labour_shortage", "Industry limited by lack of staff, share of companies", data="ei_bsin_q_r2?s_adj=SA&indic=BS-FLP3-PC", geos=DEEP, **_qtr)
many("{}.labour_shortage.services", "Services limited by lack of staff, share of companies", data="ei_bsse_q_r2?s_adj=SA&unit=BAL&indic=BS-FLB3-PC", geos=DEEP, **_qtr)
for _g in DEEP:
    SERIES.append(S(f"{_g.lower()}.uncertainty", "Economic uncertainty of companies and consumers, balance of answers", geo=_g, refs=f"ecfin:uncertainty_total_nsa_nace2/AGGREGATE/{_g}.UNC", **{**_month, "adj": "NSA"}))
_national = dict(unit="index, average=100", freq="1m", agg="avg", topic="Economic activity", adj="SA")
SERIES += [
    S("fr.bci.insee", "Business climate, INSEE", geo="FR", refs="insee:001565530", **_national),
    S("fr.employment_climate", "Employment climate, INSEE", geo="FR", refs="insee:001796629", **_national),
    S("fr.cci.insee", "Consumer confidence, INSEE", geo="FR", refs="insee:001587668", **_national),
    S("be.bci.nbb", "Business barometer of the National Bank, balance of answers", geo="BE", refs="nbb:DF_BUSSURVM/M.SYNC.BE.A999.S", **_month),
]

# ---------------------------------------------------------------- consumer expectations survey of the ECB
_CES = "ecb:CES/M.Z18.ALL.T.{}.NUM_VAR.{}"
for _id, _name, _code, _stat, _topic in (
        ("infl_1y", "inflation in the next 12 months, median", "C1120", "WM", "Inflation"),
        ("infl_3y", "inflation in 3 years, median", "C1220", "WM", "Inflation"),
        ("infl_5y", "inflation in 5 years, median", "E2020", "WM", "Inflation"),
        ("infl_past", "inflation in the past 12 months, median", "C1020", "WM", "Inflation"),
        ("income", "growth of household income, next 12 months, mean", "C3220", "WA", "Economic activity"),
        ("spending", "growth of household spending, next 12 months, mean", "C6120", "WA", "Economic activity"),
        ("growth", "economic growth, next 12 months, mean", "C4020", "WA", "Economic activity"),
        ("unemp", "unemployment rate in 12 months, mean", "C4031", "WA", "Economic activity"),
        ("hpi", "house price growth, next 12 months, mean", "C2120", "WA", "Economic activity"),
        ("mortgage_rate", "mortgage rate in 12 months, mean", "C5111", "WA", "Credit")):
    SERIES.append(S(f"exp.ea.ces_{_id}", f"Consumers: {_name}", "%", "1m", "avg", _topic, "EA", _CES.format(_code, _stat), "", "ECB Consumer Expectations Survey."))

# ---------------------------------------------------------------- external trade
_trade = dict(unit="EUR mn", freq="1m", agg="sum", topic="Economic activity", adj="SA")
for _id, _name, _flow in (("exports", "Exports of goods", "EXP"), ("imports", "Imports of goods", "IMP"), ("trade_balance", "Trade balance, goods", "BAL_RT")):
    _t = "?indic=ET-T&unit=MIO-EUR-SA&stk_flow=" + _flow
    many("{}." + _id, _name, data="ei_etea_m" + _t + "&partner=EXT_EA21", geos=["EA"], **_trade)
    many("{}." + _id, _name, data="ei_eteu27_2020_m" + _t + "&partner=EXT_EU27_2020", geos=["EU"], **_trade)
    many("{}." + _id, _name, data="ei_eteu27_2020_m" + _t + "&partner=WORLD", geos=MEMBERS, **_trade)
_partner = "ext_st_eu27_2020sitc?indic_et=TRD_VAL_SCA"      # trade with the US, China and Russia is in the module risk
many("{}.exports.gb", "Exports of goods to the United Kingdom", data=_partner + "&stk_flow=EXP&sitc06=TOTAL&partner=UK", geos=["EU"], **_trade)
many("{}.imports.gb", "Imports of goods from the United Kingdom", data=_partner + "&stk_flow=IMP&sitc06=TOTAL&partner=UK", geos=["EU"], **_trade)
many("{}.imports.energy", "Imports of energy", data=_partner + "&stk_flow=IMP&sitc06=SITC3&partner=EXT_EU27_2020", geos=["EU"], **_trade)
_gap = dict(freq="1q", agg="avg", note="Published about 110 days after the end of the quarter.")
for _partner, _geos in (("EXT_EA21", ["EA"]), ("EXT_EU27_2020", ["EU"]), ("WRL_REST", MEMBERS)):
    many("{}.current_account", "Current account balance", "% of GDP", topic="Economic activity", adj="NSA", geos=_geos,
         data="bop_gdp6_q?freq=Q&unit=PC_GDP&s_adj=NSA&bop_item=CA&stk_flow=BAL&partner=" + _partner, **_gap)
for _id, _name, _item in (("total", "Current account balance", "CA"), ("goods", "Current account, goods", "G"), ("services", "Current account, services", "S"),
                          ("income", "Current account, primary income", "IN1"), ("transfers", "Current account, secondary income", "IN2")):
    SERIES.append(S(f"ea.current_account_eur.{_id}", _name, geo="EA", refs=f"ecb:BPS/M.Y.I10.W1.S1.S1.T.B.{_item}._Z._Z._Z.EUR._T._X.N.ALL", **_trade))

# ---------------------------------------------------------------- public finance, households and firms
_public = dict(unit="% of GDP", topic="Public finance", **_gap)
many("{}.gov_debt", "Government gross debt", data="gov_10q_ggdebt?na_item=GD&sector=S13&unit=PC_GDP", second=ecb("GFS/Q.N.{}.W0.S13.S1.C.L.LE.GD.T._Z.XDC_R_B1GQ_CY._T.F.V.N._T", MEMBERS, EA="I10"), **{**_public, "agg": "last"})
many("{}.gov_balance", "Government balance", data="gov_10q_ggnfa?unit=PC_GDP&s_adj=SCA&sector=S13&na_item=B9", adj="SA", **_public)
many("{}.gov_interest", "Government interest payments", data="gov_10q_ggnfa?unit=PC_GDP&s_adj=NSA&sector=S13&na_item=D41PAY", geos=MAIN, adj="NSA", **_public)
_sector = dict(topic="Economic activity", adj="SA", **_gap)
many("{}.saving_rate", "Saving rate of households, share of disposable income", unit="%", data="nasq_10_ki?s_adj=SCA&na_item=SRG_S14_S15&sector=S14_S15", geos=MAIN, **_sector)
many("{}.real_income", "Real disposable income of households, per person", unit="index 2010=100", data="nasq_10_ki?s_adj=SCA&na_item=B6G_R_HAB_2010&sector=S14_S15", geos=MAIN, **_sector)
many("{}.profit_share", "Profit share of companies, share of value added", unit="%", data="nasq_10_ki?s_adj=SCA&na_item=B2G_B3G_RAT_S11&sector=S11", geos=DEEP, **_sector)

# ---------------------------------------------------------------- money, credit and the Eurosystem
_index = dict(unit="index 2010-12=100", freq="1m", agg="last", topic="Credit", geo="EA", adj="SA", note="Index of notional stocks: its yearly change is the official growth rate.")
_stock = dict(unit="EUR mn", freq="1m", agg="last", topic="Credit", geo="EA", adj="SA", note="The amount jumps when a country joins (Bulgaria in 2026-01). Use the index for growth.")
for _id, _name, _key in (("m1", "Money supply M1", "V.M10.X.{}.U2.2300"), ("m3", "Money supply M3", "V.M30.X.{}.U2.2300"),
                         ("loans_firms", "Bank loans to companies", "U.A20T.A.{}.U2.2240"), ("loans_hh", "Bank loans to households", "U.A20T.A.{}.U2.2250")):
    SERIES.append(S(f"ea.{_id}", _name, refs=f"ecb:BSI/M.U2.Y.{_key.format('I')}.Z01.E", **_index))
    SERIES.append(S(f"ea.{_id}.amount", _name + ", amount", refs=f"ecb:BSI/M.U2.Y.{_key.format('1')}.Z01.E", **_stock))
_growth = dict(unit="%", freq="1m", agg="last", topic="Credit", adj="NSA")
for _g in MEMBERS:
    _what, _scope = ("A20T.A.I.U2", "Loans of the banks in this country to the whole euro area, adjusted for sales of loans.") if _g in EURO else ("A20.A.I.U6", "Loans inside the country.")
    SERIES.append(S(f"{_g.lower()}.loans_firms_yoy", "Bank loans to companies, yearly change", geo=_g, refs=f"ecb:BSI/M.{_g}.N.A.{_what}.2240.Z01.A", note=_scope, **_growth))
    SERIES.append(S(f"{_g.lower()}.loans_hh_yoy", "Bank loans to households, yearly change", geo=_g, refs=f"ecb:BSI/M.{_g}.N.A.{_what}.2250.Z01.A", note=_scope, **_growth))
_new = dict(unit="%", freq="1m", agg="last", topic="Credit")
_COST = "Cost of borrowing as defined by the ECB: new loans of all maturities, in euro."
for _g in ["EA", *EURO]:
    _c = {"EA": "U2"}.get(_g, _g)
    SERIES.append(S(f"{_g.lower()}.loan_rate_house", "Interest rate of new house loans", geo=_g, refs=f"ecb:MIR/M.{_c}.B.A2C.AM.R.A.2250.EUR.N", note=_COST, **_new))
    SERIES.append(S(f"{_g.lower()}.loan_rate_firms", "Interest rate of new loans to companies", geo=_g, refs=f"ecb:MIR/M.{_c}.B.A2I.AM.R.A.2240.EUR.N", note=_COST, **_new))
    SERIES.append(S(f"{_g.lower()}.deposit_rate", "Interest rate of new time deposits of households", geo=_g, refs=f"ecb:MIR/M.{_c}.B.L22.A.R.A.2250.EUR.N", **_new))
for _g, _cur in CURRENCY.items():
    SERIES.append(S(f"{_g.lower()}.loan_rate_house", "Interest rate of new house loans", geo=_g, refs=f"ecb:MIR/M.{_g}.B.A2C.A.R.A.2250.{_cur}.N", note=f"New loans in {_cur}.", **_new))
    SERIES.append(S(f"{_g.lower()}.loan_rate_firms", "Interest rate of new loans to companies", geo=_g, refs=f"ecb:MIR/M.{_g}.B.A2A.{'F' if _g == 'CZ' else 'A'}.R.A.2240.{_cur}.N",
                    note=f"New loans in {_cur}" + (", rate fixed for up to one year." if _g == "CZ" else "."), **_new))
SERIES += [
    S("ea.deposit_rate.overnight", "Interest rate of overnight deposits of households", geo="EA", refs="ecb:MIR/M.U2.B.L21.A.R.A.2250.EUR.N", **_new),
    S("ea.loan_rate_consumer", "Interest rate of new consumer loans", geo="EA", refs="ecb:MIR/M.U2.B.A2B.A.R.A.2250.EUR.N", **_new),
]
for _id, _name, _item in (("roe", "Return on equity of large banks", "I2003"), ("lcr", "Liquidity coverage ratio of large banks", "I3017")):
    SERIES.append(S(f"ea.banks.{_id}", _name, "%", "1q", "last", "Credit", "EA", f"ecb:SUP/Q.B01.W0._Z.{_item}._T.SII._Z._Z._Z.PCT.C", "", "Banks under direct supervision of the ECB."))
_BLS = "Weighted net share of banks. Plus: tighter standards or higher demand. The period is the round of the survey, so the answers describe the quarter before."
for _id, _name, _who in (("firms", "companies", "O.E.Z"), ("house", "house buyers", "Z.H.H"), ("consumer", "consumer credit", "Z.H.C")):
    for _what, _text, _code in (("standards", "Credit standards", "ST.S"), ("demand", "Credit demand", "ZZ.D")):
        for _pre, _when, _t in (("ea.bls", "past 3 months", "B3"), ("exp.ea.bls", "next 3 months", "F3")):
            SERIES.append(S(f"{_pre}.{_id}_{_what}", f"{_text}, {_name}, {_when}", "%", "1q", "last", "Credit", "EA", f"ecb:BLS/Q.U2.ALL.{_who}.{_t}.{_code}.WFNET", "", _BLS))
_cb = dict(unit="EUR mn", agg="last", topic="Central banks", geo="EA")
for _id, _name, _freq, _key in (
        ("excess_liquidity", "Excess liquidity of banks", "1d", "D.U2.C.EXLIQ.U2.EUR"), ("deposit_facility", "Money of banks in the deposit facility", "1d", "D.U2.C.L020200.U2.EUR"),
        ("bank_reserves", "Current accounts of banks at the Eurosystem", "1d", "D.U2.C.L020100.U2.EUR"), ("marginal_lending", "Marginal lending facility", "1d", "D.U2.C.A050500.U2.EUR"),
        ("cb_assets", "Eurosystem total assets", "1w", "W.U2.C.T000000.Z5.Z01"), ("cb_securities", "Eurosystem securities for monetary policy", "1w", "W.U2.C.A070100.U2.EUR"),
        ("cb_lending", "Eurosystem lending to banks", "1w", "W.U2.C.A050000.U2.EUR"), ("nonbank_deposits", "Deposits of governments and other non-banks at the Eurosystem", "1w", "W.U2.C.L050000.U2.EUR"),
        ("cb_gold", "Eurosystem gold", "1w", "W.U2.C.A010000.Z5.Z0Z"), ("banknotes", "Banknotes in circulation", "1w", "W.U2.C.L010000.Z5.EUR")):
    SERIES.append(S(f"ea.{_id}", _name, freq=_freq, refs="ecb:ILM/" + _key, **{**_cb, "topic": "Money markets" if _freq == "1d" else "Central banks"}))
for _id, _name, _col in (("abspp", "asset-backed securities", 10), ("cbpp3", "covered bonds", 11), ("cspp", "corporate bonds", 12), ("pspp", "public sector bonds", 13)):
    SERIES.append(S(f"ea.app.{_id}", f"APP holdings, {_name}", freq="1m", refs=[f"ecb_mopo:APP_breakdown_history/{_col}", f"ecb:OMO/M.I9.P.{_id.upper()}._Z.HLD._Z.EUR"], **_cb))
SERIES.append(S("ea.pepp", "PEPP holdings", freq="1m", refs="ecb_mopo:PEPP_breakdown_history/18", **_cb))
for _g in "DE FR ES NL BE PT IE FI LU SK IT AT GR SI HR BG".split():
    SERIES.append(S(f"ea.target.{_g.lower()}", "TARGET balance of the central bank", freq="1m", refs=f"ecb:TGB/M.{_g}.N.A094T.U2.EUR.E", **{**_cb, "geo": _g}))
