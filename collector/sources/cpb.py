"""CPB World Trade Monitor, one workbook each month. Key: SHEET/CODE, for example trade_out/tgz_w1_qnmi_sn (volume of world trade) and
inpro_out/ipz_w1_qnmi_sp (world industrial production). Areas: w1 world, i1 advanced, d1 emerging, us, e6 euro area, jp, cn,
a5 emerging Asia without China, l1 Latin America, f3 Africa and Middle East. All codes are in column C of the sheets."""
import io
import re

import openpyxl

from ..periods import parse

SITE = "https://www.cpb.nl"
PAGE = SITE + "/en/worldtrademonitor/latest"


def page(key):
    return PAGE


def fetch(keys, net):
    link = SITE + re.search(r'href="(?:https://www\.cpb\.nl)?(/[^"]+\.xlsx)"', net.text(PAGE))[1]
    book = openpyxl.load_workbook(io.BytesIO(net.get(link)), read_only=True, data_only=True)
    out = {k: LookupError("no data for this key") for k in keys}
    for sheet in {k.split("/")[0] for k in keys}:
        book[sheet].reset_dimensions()
        months = None
        for r in book[sheet].iter_rows(values_only=True):
            if not months and any(re.fullmatch(r"\d{4}m\d\d", str(c)) for c in r):
                months = [parse(c.upper()) if re.fullmatch(r"\d{4}m\d\d", str(c)) else None for c in r]
            elif months and len(r) > 2 and f"{sheet}/{r[2]}" in out:
                out[f"{sheet}/{r[2]}"] = [(m, float(v)) for m, v in zip(months, r) if m and isinstance(v, (int, float))]
    return out
