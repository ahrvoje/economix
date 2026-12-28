"""Richmond Fed, surveys of companies in the Fifth District. Key: a column of one of the two workbooks (balance of answers), for example
sa_mfg_composite (manufacturers, seasonally adjusted) and sa_svc_revs_sales_c (sales of service companies, seasonally adjusted)."""
import datetime as dt
import io

import openpyxl

from ..net import each

SITE = "https://www.richmondfed.org/"
URL = SITE + "-/media/RichmondFedOrg/region_communities/regional_data_analysis/regional_economy/surveys_of_business_conditions/{}_historicaldata.xlsx"


def page(key):
    return SITE + "region_communities/regional_data_analysis/business_surveys/" + ("non-manufacturing" if "_svc_" in key else "manufacturing")


def fetch(keys, net):
    def one(k):
        data = net.get(URL.format("non-manufacturing/data/nmf" if "_svc_" in k else "manufacturing/data/mfg"))
        rows = list(openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
        col = rows[0].index(k)
        return sorted((r[0].date(), float(r[col])) for r in rows[1:] if isinstance(r[0], dt.datetime) and isinstance(r[col], int | float))
    return each(keys, one, 2)
