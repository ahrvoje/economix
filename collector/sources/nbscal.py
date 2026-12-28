"""National Bureau of Statistics of China: yearly calendar of the main economic releases. The calendar of the next year comes in the last days of December."""
import datetime as dt
import html
import re
from zoneinfo import ZoneInfo

from .. import periods
from ..model import E

LIST = "https://www.stats.gov.cn/english/PressRelease/ReleaseCalendar/"
RELEASES = {       # words of the published title: (our name, importance, Beijing time)
    "National Economic Performance": ("GDP", 3, 10), "Purchasing Managers": ("PMI", 3, 9.5), "Consumer Price Index": ("Consumer prices", 2, 9.5),
    "Industrial Producer Price": ("Producer prices", 2, 9.5), "Industrial Production Operation": ("Industrial production", 2, 10), "Total Retail Sales": ("Retail sales", 2, 10),
    "Investment in Fixed Assets": ("Fixed asset investment", 1, 10), "Commercial Residential Buildings": ("House prices", 1, 9.5), "Industrial Economic Benefits": ("Industrial profits", 1, 9.5)}


def events(net):
    now, out = dt.datetime.now(dt.UTC), []
    links = {int(y): link for y, link in re.findall(r'title="Regular Press Release Calendar of NBS in (\d{4})" href="\./([^"]+)"', net.text(LIST))}
    for year in {(now + dt.timedelta(days=k)).year for k in (-60, 0, 70)} & links.keys():
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", net.text(LIST + links[year]), re.S):
            cells = [" ".join(html.unescape(re.sub("<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
            found = next((v for words, v in RELEASES.items() if len(cells) == 14 and words in cells[1]), None)
            if not found:
                continue
            name, weight, hour = found
            for month, cell in enumerate(cells[2:], 1):
                if name == "GDP" and month % 3 != 1:                              # the other months have no GDP
                    continue
                for day in re.findall(r"(\d+)/[A-Z]", cell):
                    time = dt.datetime(year, month, int(day), int(hour), int(hour % 1 * 60), tzinfo=ZoneInfo("Asia/Shanghai"))
                    if -60 <= (time - now).days <= 70:
                        same = name == "PMI" and int(day) > 20                 # the only release at the end of its own month
                        when = periods.label("1q" if name == "GDP" else "1m", time.date() if same else time.date().replace(day=1) - periods.DAY)
                        out.append(E(f"cn.{re.sub('[^a-z0-9]+', '_', name.lower())}", time.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "CN", name, weight, "nbscal", period=when))
    return out
