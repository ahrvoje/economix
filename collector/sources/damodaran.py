"""Aswath Damodaran (NYU Stern), implied equity risk premium of the S&P 500 at the start of each month from 2008-09.
Key: name of a column with percent values, for example ERP (T12 m with sustainable payout), the number that the author shows first."""
import datetime as dt
import io

import openpyxl

from ..net import each

FILE = "https://pages.stern.nyu.edu/~adamodar/pc/implprem/ERPbymonth.xlsx"


def page(key):
    return "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/home.htm"


def fetch(keys, net):
    head, *rows = openpyxl.load_workbook(io.BytesIO(net.get(FILE)), read_only=True, data_only=True)["Historical ERP"].iter_rows(values_only=True)

    def one(k):       # the cells have a percent format: 0.0397 is shown as 3.97%
        i = head.index(k)
        return sorted((r[0].date(), round(r[i] * 100, 6)) for r in rows if isinstance(r[0], dt.datetime) and r[i] is not None)
    return each(keys, one, 1)
