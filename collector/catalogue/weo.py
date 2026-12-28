"""IMF World Economic Outlook for all countries: the yearly base of the world maps, and the official forecasts."""
from ..geo import GEO
from ..model import F, S

_CODES = {"WORLD": "G001", "ADV": "G110", "EMG": "G200", "EA": "G163"}
_WHAT = {
    "gdp_growth": ("NGDP_RPCH", "Real GDP growth", "%", "Economic activity"),
    "inflation": ("PCPIPCH", "Consumer price inflation, year average", "%", "Inflation"),
    "unemp": ("LUR", "Unemployment rate", "%", "Economic activity"),
    "debt": ("GGXWDG_NGDP", "Government gross debt", "% of GDP", "Public finance"),
    "balance": ("GGXCNL_NGDP", "Government balance", "% of GDP", "Public finance"),
    "current_account": ("BCA_NGDPD", "Current account balance", "% of GDP", "Economic activity"),
    "gdp_usd": ("NGDPD", "GDP at current prices", "USD", "Economic activity"),
    "gdp_pc_ppp": ("PPPPC", "GDP per person, purchasing power parity, IMF estimate", "international dollars", "Economic activity"),
}
# Not in the WEO database: complete countries, then single indicators
_NONE = set("AS BM CU CW FO GL GU IM KP KY MC MF MP NC PF PS SX TC VG VI XK".split())
_MISSING = {
    "balance": set("WORLD".split()),
    "current_account": set("PR WORLD".split()),
    "debt": set("MO SO VE WORLD YE".split()),
    "gdp_pc_ppp": set("EA WORLD".split()),
    "unemp": set("AE AF AG AO BD BF BI BJ BW CD CF CG CI CM DJ DM EMG ER ET FM GA GD GH GM GN GQ GT GW GY HT IQ KE KH KI KM KN KW LA LC LR LS LY ME MG MH ML MM MR MV MW MZ NA NE NP NR OM PG PW QA RW SB SL SN SO SS SZ TD TG TL TM TO TV TZ UG VC VU WORLD WS YE ZM ZW".split()),
}
SERIES, FORECASTS = [], []
for _g, _geo in GEO.items():
    _code = _CODES.get(_g) or _geo.iso3
    if _code and _g not in _NONE:
        for _k, (_ind, _name, _unit, _topic) in _WHAT.items():
            if _g in _MISSING.get(_k, ()):
                continue
            _ref = f"imf:IMF.RES,WEO/{_code}.{_ind}.A"
            SERIES.append(S(f"{_g.lower()}.weo.{_k}", _name, _unit, "1y", "last", _topic, _g, _ref))
            FORECASTS.append(F(f"{_g.lower()}.weo.{_k}.imf", f"{_g.lower()}.weo.{_k}", "level", "1y", "official", "IMF World Economic Outlook", _ref))
