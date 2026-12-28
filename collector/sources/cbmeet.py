"""Central banks: dates of the coming interest rate decisions, from the calendar page of each bank. The ECB is in ecbcal.

The time is the usual time of the decision. A bank without a usual time has 00:00 UTC, which means: day only.
Each entry has the date pattern of one page. If its year is not in the date, it comes from the last title before the date.
"""
import datetime as dt
import html
import re
from zoneinfo import ZoneInfo

from ..model import E
from ..net import each

NUMBER = {"jan": 1, "feb": 2, "fev": 2, "mar": 3, "apr": 4, "abr": 4, "may": 5, "mai": 5, "jun": 6, "jul": 7, "aug": 8, "ago": 8, "sep": 9, "set": 9, "oct": 10, "out": 10,
          "nov": 11, "dec": 12, "dez": 12}
MONTH = rf"(?P<m>{'|'.join(NUMBER)})[a-zç]*\.?"
COPOM = "https://www.bcb.gov.br/api/paginasite/sitebcb/controleinflacao/copom"           # it links the decree with the dates of the next year
DECREE = "https://www.bcb.gov.br/api/conteudo/app/normativos/exibeoutrasnormas?p1=Comunicado&p2={}"
BANKS = {      # geo: (bank, importance, time, zone, page, title with the year, one date). {} in a page is the year, ¶ is the start of a table row
    "US": ("Federal Reserve", 3, "14:00", "America/New_York", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", r"(\d{4}) FOMC Meetings", MONTH + r" \d+-(?P<d>\d+)(?!\d|, \d)"),
    "GB": ("Bank of England", 3, "12:00", "Europe/London", "https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates", r"(\d{4}) (?:confirmed|provisional) dates", r"day (?P<d>\d+) " + MONTH),
    "JP": ("Bank of Japan", 3, "", "", "https://www.boj.or.jp/en/mopo/mpmsche_minu/index.htm", r"Table : (\d{4})", MONTH + r" \d+ \(\w+\.\), (?P<d>\d+) \("),
    "CH": ("Swiss National Bank", 2, "09:30", "Europe/Zurich", "https://www.snb.ch/en/services-events/digital-services/event-schedule", "", r"09:30 Monetary policy assessment of (?P<d>\d+) " + MONTH + r" (?P<y>\d{4})"),
    "CA": ("Bank of Canada", 2, "09:45", "America/Toronto", "https://www.bankofcanada.ca/content_type/upcoming-events/feed/", "", r"interest-rate-announcement[a-z-]*-" + MONTH + r"-(?P<d>\d+)-(?P<y>\d{4})/"),
    "SE": ("Sveriges Riksbank", 2, "09:30", "Europe/Stockholm", "https://www.riksbank.se/en-gb/press-and-published/calendar/calendar-{}/", "", r"(?P<d>\d+) " + MONTH + r" (?P<y>\d{4}) Publication of monetary policy decision"),
    "NO": ("Norges Bank", 2, "10:00", "Europe/Oslo", "https://www.norges-bank.no/en/news-events/Calendar/", "", r"Policy rate decisions (?P<d>\d+) " + MONTH + r" (?P<y>\d{4})"),
    "HU": ("Magyar Nemzeti Bank", 2, "14:00", "Europe/Budapest", "https://www.mnb.hu/en/monetary-policy/the-monetary-council", r"(\d{4}) H[12]", r"(?P<d>\d+) " + MONTH + r" \(P\)"),
    "RS": ("National Bank of Serbia", 2, "12:00", "Europe/Belgrade", "https://www.nbs.rs/en/ciljevi-i-funkcije/monetarna-politika/sednica-izvrsnog-odbora/", r"(\d{4}) ¶? ?Key policy rate", r"¶ (?P<d>\d+) " + MONTH),
    "TR": ("Central Bank of Türkiye", 2, "14:00", "Europe/Istanbul", "https://www.tcmb.gov.tr/wps/wcm/connect/EN/TCMB+EN/Main+Menu/Announcements/Calendar", "", "¶ " + MONTH + r" (?P<d>\d+), (?P<y>\d{4})"),
    "RU": ("Bank of Russia", 2, "13:30", "Europe/Moscow", "https://www.cbr.ru/eng/dkp/cal_mp/", "", r"(?P<d>\d+) " + MONTH + r" (?P<y>\d{4}) Bank of Russia Board of Directors. key rate"),
    "UA": ("National Bank of Ukraine", 1, "14:00", "Europe/Kyiv", "https://bank.gov.ua/en/monetary/schedule", r"(\d{4}) (?:¶ )*Meeting of the Monetary", r"¶ [\d-]+ [a-z]+(?: - \d+ [a-z]+)? (?P<d>\d+) " + MONTH),
    "ZA": ("South African Reserve Bank", 1, "15:00", "Africa/Johannesburg", "https://www.resbank.co.za/en/home/what-we-do/monetary-policy/monetary-policy-committee", "", r"(?P<d>\d+) " + MONTH + r" (?P<y>\d{4})(?=[\w ]*RELATED)"),
    "BR": ("Banco Central do Brasil", 2, "18:30", "America/Sao_Paulo", COPOM, r"ano de (\d{4})\. ", r"\d+ e (?P<d>\d+) (?:de )?" + MONTH),
    "KR": ("Bank of Korea", 2, "", "", "https://www.bok.or.kr/eng/main/contents.do?menuNo=400020", r"(\d{4}) (?:¶ )*Jan\. ", MONTH + r"(?P<d>\d+) \("),
}


def dates(net, geo):
    page, title, pattern = BANKS[geo][4:]
    now = dt.date.today().year
    text = " ".join(net.text(p) for p in dict.fromkeys((page.format(now), page.format(now + 1))))
    if geo == "BR":
        text = net.text(DECREE.format(re.search(r"numero=(\d+)", text)[1])).replace(r"\r\n", " ")
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", text, flags=re.S)
    text = " ".join(html.unescape(re.sub("<[^>]+>", " ", re.sub("<tr", " ¶ <tr", text))).split())
    years = [(m.end(), int(m[1])) for m in re.finditer(title, text)] if title else []
    out = set()
    for m in re.finditer(pattern, text, re.I):
        year = int(m["y"]) if "y" in m.groupdict() else max((y for y in years if y[0] <= m.start() + 1), default=(0, 0))[1]
        if year:
            out.add(dt.date(year, NUMBER[m["m"].lower()], int(m["d"])))
    if not out:
        raise LookupError(f"no date found on {page}")
    return sorted(out)


def events(net):
    today, out = dt.date.today(), []
    for geo, days in each(BANKS, lambda g: dates(net, g)).items():
        bank, weight, clock, zone = BANKS[geo][:4]
        for day in [] if isinstance(days, Exception) else days:
            if -60 <= (day - today).days <= 370:
                time = dt.datetime.combine(day, dt.time.fromisoformat(clock or "00:00"), ZoneInfo(zone) if zone else dt.UTC).astimezone(dt.UTC)
                out.append(E(f"{geo.lower()}.policy.decision", time.strftime("%Y-%m-%dT%H:%M:%SZ"), geo, f"{bank}: interest rate decision", weight, "cbmeet", date_only=not clock))
    if not out:
        raise LookupError("no bank gave a date")
    return out
