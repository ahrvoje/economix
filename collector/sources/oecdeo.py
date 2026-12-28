"""OECD Economic Outlook (June and December), through the adapter oecd. Key: AREA.MEASURE.FREQUENCY, for example HRV.GDPV_ANNPCT.A.
Measures: GDPV_ANNPCT real GDP growth (quarters: annual rate), CPI_YTYPCT and CPIH_YTYPCT (HICP) inflation, PCORE_YTYPCT and PCOREH_YTYPCT core,
UNR unemployment, IRS and IRL short and long interest rate. EA17 is the euro area, W the world."""
import datetime as dt
import html
import re

from . import oecd

FLOW = "OECD.ECO.MAD,DSD_EO@DF_EO,/"
ABOUT = "https://sdmx.oecd.org/public/rest/dataflow/OECD.ECO.MAD/DSD_EO@DF_EO/latest"


def page(key):
    return oecd.page(FLOW + key)


def fetch(keys, net):
    got = oecd.fetch([FLOW + k for k in keys], net)
    return {k: got[FLOW + k] for k in keys}


def vintages(keys, net):
    """The description of the data starts with the edition, for example December 2026."""
    edition = re.search(r"([A-Z][a-z]+ 20\d\d) - The OECD Economic Outlook", html.unescape(net.text(ABOUT)))[1]
    return dict.fromkeys(keys, dt.datetime.strptime(edition, "%B %Y").date())
