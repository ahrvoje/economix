"""Central bank rates, money markets, government bonds and credit of all countries."""
from ..geo import GEO, eurostat
from ..model import F, S

SERIES, FORECASTS = [], []


def add(geo, what, name, refs, topic, freq="1d", unit="%", agg="last", **kw):
    SERIES.append(S(f"{geo.lower()}.{what}", name, unit, freq, agg, topic, geo, refs, **kw))


# ================================================================ central bank rates
_BANK = "Central banks"
_LATE = "The BIS updates this rate with a delay of up to three weeks."
_RATE = {
    "AU": "cash rate target", "BR": "Selic target", "CA": "overnight rate target", "CH": "SNB policy rate", "CL": "monetary policy rate",
    "CN": "loan prime rate, 1 year", "CO": "intervention rate", "CZ": "2-week repo rate", "DK": "certificates of deposit", "GB": "Bank Rate",
    "HK": "base rate", "HU": "base rate", "ID": "BI rate", "IS": "7-day deposit rate", "JP": "overnight call rate target", "KR": "base rate",
    "KW": "discount rate", "MK": "central bank bills", "MX": "overnight rate target", "MY": "overnight policy rate", "NO": "sight deposit rate",
    "NZ": "official cash rate", "PE": "reference rate", "PH": "reverse repo rate", "PL": "reference rate", "RO": "policy rate",
    "RS": "key policy rate", "RU": "key rate", "SA": "repo rate", "SE": "policy rate", "TH": "1-day repo rate", "TR": "1-week repo rate",
    "US": "middle of the federal funds target range", "ZA": "repo rate"}
_OWN = {   # the central bank itself is the main source, the BIS confirms it
    "BR": "bcb:432", "CA": "boc:V39079", "GB": "boe:iadb/IUDBEDR", "HU": "mnb:base_rate", "NO": "norgesbank:IR/B.KPRA.SD.R", "RU": "cbr:KeyRateXML/Rate",
    "HK": "hkma:daily-monetary-statistics/daily-figures-interbank-liquidity/disc_win_base_rate", "PL": "nbp:ref"}
for _g, _name in _RATE.items():
    _bis = f"bis:WS_CBPOL/D.{_g}"
    _note = "nbp.pl. Each change applies daily from its effective date." if _g == "PL" else "" if _g in _OWN else _LATE
    add(_g, "policy", f"Policy rate ({_name})", (_OWN[_g], _bis) if _g in _OWN else (_bis, "snb:snbgwdzid/LZ") if _g == "CH" else _bis, _BANK, note=_note)
add("EA", "policy", "Policy rate (ECB deposit facility)", ("ecb:FM/D.U2.EUR.4F.KR.DFR.LEV", "bis:WS_CBPOL/D.XM"), _BANK)
add("EA", "policy.mro", "ECB main refinancing rate", "ecb:FM/D.U2.EUR.4F.KR.MRR_RT.LEV", _BANK)
add("EA", "policy.mlf", "ECB marginal lending facility", "ecb:FM/D.U2.EUR.4F.KR.MLFR.LEV", _BANK)
add("US", "policy.lower", "Federal funds target range, lower limit", "nyfed:effr/targetRateFrom", _BANK)
add("US", "policy.upper", "Federal funds target range, upper limit", "nyfed:effr/targetRateTo", _BANK)
add("US", "iorb", "Interest on reserve balances", "frb:PRATES/RESBM_N.D", _BANK)
add("US", "discount_rate", "Discount window, primary credit", "frb:H15/RIFSRP_F02_N.B", _BANK)
add("UA", "policy", "Policy rate (key rate)", "nbu:KEY_PolicyRate", _BANK)
add("AL", "policy", "Policy rate (repo rate)", "bankofalbania:repo", _BANK)
add("TW", "policy", "Policy rate (discount rate)", "cbctw:discount", _BANK)
add("IN", "policy", "Policy rate (repo rate)", ("rbi:Policy Repo Rate", "bis:WS_CBPOL/D.IN"), _BANK, "1w", note="The BIS value of this country is months late.")
add("IL", "policy", "Policy rate", "bis:WS_CBPOL/M.IL", _BANK, "1m")
_IMF = "The IMF gets this rate from the central bank. Delay: two to four months."
add("NG", "policy", "Policy rate (monetary policy rate)", "cbn:mpr", _BANK, "1m", note="The IMF is not a second source: it shows 27.0 for February to April 2026, but the bank had 26.5.")
add("MA", "policy", "Policy rate (key rate)", ("imf:IMF.STA,MFS_IR/MAR.DISR_RT_PT_A_PT.M", "bis:WS_CBPOL/M.MA"), _BANK, "1m", note=_IMF)
for _g in "AM AO AZ BY CR DZ GE GH GT HN JO MD MN MU NP QA".split():
    add(_g, "policy", "Policy rate", f"imf:IMF.STA,MFS_IR/{GEO[_g].iso3}.{'DISR' if _g == 'DZ' else 'MFS166'}_RT_PT_A_PT.M", _BANK, "1m", note=_IMF)

for _n in (1, 2, 3):
    add("US", f"sofr.implied.q{_n}", f"Mean SOFR implied by futures options, quarterly window {_n}", f"atlantafed_mpt:Rate: mean/{_n}", "Money markets",
        note="Atlanta Fed model. Each window runs between two consecutive quarterly futures dates.")
for _what, _name, _key in (("hike", "Chance of a policy rate above the present range, next quarter", "Prob: hike/1"), ("cut", "Chance of a policy rate below the present range, next quarter", "Prob: cut/1"),
                           ("1y", "Policy rate that the market expects in about one year", "Rate: mean/4")):
    SERIES.append(S(f"exp.us.policy.{_what}", _name, "%", "1d", "last", _BANK, "US", f"atlantafed_mpt:{_key}", note="Options on SOFR futures (Atlanta Fed). A window is three months between two futures dates."))

# balance sheets: those of the Federal Reserve (us.cb_assets) and of the Eurosystem (ea.cb_assets) are in the modules us and europe
_AREA = {"EA": "XM"}       # the code of the BIS
_SHEET = dict(JP="JPY", GB="GBP", CH="CHF", CN="CNY", CA="CAD", AU="AUD", NZ="NZD", SE="SEK", NO="NOK", DK="DKK", PL="PLN", CZ="CZK", HU="HUF", TR="TRY", IL="ILS", SA="SAR",
              IN="INR", KR="KRW", ID="IDR", TH="THB", SG="SGD", HK="HKD", BR="BRL", MX="MXN", ZA="ZAR")
for _g, _cur in _SHEET.items():
    add(_g, "cb_assets", "Total assets of the central bank", f"bis:WS_CBTA/M.{_g}.B.XDC.{_cur}.B", _BANK, "1m", f"{_cur} bn", note="The BIS publishes this two to five months after the month.")
for _g in ("US", "EA", *_SHEET):
    add(_g, "cb_assets_gdp", "Total assets of the central bank", f"bis:WS_CBTA/A.{_AREA.get(_g, _g)}.B.XDF_R_B1GQ._Z.B", _BANK, "1y", "% of GDP")

# ================================================================ money markets
_MONEY = "Money markets"
for _what, _name, _ref in (
        ("sofr", "SOFR, secured overnight rate", "nyfed:sofr/percentRate"), ("sofr.30d", "SOFR, 30-day average", "nyfed:sofrai/average30day"),
        ("sofr.90d", "SOFR, 90-day average", "nyfed:sofrai/average90day"), ("effr", "Federal funds effective rate", ("nyfed:effr/percentRate", "frb:H15/RIFSPFF_N.D")),
        ("obfr", "Overnight bank funding rate", "nyfed:obfr/percentRate"), ("tgcr", "Tri-party general collateral rate", "nyfed:tgcr/percentRate"),
        ("sofr.p99", "SOFR, 99th percentile of trades", "nyfed:sofr/percentPercentile99")):
    add("US", _what, _name, _ref, _MONEY)
for _what, _name, _ref in (
        ("cp.nonfin", "Commercial paper, AA nonfinancial, 90 days", "frb:CP/RIFSPPNAAD90_N.B"), ("cp.fin", "Commercial paper, AA financial, 90 days", "frb:CP/RIFSPPFAAD90_N.B"),
        ("cp.a2p2", "Commercial paper, A2/P2 nonfinancial, 90 days", "frb:CP/RIFSPPNA2P2D90_N.B"), ("cp.abcp", "Asset-backed commercial paper, AA, 90 days", "frb:CP/RIFSPPAAAD90_N.B")):
    add("US", _what, _name, _ref, _MONEY, "1w", note="Daily rate, but there is no rate on days with few trades.")
add("US", "prime", "Bank prime loan rate", "frb:H15/RIFSPBLP_N.B", _MONEY, note="The Federal Reserve publishes this rate about two weeks late.")
add("US", "sofr.volume", "SOFR, volume of trades", "nyfed:sofr/volumeInBillions", _MONEY, unit="USD bn")
add("US", "effr.volume", "Federal funds, volume of trades", "nyfed:effr/volumeInBillions", _MONEY, unit="USD bn")
add("US", "rrp", "Fed reverse repo facility, amount accepted", "nyfed:reverserepo/totalAmtAccepted", _MONEY, unit="USD")
add("US", "srf", "Fed standing repo operations, amount accepted", "nyfed:repo/totalAmtAccepted", _MONEY, unit="USD")
add("US", "cp.outstanding", "Commercial paper outstanding", "frb:CP/DTBSPCK.WW", _MONEY, "1w", "USD mn", adj="SA")

add("EA", "estr", "€STR, unsecured overnight rate", "ecb:EST/B.EU000A2X2A25.WT", _MONEY)
add("EA", "estr.volume", "€STR, volume of trades", "ecb:EST/B.EU000A2X2A25.TT", _MONEY, unit="EUR mn")
add("EA", "estr.3m", "€STR, compounded 3-month average", "ecb:EST/B.EU000A2QQF32.CR", _MONEY)
add("EA", "estr.12m", "€STR, compounded 12-month average", "ecb:EST/B.EU000A2QQF57.CR", _MONEY)
for _what, _name, _bde, _bub in (("1w", "1 week", "BAS", "W01"), ("1m", "1 month", "BAC", "M01"), ("3m", "3 months", "BAD", "M03"), ("6m", "6 months", "BAE", "M06"), ("12m", "12 months", "BAF", "M12")):
    add("EA", f"euribor.{_what}", f"EURIBOR, {_name}", (f"bde:ti_1_7/D_DN{_bde}172", f"bundesbank:BBIG1/D.D0.EUR.MMKT.EURIBOR.{_bub}.BID._Z"), _MONEY,
        note="Fixing of EMMI. Two central banks republish it.")

for _g, _what, _name, _ref in (
        ("GB", "sonia", "SONIA, unsecured overnight rate", "boe:iadb/IUDSOIA"), ("JP", "tona", "TONA, overnight call rate", "boj:FM01/STRDCLUCON"),
        ("CA", "corra", "CORRA, overnight repo rate", "boc:AVG.INTWO"),
        ("CH", "saron", "SARON, overnight repo rate", "snb:snbgwdzid/SARON"),
        ("NO", "nowa", "NOWA, overnight rate", "norgesbank:SHORT_RATES/B.NOWA.ON.R"), ("HU", "hufonia", "HUFONIA, overnight rate", "mnb:hufonia/rate"),
        ("HU", "ibor3m", "3-month interbank rate (BUBOR)", "mnb:bubor/3m"), ("RU", "ruonia", "RUONIA, overnight rate", "cbr:RuoniaXML/ruo"),
        ("BR", "selic", "Selic, effective overnight rate", "bcb:1178"), ("AR", "tamar", "TAMAR, rate of large time deposits", "bcra:44"),
        ("AR", "repo", "Overnight repo rate between banks", "bcra:150"),
        ("HK", "hibor.on", "HIBOR, overnight", "hkma:daily-monetary-statistics/daily-figures-interbank-liquidity/hibor_overnight"),
        ("HK", "hibor.1m", "HIBOR, 1 month", "hkma:daily-monetary-statistics/daily-figures-interbank-liquidity/hibor_fixing_1m")):
    add(_g, _what, _name, _ref, _MONEY)
add("IN", "call_rate", "Overnight call rate", "rbi:Call Money Rate", _MONEY, "1w")
add("JP", "ibor3m", "3-month call rate", "boj:FM02/STRDCLUC3M", _MONEY, "1w", note="Daily rate, but there is no rate on days without trades.")
_OECD = "oecd:OECD.SDD.STES,DSD_STES@DF_FINMARK/{}.M.{}.PA._Z._Z._Z._Z.N"
add("AU", "aonia", "Overnight cash rate, month average", _OECD.format("AUS", "IRSTCI"), _MONEY, "1m", agg="avg")
for _g in ("CZ", "PL", "RO"):       # the OECD has a different rate for Romania
    add(_g, "ibor3m", "3-month interbank rate, month average", [f"eurostat:irt_st_m?int_rt=IRT_M3&geo={_g}"] + [_OECD.format(GEO[_g].iso3, "IR3TIB")] * (_g != "RO"), _MONEY, "1m", agg="avg")
for _g in "AU CA CH CL CN CO DK IL KR MX NO NZ SE ZA".split():
    add(_g, "ibor3m", "3-month interbank rate, month average", _OECD.format(GEO[_g].iso3, "IR3TIB"), _MONEY, "1m", agg="avg")

# ================================================================ government bonds
_BOND = "Bonds"


def bond(geo, years, refs, freq="1d", kind="Government bond yield", what="y{}", **kw):
    """years: 10 or '3m'"""
    text = f"{years[:-1]} months" if isinstance(years, str) else f"{years} year{'s' * (years > 1)}"
    add(geo, what.format(years), f"{kind}, {text}", refs, _BOND, freq, **kw)


_H15 = {"1m": "CM01", "3m": "CM03", "6m": "CM06"} | {n: f"CY{n:02d}" for n in (1, 2, 3, 5, 7, 10, 20, 30)}
for _n, _col in (("1m", "1 Mo"), ("2m", "2 Mo"), ("3m", "3 Mo"), ("4m", "4 Mo"), ("6m", "6 Mo"), *((n, f"{n} Yr") for n in (1, 2, 3, 5, 7, 10, 20, 30))):
    bond("US", _n, (f"ustreasury:yield_curve/{_col}", *([f"frb:H15/RIFLGF{_H15[_n]}_N.B"] if _n in _H15 else [])), note="Par yield, constant maturity")
for _n in (5, 7, 10, 20, 30):
    bond("US", _n, (f"ustreasury:real_yield_curve/{_n} YR", f"frb:H15/RIFLGFCY{_n:02d}_XII_N.B"), kind="Real yield (TIPS)", what="real.y{}")
_STAFF = "Model of Federal Reserve staff, new data once in a week. It is not an official release."
add("US", "bei.5y5y", "Inflation compensation, 5 years in 5 years", "fedcurves:feds200805/BKEVEN5F05", _BOND, note=_STAFF)
for _n in (2, 5, 10, 20):
    add("US", f"bei.fwd{_n}", f"Instantaneous forward inflation compensation in {_n} years", f"fedcurves:feds200805/BKEVENF{_n:02d}", _BOND,
        note="Continuously compounded. Includes inflation risk and liquidity premiums. " + _STAFF)
add("US", "real.5y5y", "Real forward rate, 5 years in 5 years", "fedcurves:feds200805/TIPS5F5", _BOND, note=_STAFF)
for _n in (1, 4, 9):
    add("US", f"fwd.{_n}y1y", f"Forward rate, 1 year in {_n} year{'s' * (_n > 1)}", f"fedcurves:feds200628/SVEN1F{_n:02d}", _BOND, note=_STAFF)
add("US", "term_premium.y10", "Term premium, 10 years (model of the New York Fed)", "nyfed:acm/ACMTP10", _BOND)
add("US", "term_premium.y2", "Term premium, 2 years (model of the New York Fed)", "nyfed:acm/ACMTP02", _BOND)
add("US", "term_premium_kw.y10", "Term premium, 10 years (Kim-Wright model)", "fedcurves:feds200533/THREEFYTP1000.B", _BOND, note=_STAFF)

_YC = "ecb:YC/B.U2.EUR.4F.{}.SV_C_YM.{}"
for _n in ("3m", "6m", 1, 2, 3, 5, 7, 10, 15, 20, 30):
    _m = _n.upper() if isinstance(_n, str) else f"{_n}Y"
    _refs = [_YC.format("G_N_A", f"SR_{_m}")] + [f"eurostat:irt_euryld_d?yld_curv=SPOT_RT&maturity=Y{_n}&bonds=CGB_EA_AAA&geo=EA"] * (_n in (2, 10))
    bond("EA", _n, _refs, kind="Yield of AAA government bonds", note="Spot curve")
for _n in (2, 5, 10, 30):
    bond("EA", _n, _YC.format("G_N_C", f"SR_{_n}Y"), kind="Yield of all government bonds", what="y{}.all", note="Spot curve")
for _n in (1, 2, 3, 5, 7, 10, 15, 20):
    add("US", f"fwd.{_n}y", f"Instantaneous Treasury forward rate in {_n} year{'s' * (_n > 1)}", f"fedcurves:feds200628/SVENF{_n:02d}", _BOND, note=_STAFF)
    add("EA", f"fwd.{_n}y", f"Forward rate in {_n} year{'s' * (_n > 1)} (AAA government bonds)", _YC.format("G_N_A", f"IF_{_n}Y"), _BOND, note="Instantaneous forward rate")

_BUND = {2: "A610.000000WT0202", 5: "A620.000000WT0505", 7: "A607.000000WT7070", 10: "A630.000000WT1010", 15: "A615.000000WT1515", 20: "A612.000000WT2020", 30: "A640.000000WT3030"}
for _n in (1, 3):
    bond("DE", _n, f"bundesbank:BBSIS/D.I.ZST.ZI.EUR.S1311.B.A604.R0{_n}XX.R.A.A._Z._Z.A", note="Spot curve.")
for _n, _code in _BUND.items():
    bond("DE", _n, [f"bundesbank:BBSSY/D.REN.EUR.{_code}.A"] + ["bde:si_1_2/DPUDNBBN308"] * (_n == 10), tol=0.02, note="Yield of the current bond")
for _n, _code in ((2033, "A630.DE0001030583"), (2046, "A640.DE0001030575")):
    add("DE", f"real.{_n}", f"Real yield, federal bond linked to inflation, due April {_n}", f"bundesbank:BBSSY/D.REN.EUR.{_code}.A", _BOND,
        note=f"Linked to consumer prices of the euro area without tobacco. The yield of a nominal bond (de.y{7 if _n == 2033 else 20}) minus this yield is the inflation that the market expects.")
_WEEK = " The Bank of England publishes it about one week late."
for _n in (1, 2, 3, 5, 7, 10, 15, 20, 30):
    bond("GB", _n, f"boe:spot/{_n}", note="Spot curve." + _WEEK)
for _n, _c in ((5, "S"), (10, "M"), (20, "L")):
    bond("GB", _n, f"boe:iadb/IUD{_c}RZC", kind="Real yield (index-linked gilts)", what="real.y{}", note="Against the retail price index." + _WEEK)
    bond("GB", _n, f"boe:iadb/IUD{_c}IZC", kind="Implied inflation", what="bei.y{}", note="Retail price index." + _WEEK)
for _n in (1, 2, 3, 5, 7, 10, 20, 30, 40):
    bond("JP", _n, f"mofjp:{_n}Y")
for _g, _code in (("FR", "FRGVB10Y"), ("NL", "NLGVB10Y"), ("FI", "FIGVB10Y"), ("DK", "DKGVB10Y"), ("SE", "SEGVB10YC")):
    bond(_g, 10, f"riksbank:{_code}")
for _n, _c in ((3, 203), (5, 205), (10, 210), (30, 230)):
    bond("IT", _n, f"bdi:BMK0200/MFN_BMK.D.020.922.0.EUR.{_c}", note="Banca d'Italia publishes the daily yields once in a month.")
for _n, _c in ((1, "DPUDTES00U7"), (3, "DPUG0B1F0ZN"), (5, "DPUG0B1F0ZO"), (10, "DPUG0B1F0ZP"), (30, "DPUG0B1F0ZR")):
    bond("ES", _n, f"bde:si_1_2/{_c}")
for _n, _c in ((2, 12099454), (5, 12099457), (10, 12099459)):
    bond("PT", _n, f"bpstat:26/690b7b36fd36c0dbe249c48cbbc39524/{_c}", note="The bank publishes the daily yields once in a week.")
for _n in (2, 5, 10, 30):
    bond("BE", _n, f"nbb:DF_IROLOBE2/D.{_n}Y.F", note="Reference rate of linear bonds")
add("AT", "yavg", "Average yield of government bonds", "oenb:VDBZIUDRB/24/D", _BOND, note="Weighted by outstanding amounts, longer than one year. New data once in a week.")
for _n in (3, 5, 7, 10):
    bond("NO", _n, f"norgesbank:GOVT_GENERIC_RATES/B.{_n}Y.GBON")
for _n, _m in (("3m", "3M"), (1, "12M")):
    bond("NO", _n, f"norgesbank:GOVT_GENERIC_RATES/B.{_m}.TBIL", kind="Treasury bill yield")
for _n, _m in (("3m", "0.25"), (1, "1"), (2, "2"), (5, "5"), (10, "10"), (20, "20")):
    bond("RU", _n, f"cbrcurve:{_m}", note="Zero coupon curve of rouble bonds")

_CRITERION = "Month average. The series of the Maastricht convergence criterion."
_MCBY = "eurostat:irt_lt_mcby_m?int_rt=MCBY&geo={}"
for _g in "AT BG CY EE GR HR IE LT LU LV MT SI SK".split():
    bond(_g, 10, (f"ecb:IRS/M.{_g}.L.L40.CI.0000.EUR.N.Z", _MCBY.format(eurostat(_g))), "1m", agg="avg", note=_CRITERION)
for _g in ("CZ", "PL", "RO"):       # the ECB needs one slow request for each currency
    bond(_g, 10, (_MCBY.format(_g), _OECD.format(GEO[_g].iso3, "IRLT")), "1m", agg="avg", note=_CRITERION)
add("EA", "y10.avg", "Government bond yield, 10 years, average of the members", "ecb:IRS/M.U2.L.L40.CI.0000.EUR.N.Z", _BOND, "1m", agg="avg", note="Weighted by GDP")
for _n in ("3m", 1, 3, 5, 10, 20):
    _refs = [f"mnb:benchmark/{_n if isinstance(_n, str) else f'{_n}y'}"] + [_MCBY.format("HU")] * (_n == 10)
    bond("HU", _n, _refs, "1m", tol=0.1, note="Benchmark of the debt agency at the end of the month. The value of the second source is a month average.")
for _n in (2, 10):
    add("HU", f"swap.y{_n}", f"Interest rate swap, {_n} years (BIRS)", f"mnb:birs/{_n}y", _BOND)
for _n, _row in (("3m", "91-Day Treasury Bill"), (1, "364-Day Treasury Bill"), (10, "10-Year G-Sec")):
    bond("IN", _n, f"rbi:{_row}", "1w")
for _n, _v in (("3m", "V80691303"), ("6m", "V80691304"), (1, "V80691305")):
    bond("CA", _n, f"boc:{_v}", "1w", kind="Treasury bill yield", note="Average yield of the auctions")
_BDE = {"CA": ("302", 0.06), "KR": ("3KRW", 0.02)}       # second source with its tolerance: not always the same bond
for _g in "AU CA CH CL CO IL KR MX NZ ZA".split():
    _code, _tol = _BDE.get(_g, ("", 0.005))
    bond(_g, 10, [_OECD.format(GEO[_g].iso3, "IRLT")] + [f"bde:be2635/D_1NBBN{_code}"] * bool(_code), "1m", agg="avg", tol=_tol, note="Month average")
bond("CN", 10, ("bde:be2635/D_1NBBN3CNY", _OECD.format("CHN", "IRLT")), "1m", agg="avg", tol=0.05, note="Month average")
bond("BR", 10, "bde:be2635/D_1NBBN3BRL", "1m", agg="avg", note="Month average")
for _g in "MY TH".split():
    bond(_g, 10, f"imf:IMF.STA,MFS_IR/{GEO[_g].iso3}.S13BOND_RT_PT_A_PT.M", "1m", agg="avg", note="Month average. " + _IMF)

# auctions: the last auction of the month
for _n, _type in ((2, "Note"), (3, "Note"), (5, "Note"), (7, "Note"), (10, "Note"), (20, "Bond"), (30, "Bond")):
    add("US", f"auction.y{_n}.cover", f"Treasury auction, {_n} years: bids for each dollar sold", f"treasurydirect:{_type}/{_n}-Year/bidToCoverRatio", _BOND, "1m", "ratio")
add("US", "auction.tips10.cover", "Treasury auction, 10-year TIPS: bids for each dollar sold", "treasurydirect:TIPS/10-Year/bidToCoverRatio", _BOND, "1m", "ratio")
for _n, _type in ((2, "Schatz"), (5, "Bobl"), (10, "Bund"), (30, "Bund")):
    add("DE", f"auction.y{_n}.cover", f"Federal auction, {_n} years: bids for each euro sold", f"finanzagentur:{_type}/{_n} Y/ratio", _BOND, "1m", "ratio")

# ================================================================ credit
_CREDIT = "Credit"
for _n in (2, 5, 10, 30):
    add("US", f"corp.y{_n}", f"Yield of high quality corporate bonds, {_n} years", f"ustreasury:hqm/{_n} Years", _CREDIT, "1m", agg="avg", note="Issuers rated AAA, AA and A. Par yield, month average.")
add("US", "gz_spread", "Corporate bond spread (Gilchrist-Zakrajsek)", "fednotes:ebp/gz_spread", _CREDIT, "1m", "percentage points", agg="avg")
add("US", "ebp", "Excess bond premium", "fednotes:ebp/ebp", _CREDIT, "1m", "percentage points", agg="avg", note="The part of the corporate spread that default risk does not explain")
_UMR = "bundesbank:BBSIS/D.I.UMR.RD.EUR.{}.A.A.R.A.A._Z._Z.A"
add("DE", "yield.corp", "Average yield of corporate bonds", _UMR.format("X2000.B"), _CREDIT, note="Bonds in circulation of German issuers")
add("DE", "yield.pfandbrief", "Average yield of mortgage covered bonds", "bundesbank:BBSIS/D.I.UMR.RD.EUR.MFISX.B.X100.A.R.A.A._Z._Z.A", _CREDIT, note="Bonds in circulation of German issuers")
add("DE", "yield.public", "Average yield of public bonds", _UMR.format("S13.B"), _BOND, note="Bonds in circulation of German issuers: the base for the corporate spread")

_SURVEY = "Net share of banks. The survey is about the past three months."
for _what, _name, _code in (
        ("ci_large", "Tighter standards, loans to large companies", "SUBLPDCILS"), ("ci_small", "Tighter standards, loans to small companies", "SUBLPDCISS"),
        ("ci_demand", "Stronger demand, loans to large companies", "SUBLPDCILD"), ("cre", "Tighter standards, commercial property", "SUBLPDRCSN"),
        ("cre_build", "Tighter standards, construction and land", "SUBLPDRCSC"), ("cre_multi", "Tighter standards, apartment buildings", "SUBLPDRCSM"),
        ("house", "Tighter standards, mortgages", "SUBLPDHMSE"), ("house_demand", "Stronger demand, mortgages", "SUBLPDHMDE"),
        ("cards", "Tighter standards, credit cards", "SUBLPDCLCS"), ("auto", "Tighter standards, car loans", "SUBLPDCLAS")):
    add("US", f"sloos.{_what}", _name, f"frb:SLOOS/{_code}_N.Q", _CREDIT, "1q", agg="avg", note=_SURVEY)
_LOANS = {"all": ("all loans", "", ""), "ci": ("loans to companies", "B", ""), "consumer": ("consumer loans", "C", ""), "cards": ("credit cards", "CC", ""),
          "house": ("mortgages", "SS", "_XDO"), "cre": ("commercial property", "SX", "_XDO")}
for _what, (_name, _c, _dom) in _LOANS.items():
    add("US", f"delinquency.{_what}", f"Delinquency rate, {_name}", f"frb:CHGDEL/STFBQD{_c}%STFBAIL{_c}_XEOP{_dom}_MA.Q", _CREDIT, "1q", agg="avg", adj="SA", note="All commercial banks")
    if _what != "house":
        add("US", f"chargeoff.{_what}", f"Charge-off rate, {_name}", f"frb:CHGDEL/STFBQC{_c}%STFBAIL{_c}{_dom}_MA.Q", _CREDIT, "1q", agg="avg", adj="SA", note="All commercial banks, at an annual rate")
for _what, _name, _code in (
        ("credit", "Bank credit", "B1001"), ("loans", "Loans and leases", "B1020"), ("ci", "Loans to companies", "B1023"), ("cre", "Commercial property loans", "B3219"),
        ("house", "Residential property loans", "B1221"), ("consumer", "Consumer loans", "B1029"), ("cards", "Credit card loans", "B1247"),
        ("nonbank", "Loans to nonbank financial companies", "B1030"), ("treasuries", "Treasury and agency securities", "B1003"), ("deposits", "Deposits", "B1058"), ("cash", "Cash assets", "B1048")):
    add("US", f"banks.{_what}", f"{_name}, commercial banks", f"frb:H8/{_code}NCBA", _CREDIT, "1w", "USD mn", adj="SA")

for _what, _name, _code in (("cards", "credit cards, all accounts", "RIFSPBCICC"), ("cars", "new cars, 60 months", "RIFLPBCIANM60"), ("personal", "personal loans, 24 months", "RIFLPBCIPLM24")):
    add("US", f"loan_rate_{_what}", f"Interest rate of banks, {_name}", f"frb:G19/{_code}_N.M", _CREDIT, "1q", agg="avg", adj="NSA", note="The Federal Reserve asks the banks in February, May, August and November.")

_BIS = "The BIS publishes this about five months after the end of the quarter."
for _g in "US EA CN JP GB DE FR IT ES NL BE AT PT GR IE FI LU CH SE NO DK CZ HU PL TR RU CA AU NZ KR IN ID MY TH SG HK BR MX CL CO AR ZA SA IL".split():
    _a = _AREA.get(_g, _g)
    add(_g, "credit_gap", "Credit to GDP, gap to the trend", f"bis:WS_CREDIT_GAP/Q.{_a}.P.A.C", _CREDIT, "1q", "percentage points", note="Private sector. More than 10 is a sign of bank stress. " + _BIS)
    add(_g, "credit_hh", "Debt of households", f"bis:WS_TC/Q.{_a}.H.A.M.770.A", _CREDIT, "1q", "% of GDP", note=_BIS)
    add(_g, "credit_firms", "Debt of nonfinancial companies", f"bis:WS_TC/Q.{_a}.N.A.M.770.A", _CREDIT, "1q", "% of GDP", note=_BIS)
for _g in "US CN JP GB DE FR IT ES NL BE PT FI CH SE NO DK CZ HU PL TR RU CA AU KR IN ID MY TH HK BR MX ZA".split():
    add(_g, "dsr", "Debt service, private sector", f"bis:WS_DSR/Q.{_g}.P", _CREDIT, "1q", "% of income", agg="avg", note=_BIS)
for _g in "US JP GB DE FR IT ES NL BE PT FI SE NO DK CA AU KR".split():
    add(_g, "dsr_hh", "Debt service, households", f"bis:WS_DSR/Q.{_g}.H", _CREDIT, "1q", "% of income", agg="avg", note=_BIS)

# sovereign ratings: Moody's for the world map, all three agencies for the countries of the ratings table
_EUROPE = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK AL BA ME MK RS XK CH GB IS NO MD TR UA"
_WORLD = "US CA MX AR BR CL CO PE AE CN EG HK ID IL IN JP KR KZ MY PH PK SA SG TH TW VN AO ET GH KE MA NG ZA AU NZ"
_MAP = ("AM AZ BD BH BJ BO BW BY CD CI CM CR DO EC GA GE GT HN IQ JM JO KG KH KW LA LB LK ML MN MU MZ NA NE NI OM PA PG PY QA RW SN SV TG TJ TN TT TZ "
        "UG UY UZ ZM")
_AGENCIES = (("moodys", "Moody's", f"{_EUROPE} {_WORLD} {_MAP}", "MK XK"), ("sp", "S&P", f"{_EUROPE} {_WORLD}", "AE AO EE PT SA XK"),
             ("fitch", "Fitch", f"{_EUROPE} {_WORLD}", "AL BA ES IS IT MD ME MK PT"))
for _id, _agency, _countries, _none in _AGENCIES:
    for _g in _countries.split():
        if _g not in _none.split():
            add(_g, f"rating.{_id}", f"Sovereign rating, {_agency}", f"esma:{_id}/{_g}", _CREDIT, "1m", "grade (21 = AAA, 12 = BBB-, 0 = default)",
                note="Long-term, foreign currency. The agency publishes a letter: the number is its place in the list of grades.")

# ================================================================ rates that the market expects
for _id, _what in (("mpt", "mean"), ("mpt25", "25th percentile"), ("mpt75", "75th percentile")):
    FORECASTS.append(F(f"us.policy.{_id}", "us.policy", "level", "1q", "market", f"Options on SOFR futures, {_what} (Atlanta Fed)", f"atlantafed_mpt:Rate: {_what}/path"))
FORECASTS.append(F("gb.policy.ois", "gb.policy", "level", "1m", "market", "Overnight index swaps on SONIA (Bank of England)", "boe:ois/path"))
FORECASTS.append(F("ea.policy.fwd", "ea.policy", "level", "1q", "market", "Forward rates of AAA government bonds (ECB)", "ecbfwd:path"))
