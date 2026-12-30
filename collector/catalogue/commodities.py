"""Commodities and energy: prices, stocks, flows, power, weather, and the official forecasts for them.

Two kinds of price exist here. A daily or weekly price (cmd.copper) is the price of that day. A price with .avg, and each price that has
only months, is the average of the month: this is what the World Bank, the IMF and the EIA publish and forecast.
"""
from ..geo import EU, GEO
from ..model import F, S

SERIES, FORECASTS = [], []
E, C = "Energy", "Commodities"


def _wb(name):
    return f"pinksheet:prices/{name}"


def _imf(code):
    return f"imf:IMF.RES,PCPS/G001.{code}.USD.M"


def _month_price(id, name, unit, topic, refs, weo="", note="", tol=0.005):
    """A monthly average price; weo is the code of its yearly forecast in the IMF World Economic Outlook."""
    SERIES.append(S(id, name, unit, "1m", "avg", topic, "WORLD", refs, note=note, tol=tol))
    if weo:
        FORECASTS.append(F(f"{id}.weo", id, "level", "1y", "official", "IMF World Economic Outlook, average of the year", f"imf:IMF.RES,WEO/G001.{weo}.A"))


def _steo(id, name, unit, agg, geo, code, note="", adj=""):
    """A monthly quantity of the EIA outlook with its forecast."""
    SERIES.append(S(id, name, unit, "1m", agg, E, geo, f"steo:{code}", adj, note or "The newest three or four months are estimates of the EIA"))
    FORECASTS.append(F(f"{id}.steo", id, "level", "1m", "official", "EIA Short-Term Energy Outlook", f"steo:{code}/forecast"))


for _id, _code, _name, _unit in (("wti", "WTIPUUS", "WTI crude oil", "USD per barrel"), ("henryhub", "NGHHUUS", "Henry Hub gas", "USD per million Btu")):
    for _n in range(1, 13):
        SERIES.append(S(f"en.{_id}.futures.m{_n}", f"{_name} futures, delivery month +{_n}", _unit, "1m", "last", E, "US", f"steo_futures:{_code}/{_n}",
                        note="Mean settlement over five trading days. Delivery months count from the month of the last trading day in the mean."))

# --- Oil: prices -----------------------------------------------------------------------------------------------------------------------
_SPOT = "eia:PET_PRI_SPT_S1_D/"
SERIES += [
    S("en.brent", "Brent crude oil, spot", "USD per barrel", "1d", "last", E, "WORLD", _SPOT + "RBRTE", note="The EIA adds the days of a week on Wednesday"),
    S("en.wti", "WTI crude oil, spot, Cushing", "USD per barrel", "1d", "last", E, "US", _SPOT + "RWTC", note="The EIA adds the days of a week on Wednesday"),
    S("en.gasoline_ny", "Gasoline, spot, New York Harbor", "USD per gallon", "1d", "last", E, "US", _SPOT + "EER_EPMRU_PF4_Y35NY_DPG"),
    S("en.diesel_ny", "Diesel (ultra-low sulphur), spot, New York Harbor", "USD per gallon", "1d", "last", E, "US", _SPOT + "EER_EPD2DXL0_PF4_Y35NY_DPG"),
    S("en.jet_gulf", "Jet fuel, spot, US Gulf Coast", "USD per gallon", "1d", "last", E, "US", _SPOT + "EER_EPJK_PF4_RGC_DPG"),
    S("en.propane", "Propane, spot, Mont Belvieu", "USD per gallon", "1d", "last", E, "US", _SPOT + "EER_EPLLPA_PF4_Y44MB_DPG"),
    S("en.us_gasoline_pump", "Gasoline (regular) at the pump, with taxes", "USD per gallon", "1w", "last", E, "US", "eia:PET_PRI_GND_DCUS_NUS_W/EMM_EPMR_PTE_NUS_DPG"),
    S("en.us_diesel_pump", "Diesel at the pump, with taxes", "USD per gallon", "1w", "last", E, "US", "eia:PET_PRI_GND_DCUS_NUS_W/EMD_EPD2D_PTE_NUS_DPG"),
]
for _id, _code in (("en.brent", "BREPUUS"), ("en.wti", "WTIPUUS"), ("en.henryhub", "NGHHUUS"), ("en.us_gasoline_pump", "MGRARUS_$"), ("en.us_diesel_pump", "DSRTUUS_$")):
    FORECASTS.append(F(f"{_id}.steo", _id, "level", "1m", "official", "EIA Short-Term Energy Outlook, average of the month", f"steo:{_code}/forecast"))
_AVG = "The two agencies average different daily quotations"
_month_price("en.oil.avg", "Crude oil, average of Brent, Dubai and WTI", "USD per barrel", E, (_imf("POILAPSP"), _wb("Crude oil, average")), "POILAPSP",
             "Below the average of the spot prices when supply is short: the IMF takes a lower price for Brent, the World Bank for Dubai", 0.03)
_month_price("en.brent.avg", "Brent crude oil, average of the month", "USD per barrel", E, (_wb("Crude oil, Brent"), "steo:BREPUUS"), "POILBRE",
             "The spot price. The forecast of the IMF has another basis: its Brent price was 13% to 15% lower in April, September and October 2026", 0.03)
_month_price("en.dubai.avg", "Dubai crude oil, average of the month", "USD per barrel", E, (_imf("POILDUB"), _wb("Crude oil, Dubai")), "",
             "Substitute for the OPEC basket, which OPEC does not let programs read. The World Bank price was up to 27% lower from March to October 2026; "
             "the official price of the Indian crude basket confirms the IMF", 0.03)

# --- Oil: United States, each week -----------------------------------------------------------------------------------------------------
_WEEK, _KB, _KBD = "eia:PET_SUM_SNDW_DCUS_NUS_W/", "thousand barrels", "thousand barrels per day"
for _id, _name, _unit, _agg, _key in (
    ("us_crude_stocks", "Commercial crude oil stocks", _KB, "last", _WEEK + "WCESTUS1"),
    ("us_spr", "Strategic petroleum reserve", _KB, "last", _WEEK + "WCSSTUS1"),
    ("us_cushing", "Crude oil stocks in Cushing", _KB, "last", "eia:PET_STOC_WSTK_DCU_YCUOK_W/W_EPC0_SAX_YCUOK_MBBL"),
    ("us_crude_days", "Crude oil stocks in days of supply", "days", "last", _WEEK + "W_EPC0_VSD_NUS_DAYS"),
    ("us_gasoline_stocks", "Gasoline stocks", _KB, "last", _WEEK + "WGTSTUS1"),
    ("us_distillate_stocks", "Distillate (diesel, heating oil) stocks", _KB, "last", _WEEK + "WDISTUS1"),
    ("us_jet_stocks", "Jet fuel stocks", _KB, "last", _WEEK + "WKJSTUS1"),
    ("us_propane_stocks", "Propane and propylene stocks", _KB, "last", _WEEK + "WPRSTUS1"),
    ("us_crude_output", "Crude oil production", _KBD, "avg", _WEEK + "WCRFPUS2"),
    ("us_refinery_use", "Use of refinery capacity", "%", "avg", _WEEK + "WPULEUS3"),
    ("us_refinery_input", "Crude oil input of refineries", _KBD, "avg", _WEEK + "WCRRIUS2"),
    ("us_crude_imports", "Crude oil imports", _KBD, "avg", _WEEK + "WCRIMUS2"),
    ("us_crude_exports", "Crude oil exports", _KBD, "avg", _WEEK + "WCREXUS2"),
    ("us_product_exports", "Oil product exports", _KBD, "avg", _WEEK + "WRPEXUS2"),
    ("us_oil_net_imports", "Net imports of crude oil and products", _KBD, "avg", _WEEK + "WTTNTUS2"),
    ("us_oil_demand", "Oil products supplied (demand)", _KBD, "avg", _WEEK + "WRPUPUS2"),
    ("us_gasoline_demand", "Gasoline supplied (demand)", _KBD, "avg", _WEEK + "WGFUPUS2"),
    ("us_distillate_demand", "Distillate supplied (demand)", _KBD, "avg", _WEEK + "WDIUPUS2"),
):
    SERIES.append(S(f"en.{_id}", _name, _unit, "1w", _agg, E, "US", _key, "NSA"))
for _id, _name, _key in (("us_rigs_oil", "Rigs that drill for oil", "E_ERTRRO_XR0_NUS_C"), ("us_rigs_gas", "Rigs that drill for gas", "E_ERTRRG_XR0_NUS_C")):
    SERIES.append(S(f"en.{_id}", _name, "rigs", "1m", "avg", E, "US", f"eia:PET_CRD_DRILL_S1_M/{_key}",
                    note="Average of the month. Baker Hughes counts each week, but its terms forbid copies"))

# --- Oil: world balance ----------------------------------------------------------------------------------------------------------------
_MBD = "million barrels per day"
_steo("en.oil_supply", "Oil supply (all liquid fuels)", _MBD, "avg", "WORLD", "PAPR_WORLD")
_steo("en.oil_demand", "Oil demand (all liquid fuels)", _MBD, "avg", "WORLD", "PATC_WORLD", "All values from January 2026 are estimates of the EIA")
_steo("en.oil_stock_draw", "Oil stocks: draw (plus) or build (minus)", _MBD, "avg", "WORLD", "T3_STCHANGE_WORLD")
_steo("en.oil_demand_cn", "Oil demand", _MBD, "avg", "CN", "PATC_CH", "All values from January 2026 are estimates of the EIA")
_steo("en.oil_demand_in", "Oil demand", _MBD, "avg", "IN", "PATC_IN", "All values from January 2026 are estimates of the EIA")
_steo("en.oecd_oil_stocks", "Commercial oil stocks at the end of the month", "million barrels", "last", "OECD", "PASC_OECD_T3")
_steo("en.opec_crude", "Crude oil production of OPEC", _MBD, "avg", "WORLD", "COPR_OPEC")
_steo("en.opecplus_crude", "Crude oil production of OPEC+", _MBD, "avg", "WORLD", "COPR_OPECPLUS")
_steo("en.opec_spare", "Spare crude oil capacity of OPEC", _MBD, "avg", "WORLD", "COPS_OPEC")
_steo("en.us_crude_output.month", "Crude oil production", _MBD, "avg", "US", "COPRPUS")
_steo("en.us_permian_crude", "Crude oil production, Permian basin", _MBD, "avg", "US", "COPRPM")
for _g, _code in (("US", "US"), ("SA", "SA"), ("RU", "RS"), ("CA", "CA"), ("CN", "CH"), ("IQ", "IZ"), ("BR", "BR"), ("AE", "TC"), ("IR", "IR"), ("KW", "KU"), ("NO", "NO"),
                  ("KZ", "KZ"), ("MX", "MX"), ("QA", "QA"), ("NG", "NI"), ("LY", "LY"), ("AO", "AO"), ("AR", "AR"), ("GY", "GY"), ("VE", "VE")):
    SERIES.append(S(f"en.oil_output.{_g.lower()}", "Oil production (all liquid fuels)", _MBD, "1m", "avg", E, _g, f"steo:PAPR_{_code}",
                    note="The newest three or four months are estimates of the EIA"))
for _g in ("HR", "SI", "IT", "HU", "AT", "DE"):
    SERIES.append(S(f"en.oil_emergency.{_g.lower()}", "Emergency oil stocks", "days of net imports", "1m", "last", E, _g,
                    f"eurostat:nrg_stk_oem?stk_flow=STK_EUE_DIR&unit=NR&geo={_g}", note="The legal minimum is 90 days. Countries report about three months late, so the last month looks old"))

# --- Natural gas -----------------------------------------------------------------------------------------------------------------------
_LNG = "Agency's daily assessment. EU price minus the difference to TTF gives the TTF price for the next month"
SERIES += [
    S("en.henryhub", "Natural gas, Henry Hub, spot", "USD per million Btu", "1d", "last", E, "US", "eia:NG_PRI_FUT_S1_D/RNGWHHD"),
    S("en.eu_lng", "Liquefied gas delivered to the EU", "EUR per MWh", "1d", "last", E, "EU", "acer:EU PRICE", note=_LNG),
    S("en.eu_lng_minus_ttf", "Liquefied gas in the EU: difference to the TTF gas price", "EUR per MWh", "1d", "last", E, "EU", "acer:LNG BENCHMARK", note=_LNG),
    S("en.uk_gas", "Natural gas traded for the same day (System Average Price)", "pence per kWh", "1d", "last", E, "GB", "onsgas:day",
      note="The statistics office publishes once a week, so the last day can be two weeks old"),
    S("en.us_gas_storage", "Gas in storage", "billion cubic feet", "1w", "last", E, "US", "eia:NG_STOR_WKLY_S1_W/NW2_EPG0_SWO_R48_BCF", "NSA", "48 states without Alaska"),
    S("en.gas_storage_twh.eu", "Gas in storage", "TWh", "1d", "last", E, "EU", "bfe:gas/EU/twh", note="AGSI data, published by the Swiss energy office"),
]
FORECASTS.append(F("en.us_gas_storage.steo", "en.us_gas_storage", "level", "1m", "official", "EIA Short-Term Energy Outlook, end of the month", "steo:NGWGPUS/forecast"))
_month_price("en.gas_eu.avg", "Natural gas in Europe (TTF), average of the month", "USD per million Btu", E, (_wb("Natural gas, Europe"), _imf("PNGASEU")), "PNGASEU", _AVG, 0.02)
_month_price("en.lng_japan.avg", "Liquefied gas, import price of Japan", "USD per million Btu", E, _wb("Liquefied natural gas, Japan"), "",
             "Mostly contracts that follow the oil price with a delay. The newest two months are estimates")
_month_price("en.lng_asia.avg", "Liquefied gas in Asia", "USD per million Btu", E, _imf("PNGASJP"), "PNGASJP", "The IMF calls it Indonesian gas in Japan; the level is that of the spot market")
_steo("en.us_gas_output", "Natural gas production (dry)", "billion cubic feet per day", "avg", "US", "NGPRPUS")
_steo("en.us_gas_use", "Natural gas consumption", "billion cubic feet per day", "avg", "US", "NGTCPUS", adj="NSA")
_steo("en.us_lng_exports", "Exports of liquefied gas", "billion cubic feet per day", "avg", "US", "NGEXPUS_LNG")
for _g, _name in (("EU", "EU"), ("DE", "Germany"), ("IT", "Italy"), ("FR", "France"), ("AT", "Austria")):
    SERIES.append(S(f"en.gas_storage.{_g.lower()}", "Gas in storage, part of the capacity", "%", "1d", "last", E, _g, f"bfe:gas/{_name}/percent",
                    note="AGSI data, published by the Swiss energy office"))
for _g in ("HR", "HU", "RO", "BG", "SK", "CZ", "PL", "NL"):
    SERIES.append(S(f"en.gas_stock.{_g.lower()}", "Gas in storage at the end of the month", "TJ", "1m", "last", E, _g,
                    f"eurostat:nrg_stk_gasm?stk_flow=STKCL_NAT&siec=G3000&unit=TJ_GCV&geo={_g}", "NSA"))
for _p, _name, _note in (("no", "Norway", ""), ("us", "the United States", ""), ("ru", "Russia", "Gas that comes through Turkey counts as Turkish"), ("dz", "Algeria", ""),
                         ("qa", "Qatar", ""), ("tr", "Turkey", "This is mostly Russian gas from the TurkStream pipeline"), ("uk", "the United Kingdom", "")):
    SERIES.append(S(f"en.eu_gas_from.{_p}", f"Gas imports from {_name}", "million m³", "1m", "sum", E, "EU",
                    f"eurostat:nrg_ti_gasm?siec=G3000&unit=MIO_M3&partner={_p.upper()}&geo=EU27_2020", "NSA", _note))
SERIES.append(S("en.eu_lng_imports", "Imports of liquefied gas", "million m³", "1m", "sum", E, "EU", "eurostat:nrg_ti_gasm?siec=G3200&unit=MIO_M3&partner=TOTAL&geo=EU27_2020", "NSA"))
for _g, _code in (("EU", "EU27_2020"), ("HR", "HR")):
    SERIES.append(S(f"en.gas_use.{_g.lower()}", "Natural gas consumption", "TJ", "1m", "sum", E, _g, f"eurostat:nrg_cb_gasm?nrg_bal=IC_CAL_MG&siec=G3000&unit=TJ_GCV&geo={_code}", "NSA"))
for _k, _name, _key in (("lng", "Gas from the LNG terminal Omišalj", "entry/LNG Terminals"), ("production", "Gas from own production", "entry/Production"),
                        ("storage_out", "Gas out of storage", "entry/Storage"), ("storage_in", "Gas into storage", "exit/Storage"), ("use", "Gas to consumers", "exit/Final Consumers"),
                        ("to_hu", "Gas to Hungary", "exit/TransmissionHU---------"), ("to_si", "Gas to Slovenia", "exit/TransmissionSI---------")):
    SERIES.append(S(f"en.hr_gas.{_k}", _name, "kWh per day", "1d", "avg", E, "HR", f"entsog:HR-TSO-0001/{_key}", note="Measured by Plinacro, first values; the gas day starts at 06:00"))

# --- Coal, uranium, carbon -------------------------------------------------------------------------------------------------------------
_month_price("en.coal_au", "Thermal coal, Australia (Newcastle)", "USD per tonne", E, _imf("PCOALAU"), "PCOALAU",
             "The World Bank publishes the futures price instead, which is up to 8% lower (146.4 in November 2026)")
_month_price("en.coal_za", "Thermal coal, South Africa", "USD per tonne", E, _imf("PCOALSA"), "",
             "The price of the World Bank for this coal follows the market only slowly (100.8 in November 2026), so it is not used")
_month_price("en.uranium", "Uranium", "USD per pound", E, _imf("PURAN"), "PURAN")
SERIES.append(S("en.eua", "EU emission allowance, auction price", "EUR per tonne of CO2", "1d", "last", E, "EU", "eex:T3PA",
                note="No auctions from the middle of December to the first week of January, so the price looks old in that time"))

# --- Electricity -----------------------------------------------------------------------------------------------------------------------
# A month is an average: the price of its last day alone says nothing, because the price depends on the day of the week.
_SMARD = {"DE": 4169, "AT": 4170, "FR": 254, "IT": 255, "SI": 260, "HU": 262, "CH": 259, "CZ": 261, "NL": 256, "BE": 4996, "PL": 257}
_ONE = {"DE", "AT", "IT"}      # Ember differs here: wrong last days for Germany and Austria, another zone for Italy
_HOLE = "Ember has no values from November 2025 to June 2026"
_NOTE = {"DK": "Average of the price zones", "NO": "Average of the price zones", "SE": "Average of the price zones", "ME": _HOLE, "MK": _HOLE, "AL": _HOLE,
         "XK": "Ember has no values from November 2025 to October 2026"}
for _g in ("DE", "AT", "FR", "IT", "SI", "HU", "HR", "RS", "ME", "MK", "AL", "XK", "BG", "RO", "GR", "SK", "CZ", "PL", "CH", "NL", "BE", "DK", "NO", "SE", "FI", "EE", "LV", "LT",
           "ES", "PT", "IE", "GB"):
    _refs = [f"smard:{_SMARD[_g]}"] if _g in _SMARD else []
    if _g not in _ONE:
        _refs.append(f"ember:price/{GEO[_g].iso3}")
    if _g == "PL":
        _refs.reverse()        # SMARD has only single days of Poland before 2019
    SERIES.append(S(f"en.power.{_g.lower()}", "Electricity price for the next day, average of all hours" + (", zone North" if _g == "IT" else ""), "EUR per MWh", "1d", "avg", E, _g, _refs,
                    note="SMARD uses the local day and Ember the UTC day, so differences up to 15% are normal" if len(_refs) == 2 else _NOTE.get(_g, ""), tol=0.2 if len(_refs) == 2 else 0.005))
SERIES += [
    S("en.de_power_load", "Electricity use of one day", "MWh per day", "1d", "avg", E, "DE", "smard:410", "NSA"),
    S("en.de_power_residual", "Electricity use of one day without wind and solar power", "MWh per day", "1d", "avg", E, "DE", "smard:4359", "NSA", "What other power stations and imports must deliver"),
    S("en.fr_nuclear", "Nuclear power generation", "TWh", "1m", "sum", E, "FR", "ember:twh/FRA/Nuclear", "NSA"),
    S("en.hr_power_imports", "Net imports of electricity", "TWh", "1m", "sum", E, "HR", "ember:twh/HRV/Net imports", "NSA"),
]
_NO_NUCLEAR = {"DE", "HR", "RS", "BA", "IT"}
for _g, _area in (("WORLD", "World"), ("EU", "EU"), ("US", "USA"), ("CN", "CHN"), ("IN", "IND"), ("DE", "DEU"), ("FR", "FRA"), ("IT", "ITA"), ("HR", "HRV"), ("SI", "SVN"), ("HU", "HUN"),
                  ("RS", "SRB"), ("BA", "BIH")):
    for _k, _source in (("coal", "Coal"), ("gas", "Gas"), ("nuclear", "Nuclear"), ("hydro", "Hydro"), ("wind_solar", "Wind and solar")):
        if (_k, _g) == ("gas", "BA") or _k == "nuclear" and _g in _NO_NUCLEAR:
            continue
        SERIES.append(S(f"en.gen.{_g.lower()}.{_k}", f"{_source}, part of electricity generation", "%", "1m", "avg", E, _g, f"ember:share/{_area}/{_source}", "NSA",
                        "India reports about three months late, so the last month looks old" if _g == "IN" else ""))
for _g, _area in (("WORLD", "World"), ("EU", "EU"), ("CN", "CHN"), ("HR", "HRV")):
    SERIES.append(S(f"en.power_use.{_g.lower()}", "Electricity demand", "TWh", "1m", "sum", E, _g, f"ember:twh/{_area}/Demand", "NSA"))
_steo("en.power_use.us", "Electricity use", "billion kWh", "sum", "US", "ELCOTWH", adj="NSA")
_steo("en.power_price.us", "Electricity price for consumers, average of all groups", "US cents per kWh", "avg", "US", "ESTCU_US", adj="NSA")
for _k, _name, _code in (("pjm", "Middle Atlantic and Ohio (PJM West)", "PJ"), ("texas", "Texas (ERCOT North)", "TX"), ("california", "Southern California (SP15)", "CA"),
                         ("new_york", "New York (Hudson Valley)", "NY")):
    _steo(f"en.us_power.{_k}", f"Electricity, wholesale price: {_name}", "USD per MWh", "avg", "US", f"ELWHU_{_code}", "Average of the month at the main trading point of the region")
SERIES.append(S("en.jp_power", "Electricity price for companies in Japan", "index 2020=100", "1m", "avg", E, "JP", "boj:PR01/PRCG20_2202250001", "NSA",
                "The Japanese exchange does not send its prices to programs"))
for _period, _label, _count in (("w", "week", 4), ("m", "month", 6), ("q", "quarter", 6), ("y", "year", 6)):
    for _i in range(1, _count + 1):
        _rank = f"{_period}{_i}"
        SERIES.append(S(f"en.power.de.futures.{_rank}", f"German baseload electricity futures, {_label} contract {_i}",
                        "EUR per MWh", "1d", "last", E, "DE", f"omip:{_rank}",
                        note="OMIP daily settlement. Rank 1 is the first listed delivery of this length."))

_HALF = "One value for each half year; the year shows its newest half"
for _g in ("EU", "HR", "SI", "HU", "AT", "IT", "DE", "FR", "RO", "BG", "GR", "RS", "BA", "ME", "MK"):
    _code = {"EU": "EU27_2020", "GR": "EL"}.get(_g, _g)
    SERIES.append(S(f"en.home_power.{_g.lower()}", "Electricity price for homes, with taxes", "EUR per kWh", "1y", "last", E, _g,
                    f"eurostat:nrg_pc_204?siec=E7000&nrg_cons=KWH2500-4999&unit=KWH&tax=I_TAX&currency=EUR&geo={_code}", note=_HALF))
    if _g != "ME":
        SERIES.append(S(f"en.home_gas.{_g.lower()}", "Gas price for homes, with taxes", "EUR per kWh", "1y", "last", E, _g,
                        f"eurostat:nrg_pc_202?siec=G3000&nrg_cons=GJ20-199&unit=KWH&tax=I_TAX&currency=EUR&geo={_code}", note=_HALF))

for _g in ("HR", "SI", "HU", "IT", "RS", "BA", "ME", "MK", "PL", "CZ", "SK", "RO", "DE", "FR", "AT", "EU"):
    _code = "EU27_2020" if _g == "EU" else _g
    for _k, _name, _data, _product, _band in (
        ("power", "Electricity, 2,000–19,999 MWh per year (ID)", 205, "E7000", "MWH2000-19999"),
        ("gas", "Natural gas, 10,000–99,999 GJ per year (I3)", 203, "G3000", "GJ10000-99999"),
    ):
        if _g == "ME" and _k == "gas":
            continue
        SERIES.append(S(f"en.industry.{_k}.{_g.lower()}", _name + ", non-household users", "EUR per kWh", "1y", "last", E, _g,
                        f"eurostat:nrg_pc_{_data}?siec={_product}&nrg_cons={_band}&unit=KWH&tax=X_VAT&currency=EUR&geo={_code}",
                        note="Excludes VAT and other recoverable taxes and levies. " + _HALF))

# --- Fuel at the pump in the EU --------------------------------------------------------------------------------------------------------
_LITRES = "EUR per 1000 litres"
for _g in ("EU", *EU):
    SERIES.append(S(f"en.petrol.{_g.lower()}", "Petrol (95) at the pump, with taxes", _LITRES, "1w", "last", E, _g, f"wob:with/{_g}/euro95"))
    SERIES.append(S(f"en.diesel.{_g.lower()}", "Diesel at the pump, with taxes", _LITRES, "1w", "last", E, _g, f"wob:with/{_g}/diesel"))
for _g in ("EU", "HR"):
    SERIES.append(S(f"en.petrol_net.{_g.lower()}", "Petrol (95) at the pump, without taxes", _LITRES, "1w", "last", E, _g, f"wob:without/{_g}/euro95"))
    SERIES.append(S(f"en.diesel_net.{_g.lower()}", "Diesel at the pump, without taxes", _LITRES, "1w", "last", E, _g, f"wob:without/{_g}/diesel"))

# --- Weather and water -----------------------------------------------------------------------------------------------------------------
SERIES += [
    S("en.us_heating_days", "Heating degree days, weighted with gas customers", "degree days (°F)", "1d", "sum", E, "US", "cpc:UtilityGas.Heating"),
    S("en.us_cooling_days", "Cooling degree days, weighted with population", "degree days (°F)", "1d", "sum", E, "US", "cpc:Population.Cooling"),
    S("en.us_heating_days.normal", "Heating degree days of the month, average of ten years", "degree days (°F)", "1m", "sum", E, "US", "steo:ZWHD_US_10YR"),
    S("en.hydro.no", "Energy in the water reservoirs", "TWh", "1w", "last", E, "NO", "nve:NO0/fylling_TWh", note="The capacity is 87.4 TWh"),
    S("en.hydro.ch", "Energy in the water reservoirs", "GWh", "1w", "last", E, "CH", "bfe:hydro/TotalCH", note="The capacity is 8895 GWh"),
    S("en.rhine_kaub", "Water level of the Rhine at Kaub", "cm", "1d", "last", E, "DE", "pegelonline:KAUB",
      note="Below about 80 cm ships carry much less coal, oil and chemicals. The source keeps 31 days only"),
    S("cmd.nino34", "Pacific sea temperature (Niño 3.4), difference to normal", "°C", "1w", "avg", C, "WORLD", "noaa:nino34/weekly",
      note="El Niño (warm) and La Niña (cold) change harvests, gas use and hydro power. NOAA judges with the relative index (cmd.nino34.relative)"),
    S("cmd.nino34.relative", "El Niño index of NOAA (Niño 3.4 without the warming of all tropical seas)", "°C", "1w", "avg", C, "WORLD", "cpc:nino34/relative",
      note="Above 0.5 El Niño, above 2 very strong; below -0.5 La Niña"),
    S("cmd.us_drought", "Area in drought (moderate or worse)", "% of the area", "1w", "last", C, "US", "usdm:conus/D1", note="48 states without Alaska"),
    S("cmd.us_drought_extreme", "Area in extreme drought or worse", "% of the area", "1w", "last", C, "US", "usdm:conus/D3", note="48 states without Alaska"),
]
_steo("en.us_heating_days.month", "Heating degree days of the month, weighted with population", "degree days (°F)", "sum", "US", "ZWHDPUS", "NOAA data in the outlook of the EIA")

# --- Precious metals -------------------------------------------------------------------------------------------------------------------
_CB = "Official rate of the National Bank of Ukraine, calculated in USD; it follows the London price of the day before"
for _k, _name, _code in (("gold", "Gold", "XAU"), ("silver", "Silver", "XAG"), ("platinum", "Platinum", "XPT"), ("palladium", "Palladium", "XPD")):
    _nbm = (f"frankfurter:nbm/{_code}/USD",) if _k in ("gold", "silver") else ()
    SERIES.append(S(f"cmd.{_k}", _name, "USD per troy ounce", "1d", "last", C, "WORLD", (f"frankfurter:nbu/{_code}/USD", *_nbm),
                    note=_CB + ("; on a holiday in Moldova the second source repeats its last rate" if _nbm else ""), tol=0.05 if _k == "silver" else 0.02 if _nbm else 0.005))
_month_price("cmd.gold.avg", "Gold, average of the month", "USD per troy ounce", C, (_wb("Gold"), _imf("PGOLD")), tol=0.01)
_month_price("cmd.silver.avg", "Silver, average of the month", "USD per troy ounce", C, (_wb("Silver"), _imf("PSILVER")), tol=0.02)
_month_price("cmd.platinum.avg", "Platinum, average of the month", "USD per troy ounce", C, (_wb("Platinum"), _imf("PPLAT")), tol=0.02)

# --- Industrial metals -----------------------------------------------------------------------------------------------------------------
_LME = "Official cash price of the London Metal Exchange, published by the Chilean Copper Commission; the averages of August to November 2026 agree with the World Bank within 0.7%"
for _k, _name, _metal, _head, _code in (("copper", "Copper", "Cobre", "Copper", "PCOPP"), ("aluminium", "Aluminium", "Aluminio", "Aluminum", "PALUM"), ("nickel", "Nickel", "Niquel", "Nickel", "PNICK"),
                                        ("zinc", "Zinc", "Zinc", "Zinc", "PZINC"), ("lead", "Lead", "Plomo", "Lead", "PLEAD"), ("tin", "Tin", "Estanio", "Tin", "PTIN")):
    SERIES.append(S(f"cmd.{_k}", f"{_name}, London", "US cents per pound", "1d", "last", C, "WORLD", f"cochilco:{_metal}/LME", note=_LME))
    _month_price(f"cmd.{_k}.avg", f"{_name}, average of the month", "USD per tonne", C, (_wb(_head), _imf(_code)), _code, tol=0.01)
SERIES.append(S("cmd.copper_ny", "Copper, New York", "US cents per pound", "1d", "last", C, "US", "cochilco:Cobre/COMEX", note="A price above London shows demand before tariffs"))
for _k, _name, _g, _key in (("lme", "London Metal Exchange", "WORLD", "LME"), ("comex", "COMEX, New York", "US", "COMEX"), ("shanghai", "Shanghai Futures Exchange", "CN", "SHANGAI")):
    SERIES.append(S(f"cmd.copper_stocks.{_k}", f"Copper stocks, {_name}", "tonnes", "1d", "last", C, _g, f"cochilco:Stock/{_key}",
                    note="The days of a month come at the start of the next month, so the last day can be a month old. COMEX has a wrong value on 6 November 2026"))
_month_price("cmd.iron_ore", "Iron ore, 62% iron, delivered to China", "USD per tonne", C, (_imf("PIORECR"), _wb("Iron ore, cfr spot")), "PIORECR",
             "The IMF is always 3% to 4% above the World Bank: another daily quotation", 0.05)
_month_price("cmd.lithium", "Lithium metal, battery grade", "USD per tonne", C, _imf("PLITH"), note="The metal, not the carbonate, which costs much less for each tonne")
_month_price("cmd.cobalt", "Cobalt", "USD per tonne", C, _imf("PCOBA"))
_month_price("cmd.manganese", "Manganese metal, delivered to north-west Europe", "USD per tonne", C, _imf("PMANGELE"))
_month_price("cmd.chromium", "Chromium metal, 99.2%", "USD per tonne", C, _imf("PCHROM"))
_month_price("cmd.rare_earths", "Rare earth carbonate, 42-45% oxides, China", "USD per tonne", C, _imf("PREODOM"), note="The IMF does not name the weight unit; only a tonne fits the level")

# --- China: market prices for each ten days --------------------------------------------------------------------------------------------
_CN = "Average of ten days, dated on the last day of the period"
for _id, _name, _topic, _key, _unit in (
    ("cmd.cn.rebar", "Steel: reinforcing bar", C, "Rebar", "tonne"),
    ("cmd.cn.steel_sheet", "Steel: hot-rolled sheet", C, "Ordinary Hot-Rolled Sheet", "tonne"),
    ("en.cn.coal", "Thermal coal, 5500 kcal", E, "Shanxi Superior Mixed Coal", "tonne"),
    ("en.cn.coking_coal", "Coking coal", E, "Coking Coal", "tonne"),
    ("en.cn.lng", "Liquefied natural gas", E, "Liquefied Natural Gas", "tonne"),
    ("cmd.cn.battery_lfp", "Battery material: lithium iron phosphate", C, "Lithium Iron Phosphate", "tonne"),
    ("cmd.cn.polysilicon", "Polysilicon (solar cells)", C, "Polysilicon", "kg"),
    ("cmd.cn.cement", "Cement", C, "Ordinary Portland Cement (P.O 42.5 in Bulk", "tonne"),
    ("cmd.cn.copper", "Copper", C, "Electrolytic Copper", "tonne"),
    ("cmd.cn.aluminium", "Aluminium", C, "Aluminum Ingot", "tonne"),
    ("cmd.cn.rubber", "Natural rubber", C, "Natural Rubber", "tonne"),
    ("cmd.cn.plastics", "Plastics (polypropylene)", C, "Polypropylene", "tonne"),
    ("cmd.cn.cotton", "Cotton", C, "Cotton (", "tonne"),
    ("cmd.cn.urea", "Urea", C, "Urea", "tonne"),
    ("en.cn.diesel", "Diesel, wholesale", E, "Diesel Oil", "tonne"),
    ("cmd.cn.hog", "Live hogs", C, "Live Hog", "kg"),
    ("cmd.cn.rice", "Rice", C, "Rice (", "tonne"),
    ("cmd.cn.wheat", "Wheat", C, "Wheat (", "tonne"),
    ("cmd.cn.maize", "Maize", C, "Corn (", "tonne"),
    ("cmd.cn.soybeans", "Soybeans", C, "Soybean (Soy)", "tonne"),
):
    SERIES.append(S(_id, _name, f"CNY per {_unit}", "1w", "last", _topic, "CN", f"nbsprices:{_key}", note=_CN))

# --- Raw materials in the US and the EU ------------------------------------------------------------------------------------------------
for _k, _name, _code, _other in (("steel", "Steel mill products", "WPU1017", "marketsince:ppi-steel-mill-m"),
                                 ("lumber", "Softwood lumber", "WPU0811", "calcrafter:lumber-price-index")):
    SERIES.append(S(f"cmd.us_{_k}", f"{_name}, US producer prices", "index 1982=100", "1m", "avg", C, "US", (f"bls:{_code}", _other), "NSA"))
for _k, _name, _code in (("steel", "Iron and steel", "C241"), ("aluminium", "Aluminium", "C2442"), ("timber", "Sawn timber", "C161"), ("paper", "Pulp and paper", "C171"),
                         ("fertilisers", "Fertilisers", "C2015"), ("cement", "Cement and lime", "C235")):
    SERIES.append(S(f"cmd.eu.{_k}", f"{_name}, price of producers in the EU", "index 2021=100", "1m", "avg", C, "EU",
                    f"eurostat:sts_inppd_m?unit=I21&s_adj=NSA&nace_r2={_code}&geo=EU27_2020", "NSA"))

# --- Agriculture -----------------------------------------------------------------------------------------------------------------------
_CENTS, _TONNE = "US cents per pound", "USD per tonne"
for _k, _name, _key in (("wheat", "Wheat, hard red winter", "HRW"), ("maize", "Maize", "Corn"), ("soybeans", "Soybeans", "Soybean")):
    SERIES.append(S(f"cmd.{_k}", f"{_name}, export price at the US Gulf", "USD per bushel", "1w", "last", C, "US", f"usdagtr:price/{_key}/Gulf"))
for _k, _name, _key in (("gulf_japan", "US Gulf", "Gulf"), ("pacific_japan", "US Pacific coast", "PNW")):
    SERIES.append(S(f"cmd.freight.{_k}", f"Ocean freight for grain, {_name} to Japan", "USD per tonne", "1m", "avg", C, "WORLD", f"usdagtr:vessel/{_key}", note="A free measure of dry bulk rates"))
_month_price("cmd.wheat.avg", "Wheat, hard red winter, Kansas City, average of the month", _TONNE, C, _imf("PWHEAMT"), "PWHEAMT", "The export price at the US Gulf is about 85 USD higher")
_month_price("cmd.maize.avg", "Maize, US Gulf, average of the month", _TONNE, C, (_wb("Maize"), _imf("PMAIZMT")), "PMAIZMT", _AVG, 0.02)
_month_price("cmd.soybeans.avg", "Soybeans, Chicago, average of the month", _TONNE, C, _imf("PSOYB"), "PSOYB")
_month_price("cmd.soybean_meal", "Soybean meal, delivered to Rotterdam", _TONNE, C, _wb("Soybean meal"), note="From January 2025 meal from the United States, before that from Brazil")
_month_price("cmd.rice", "Rice, Thailand, 5% broken", _TONNE, C, _wb("Rice, Thai 5%"), note="In November 2026 it rose like the rice index of FAO, while the price of the IMF fell (438.5)")
_month_price("cmd.palm_oil", "Crude palm oil, Malaysia", _TONNE, C, _imf("PPOIL"), "PPOIL", "The World Bank is not used: it changed its quotation three times since November 2024")
_month_price("cmd.soybean_oil", "Soybean oil", _TONNE, C, _wb("Soybean oil"), note="From January 2025 the export price at the US Gulf, before that the price of Dutch mills")
_month_price("cmd.sunflower_oil", "Sunflower oil", _TONNE, C, _wb("Sunflower oil"))
_month_price("cmd.olive_oil", "Olive oil, extra virgin", _TONNE, C, _imf("POLVOIL"), "POLVOIL")
_month_price("cmd.sugar", "Sugar, world market (No. 11)", _CENTS, C, _imf("PSUGAISA"), "PSUGAISA")
_month_price("cmd.coffee_arabica", "Coffee, arabica", _CENTS, C, _imf("PCOFFOTM"), "PCOFFOTM")
_month_price("cmd.coffee_robusta", "Coffee, robusta", _CENTS, C, _imf("PCOFFROB"))
_month_price("cmd.cocoa", "Cocoa", _TONNE, C, _imf("PCOCO"), "PCOCO")
_month_price("cmd.cotton", "Cotton, A index", _CENTS, C, _imf("PCOTTIND"), "PCOTTIND")
_month_price("cmd.rubber", "Natural rubber, TSR20", "USD per kg", C, _wb("Rubber, TSR20"))
_month_price("cmd.bananas", "Bananas, Europe", "USD per kg", C, _wb("Banana, Europe"))
_month_price("cmd.oranges", "Oranges", "USD per kg", C, _wb("Orange"))
_month_price("cmd.logs", "Tropical logs, Malaysia", "USD per m³", C, _wb("Logs, Malaysian"))
_month_price("cmd.sawnwood", "Tropical sawnwood, Malaysia", "USD per m³", C, _wb("Sawnwood, Malaysian"))
for _k, _name, _head in (("urea", "Urea", "Urea"), ("dap", "Phosphate fertiliser (DAP)", "DAP"), ("potash", "Potash (potassium chloride)", "Potassium chloride"), ("phosphate", "Phosphate rock", "Phosphate rock")):
    _month_price(f"cmd.{_k}", _name, _TONNE, C, _wb(_head), note="A contract price that can stay the same for a year or more" if _k == "phosphate" else "")
_CWT = "USD per 100 pounds"
SERIES += [
    S("cmd.us_pork", "Pork carcass, wholesale value", _CWT, "1d", "last", C, "US", "usdaams:pork_cutout"),
    S("cmd.us_beef", "Beef carcass (choice), wholesale value", _CWT, "1d", "last", C, "US", "usdaams:beef_choice"),
    S("cmd.us_cattle", "Live cattle (steers), average of the week", _CWT, "1w", "last", C, "US", "usdaams:cattle"),
]
_100KG = "EUR per 100 kg"
for _id, _name, _unit, _g, _key in (
    ("eu.wheat_fr", "Wheat, delivered to the port of Rouen", "EUR per tonne", "FR", "cereals/Breadmaking common wheat/FR - Rouen - DELPORT"),
    ("eu.wheat_hr", "Wheat, Zagreb", "EUR per tonne", "HR", "cereals/Breadmaking common wheat/HR - ZAGREB - DEPSILO"),
    ("eu.maize_fr", "Feed maize, delivered to the port of Bordeaux", "EUR per tonne", "FR", "cereals/Feed maize/FR - Bordeaux - DELPORT"),
    ("eu.maize_hr", "Feed maize, Zagreb", "EUR per tonne", "HR", "cereals/Feed maize/HR - ZAGREB - DEPSILO"),
    ("eu.maize_hu", "Feed maize, Great Plain", "EUR per tonne", "HU", "cereals/Feed maize/HU - Great Plain - FGATE"),
    ("eu.feed_wheat_de", "Feed wheat, Munich", "EUR per tonne", "DE", "cereals/Feed wheat/DE - München - DEPSILO"),
    ("eu.feed_barley_it", "Feed barley, Bologna", "EUR per tonne", "IT", "cereals/Feed barley/IT - Bologna - DELFIRST"),
    ("eu.feed_oats_at", "Feed oats, Wels", "EUR per tonne", "AT", "cereals/Feed oats/AT - Wels - DEPSILO"),
    ("eu.butter", "Butter", _100KG, "EU", "dairy/BUTTER"),
    ("eu.milk_powder", "Skimmed milk powder", _100KG, "EU", "dairy/SMP"),
    ("eu.gouda", "Cheese (Gouda)", _100KG, "EU", "dairy/GOUDA"),
    ("eu.pork", "Pork carcass, class E", _100KG, "EU", "pig/EU"),
    ("eu.pork_hr", "Pork carcass, class E", _100KG, "HR", "pig/HR"),
    ("eu.chicken", "Chicken", _100KG, "EU", "chicken/EU"),
    ("eu.eggs", "Eggs, class A", _100KG, "EU", "eggs/EU"),
    ("eu.eggs_hr", "Eggs, class A", _100KG, "HR", "eggs/HR"),
):
    SERIES.append(S(f"cmd.{_id}", _name, _unit, "1w", "last", C, _g, f"dgagri:{_key}", note="Cereals have a delay of up to three weeks" if "cereals" in _key else ""))
for _g in ("EU", "HR", "SI", "HU", "IT", "AT", "DE"):
    _suffix, _key = ("", "EU27_2020") if _g == "EU" else ("_" + _g.lower(), _g.lower())
    SERIES.append(S(f"cmd.eu.milk{_suffix}", "Raw milk, price for farmers", _100KG, "1m", "avg", C, _g, f"dgagri:milk/{_key}"))

# --- Indices and the balance of cereals ------------------------------------------------------------------------------------------------
for _k, _name, _head in (("all", "All commodities", "Total Index"), ("energy", "Energy", "Energy"), ("nonenergy", "All without energy", "Non-energy"), ("agriculture", "Agriculture", "Agriculture"),
                         ("food", "Food", "Food"), ("metals", "Metals and minerals", "Metals & Minerals"), ("precious", "Precious metals", "Precious Metals"), ("fertilisers", "Fertilisers", "Fertilizers")):
    SERIES.append(S(f"cmd.index.{_k}", f"Commodity price index of the World Bank: {_name}", "index 2010=100", "1m", "avg", C, "WORLD", f"pinksheet:indices/{_head}",
                    note="Contains the World Bank price of Dubai oil, which was too low from March to October 2026" if _k in ("all", "energy") else ""))
for _k, _name, _code in (("all", "All commodities", "W.BCPI"), ("nonenergy", "All without energy", "W.BCNE"), ("energy", "Energy", "W.ENER"), ("metals", "Metals and minerals", "W.MTLS"),
                         ("agriculture", "Agriculture", "W.AGRI"), ("forestry", "Forestry", "W.FOPR")):
    SERIES.append(S(f"cmd.bcpi.{_k}", f"Commodity price index of the Bank of Canada: {_name}", "index 1972=100", "1w", "last", C, "CA", f"boc:{_code}",
                    note="In USD, weighted with the production of Canada"))
for _k, _name, _head in (("all", "All food", "Food Price Index"), ("cereals", "Cereals", "Cereals"), ("oils", "Vegetable oils", "Oils"), ("meat", "Meat", "Meat"), ("dairy", "Dairy products", "Dairy"), ("sugar", "Sugar", "Sugar")):
    SERIES.append(S(f"cmd.fao.{_k}", f"FAO food price index: {_name}", "index 2014-2016=100", "1m", "avg", C, "WORLD", f"fao:price/{_head}", "NSA"))
for _k, _name, _unit, _head in (("stocks_to_use", "Cereal stocks compared with use", "% of use", "World stock-to-use ratio"), ("stocks", "Cereal stocks at the end of the season", "million tonnes", "Ending stocks"),
                                ("production", "Cereal production", "million tonnes", "Production"), ("use", "Cereal use", "million tonnes", "Utilization")):
    SERIES.append(S(f"cmd.cereals.{_k}", _name, _unit, "1y", "last", C, "WORLD", f"fao:cereals/{_head}", note="The season 2025/26 is the year 2026"))
    FORECASTS.append(F(f"cmd.cereals.{_k}.fao", f"cmd.cereals.{_k}", "level", "1y", "official", "FAO Cereal Supply and Demand Brief", f"fao:cereals/{_head}/forecast"))
