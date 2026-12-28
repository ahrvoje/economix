"""Banca d'Italia, statistical database. Key: TABLE/SERIES, for example BMK0200/MFN_BMK.D.020.922.0.EUR.210 (10-year BTP benchmark yield, daily)
and BMK0100/MFN_BMK.M.020.922.0.EUR.210 (monthly average). The last part is the maturity: 203, 205, 210, 230. New data once in a month."""
import csv
import io
import zipfile

from ..net import each
from ..periods import parse

URL = "https://a2a.bancaditalia.it/infostat/dataservices/export/EN/CSV/DATA/CUBE/BANKITALIA/DIFF/{}"


def page(key):
    return "https://infostat.bancaditalia.it/inquiry/home?spyglass/taxo:CUBESET=/PUBBL_00/PUBBL_00_02_01_04/PUBBL_00_02_01_04_03&ITEMSELEZ=" + key.split("/")[0]


def fetch(keys, net):
    def one(k):
        table, series = k.split("/")
        with zipfile.ZipFile(io.BytesIO(net.get(URL.format(table)))) as z:
            rows = csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode("utf-8-sig")), delimiter=";")
            return sorted((parse(r["DATA_OSS"].replace("/", "-")), float(r[series])) for r in rows if r[series])
    return each(keys, one, 2)
