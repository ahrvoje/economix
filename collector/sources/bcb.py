"""Central Bank of Brazil, SGS time series. Key: the number of a series, for example 432 (Selic target) and 1178 (Selic effective rate, a year).
The service gives not more than ten years of a daily series."""
import datetime as dt
import json

from ..net import each

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json&dataInicial={:%d/%m/%Y}&dataFinal={:%d/%m/%Y}"


def page(key):
    return "https://www3.bcb.gov.br/sgspub/"


def fetch(keys, net):
    today = dt.date.today()

    def one(k):
        rows = json.loads(net.get(URL.format(k, today - dt.timedelta(3640), today)))
        return sorted((dt.datetime.strptime(r["data"], "%d/%m/%Y").date(), float(r["valor"])) for r in rows if r["valor"])
    return each(keys, one, 3)
