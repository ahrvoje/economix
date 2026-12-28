"""Brazil, IBGE, API of aggregates. Key: month/TABLE/VARIABLE?class=category or quarter/..., for example month/1737/2266 (IPCA index) and
quarter/1621/584?11255=90707 (real GDP, seasonally adjusted). In a table of quarters 202603 is the third quarter.
The codes are in https://servicodados.ibge.gov.br/api/v3/agregados/TABLE/metadados"""
import json

from ..net import each
from ..periods import parse

URL = "https://servicodados.ibge.gov.br/api/v3/agregados/{}/periodos/all/variaveis/{}?localidades=N1[all]{}"


def page(key):
    return "https://sidra.ibge.gov.br/tabela/" + key.split("/")[1]


def fetch(keys, net):
    def one(k):
        path, _, q = k.partition("?")
        freq, table, variable = path.split("/")
        sign = {"month": "-", "quarter": "-Q"}[freq]
        js = json.loads(net.get(URL.format(table, variable, "&classificacao=" + "|".join(f"{c}[{v}]" for c, v in (x.split("=") for x in q.split("&"))) if q else "")))
        (one_series,) = js[0]["resultados"][0]["series"]
        return sorted((parse(t[:4] + sign + str(int(t[4:]))), float(v)) for t, v in one_series["serie"].items() if v not in ("-", "..", "...", "X"))
    return each(keys, one, 3)
