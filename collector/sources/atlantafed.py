"""Atlanta Fed workbooks. Keys:
history/GDP Nowcast (GDPNow estimate by the day on which it was made, % a year) and quarter/GDP Nowcast (latest estimate, placed at its quarter;
    also the parts of GDP, for example quarter/Equipment);
MonthlyLevels/HST@USECON, InventoryRaw/NRS_USECON, ConsMonthlyLevels/NRSV2_USECON: monthly data that go into GDPNow, by sheet and ticker.
    They come from public statistics (Census Bureau, BEA, BLS, Fed). Do not use the ISM and oil rows: those have other owners;
sticky/Core Sticky CPI, 12mo (also Sticky CPI, Flexible CPI; without '12mo' it is the monthly change); wages/Overall and other columns of the Wage
Growth Tracker; costs/Question 4/Mean (unit costs that firms expect for the next year, %); affordability/Affordability Index (100 = a median
household can afford a median house)."""
import datetime as dt
import io
import re

import openpyxl

from ..net import each
from ..periods import parse

BASE = "https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/data/"
FILES = {     # table: file, sheet
    "history": ("gdpnow/GDPTrackingModelDataAndForecasts.xlsx", "TrackingArchives"),
    "quarter": ("gdpnow/GDPTrackingModelDataAndForecasts.xlsx", "TrackingHistory"),
    "MonthlyLevels": ("gdpnow/GDPTrackingModelDataAndForecasts.xlsx", "MonthlyLevels"),
    "InventoryRaw": ("gdpnow/GDPTrackingModelDataAndForecasts.xlsx", "InventoryRaw"),
    "ConsMonthlyLevels": ("gdpnow/GDPTrackingModelDataAndForecasts.xlsx", "ConsMonthlyLevels"),
    "sticky": ("sticky-price/sticky-price.xlsx", "Data"),
    "wages": ("wage-growth-tracker/wage-growth-data.xlsx", "data_overall"),
    "costs": ("business-inflation-expectations/data-bie.xlsx", "BIE Survey results"),
    "affordability": ("hoam/HOAM_US_Affordability_Index.xlsx", "Sheet1"),
}
PAGE = {"sticky": "data/sticky-price-cpi", "wages": "data/wage-growth-tracker", "costs": "surveys/business-inflation-expectations", "affordability": "data/home-ownership-affordability-monitor"}


def page(key):
    return "https://www.atlantafed.org/research-and-data/" + PAGE.get(key.split("/")[0], "data/gdpnow")


def _rows(net, table):
    path, sheet = FILES[table]
    cells = openpyxl.load_workbook(io.BytesIO(net.get(BASE + path)), read_only=True, data_only=True)[sheet].iter_rows()
    # a cell that the workbook shows as a percentage is read as it is shown: 0.025 -> 2.5
    return [[c.value * 100 if isinstance(c.value, float) and "%" in (c.number_format or "") else c.value for c in r] for r in cells]


def _names(table, rows):
    """The first row with data, and the name of each column."""
    if table == "costs":
        group = ""
        out = []
        for top, name in zip(rows[1], rows[2]):
            group = str(top).split(":")[0] if str(top).startswith("Question") else group
            out.append(f"{group}/{name}")
        return 3, out
    if table == "sticky":
        first, out = "", []
        for c in rows[0]:
            first = first if str(c).startswith(("1-mo", "3-mo", "12mo")) else str(c).replace(" (monthly)", "")
            out.append(first if str(c).replace(" (monthly)", "") == first else f"{first}, {c}")
        return 1, out
    return (2, rows[1]) if table == "wages" else (1, rows[0])


def _table(net, table):
    """{name: points} of one sheet. '.' and 'na' are missing values."""
    rows, out = _rows(net, table), {}
    if table in ("quarter", "MonthlyLevels", "InventoryRaw", "ConsMonthlyLevels"):      # one series in each row, dates in the first row
        for r in rows[1:]:
            name = re.sub(r"^ *\d*- *|\*+$", "", str(r[1])) if table == "quarter" else r[2]
            # the sheets with months have the last day of each month: use the first day, as BLS, BEA and Census do
            out[name] = [(d.date() if table == "quarter" else d.date().replace(day=1), v) for d, v in zip(rows[0], r) if isinstance(d, dt.datetime) and isinstance(v, int | float)]
        return out if table != "quarter" else (out, parse(re.search(r"\d{4}q[1-4]", str(rows[1][0]))[0].upper()))
    first, names = _names(table, rows)
    for i, name in enumerate(names):
        out[name] = [(parse(r[0]), v) for r in rows[first:] if r[0] is not None and isinstance(v := r[i], int | float) and i]
    return out


def fetch(keys, net):
    tables = each({k.split("/")[0] for k in keys} | ({"quarter"} if any(k.startswith("history/") for k in keys) else set()), lambda t: _table(net, t), 3)

    def one(k):
        table, name = k.split("/", 1)
        if isinstance(tables[table], Exception):
            raise tables[table]
        if table == "quarter":
            found, target = tables[table]
            return [(target, found[name][-1][1])]
        points = tables[table][name]
        # GDPNow fills these gaps for its model. BLS published no index for this month.
        if table == "InventoryRaw" and name in ("PCU_USECON", "PCUSLFE_USECON", "PCUSSLE_USECON"):
            return sorted((d, v) for d, v in points if d != dt.date(2025, 10, 1))
        return sorted(points + (tables["quarter"][0][name] if table == "history" else []))
    return each(keys, one)


def vintages(keys, net):
    found = each([k for k in keys if k.startswith("quarter/")], lambda k: _table(net, "quarter")[0][k.split("/", 1)[1]][-1][0], 1)
    return {k: d for k, d in found.items() if isinstance(d, dt.date)}
