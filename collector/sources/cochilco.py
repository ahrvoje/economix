"""Chilean Copper Commission, daily metal prices. Key: METAL/EXCHANGE, US cents for one pound.
Metals: Cobre, Aluminio, Niquel, Zinc, Plomo, Estanio. Exchanges: LME (official cash price in London); COMEX (New York) only for Cobre.
Stock/EXCHANGE: tonnes of copper in the warehouses of LME, COMEX and SHANGAI; the days of a month come at the start of the next month."""
import datetime as dt
import re

from ..net import each
from ..periods import DAY

URL = "https://boletin.cochilco.cl/estadisticas/grafico/crear_excel{}.asp"
RECENT_ONLY = True


def page(key):
    return "https://boletin.cochilco.cl/estadisticas/grafico.asp?tipo_metal=1"


def fetch_history(keys, net):
    return fetch(keys, net, windows=5)


def fetch(keys, net, windows=1):
    today = dt.date.today()

    def window(k, end):
        start = end - DAY * 150         # limit the time of each request
        metal, exchange = k.split("/")
        stock = metal == "Stock"
        form = {"tipo_metal": "Inventario" if stock else metal, "bolsa3": exchange, "bolsa_final": exchange, "bandera": "S", "tipo_consulta": "1",
                "dia": start.day, "mes": f"{start.month:02d}", "anio": start.year, "dia1": end.day, "mes1": f"{end.month:02d}", "anio1": end.year}
        text = net.get(URL.format("_inv" if stock else ""), data=form).decode("latin-1")
        rows = re.findall(r"<TD>(\d\d)/(\d\d)/(\d{4})</TD>\s*<TD>([\d.]+,?\d*)</TD>", text)
        return [(dt.date(int(y), int(m), int(d)), float(v.replace(".", "").replace(",", "."))) for d, m, y, v in rows]

    def one(k):
        count = 1 if k.startswith("Stock/") else windows
        prices = [p for i in range(count) for p in window(k, today - DAY * (151 * i))]
        return sorted(prices) or LookupError("no data for this key")
    return each(keys, one, 3)
