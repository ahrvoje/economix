"""Banco Central do Brasil, Focus survey of market expectations (each week). Key: indicator, for example IPCA (inflation, December to December),
PIB Total (real GDP growth), Selic (policy rate at the end of the year) and Câmbio (BRL for 1 USD, average of December): the newest median
for each year. IPCA/12m is the history of the expected inflation in the next 12 months, for each day."""
import datetime as dt
import json
from urllib.parse import quote

from ..net import each
from ..periods import parse

API = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
YEARS = API + "ExpectativasMercadoAnuais?$top=5&$format=json&$orderby=Data%20desc,DataReferencia&$select=Data,DataReferencia,Mediana&$filter="
MONTHS = API + "ExpectativasMercadoInflacao12Meses?$top=20000&$format=json&$orderby=Data&$select=Data,Mediana&$filter="


def page(key):
    return "https://www.bcb.gov.br/en/publications/focusmarketreadout"


def _rows(k, net):
    rows = json.loads(net.get(YEARS + quote(f"Indicador eq '{k}' and baseCalculo eq 0")))["value"]
    return [r for r in rows if r["Data"] == rows[0]["Data"]]


def fetch(keys, net):
    def one(k):
        if k.endswith("/12m"):
            rows = json.loads(net.get(MONTHS + quote(f"Indicador eq '{k[:-4]}' and Suavizada eq 'S' and baseCalculo eq 0")))["value"]
            return [(parse(r["Data"]), float(r["Mediana"])) for r in rows]
        return sorted((dt.date(int(r["DataReferencia"]), 12, 1), float(r["Mediana"])) for r in _rows(k, net))
    return each(keys, one, 4)


def vintages(keys, net):
    return {k: d for k, d in each(keys, lambda k: parse(_rows(k, net)[0]["Data"]), 4).items() if not isinstance(d, Exception)}
