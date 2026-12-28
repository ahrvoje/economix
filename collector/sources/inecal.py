"""INE (Spain): dates and times of the past and coming releases of the main economic indicators."""
import datetime as dt
import re
from zoneinfo import ZoneInfo

from ..model import E

URL = "https://www.ine.es/dynt3/Calendario/calendario.ics"
RELEASES = {       # published title: (our name, importance, importance of the flash estimate)
    "Índice de Precios de Consumo": ("Consumer prices", 2, 3), "Contabilidad Nacional Trimestral de España": ("GDP", 2, 3), "Índice de Producción Industrial": ("Industrial production", 2, 2),
    "Índices de Comercio al por menor": ("Retail sales", 2, 2), "Encuesta de Población Activa": ("Unemployment rate", 2, 2), "Índice de Precios Industriales": ("Producer prices", 1, 1),
    "Encuesta Trimestral de Coste Laboral": ("Labour costs", 1, 1), "Índice de Precios de Vivienda": ("House prices", 1, 1), "Movimientos Turísticos en Fronteras": ("Tourist arrivals", 1, 1)}
MONTHS = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")


def events(net):
    text, now, out = re.sub(r"\r?\n[ \t]", "", net.text(URL)), dt.datetime.now(dt.UTC), []
    for block in text.split("BEGIN:VEVENT")[1:]:
        title, start = re.search(r"SUMMARY[^:]*:(.*)", block)[1].strip(), re.search(r"DTSTART[^:]*:(\S+)", block)[1]
        m = re.fullmatch(r"(.*?)\.( Avance\.)? (?:Trimestre (\d)/|(\w+) )(\d{4})", title)
        if not m or m[1] not in RELEASES or not (m[3] or m[4] in MONTHS):
            continue
        time = dt.datetime.strptime(start, "%Y%m%dT%H%M%S").replace(tzinfo=ZoneInfo("Europe/Madrid")).astimezone(dt.UTC)
        if -60 <= (time - now).days <= 70:
            name, weight, flash = RELEASES[m[1]]
            name, weight = (name + ", flash", flash) if m[2] else (name, weight)
            when = f"{m[5]}-Q{m[3]}" if m[3] else f"{m[5]}-{MONTHS.index(m[4]) + 1:02d}"
            out.append(E(f"es.{re.sub('[^a-z0-9]+', '_', name.lower())}", time.strftime("%Y-%m-%dT%H:%M:%SZ"), "ES", name, weight, "inecal", period=when))
    return out
