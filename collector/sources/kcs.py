"""Korea Customs Service, trade in the first 20 days of each month, preliminary, published about the 21st. Keys: exports and imports (USD mn),
chips (exports of semiconductors, USD mn) and chips_yoy (their published change from the year before, %). One release has one month and,
for the totals, the same month of the year before: 12 releases give 24 months without a gap. Do not ask more: the server is slow and stops
answering after about 50 requests."""
import datetime as dt
import io
import re
import zipfile
from urllib.parse import quote

from ..net import each

SITE = "https://www.customs.go.kr"
VIEW = SITE + "/kcs/na/ntt/{}.do?mi=2891&bbsId=1362"
LIST = VIEW.format("selectNttList") + "&searchType=sj&listCo=50&searchValue=" + quote("20일 수출입")
RELEASES = 12


def page(key):
    return LIST


def _number(text):
    return float(text.replace(",", "").replace("△", "-"))


def fetch(keys, net):
    rows = re.findall(r'data-id="(\d+)"\s+data-url="([0-9a-f]+)"[^>]*?title="[^"]*?(\d\d)년 (\d+)월 1일', net.text(LIST))[:RELEASES]

    def one(row):
        text = net.text(f"{VIEW.format('selectNttInfo')}&nttSn={row[0]}&nttSnUrl={row[1]}")
        link = next(a for a, name in re.findall(r'href="(/common/nttFileDownload\.do\?fileKey=[0-9a-f]+)"[^>]*title="([^"]*)"', text) if ".hwpx" in name)
        xml = zipfile.ZipFile(io.BytesIO(net.get(SITE + link))).read("Contents/section0.xml").decode("utf-8")
        cells = [["".join(re.findall(r"<hp:t>([^<]*)</hp:t>", c)).strip() for c in re.findall(r"(?s)<hp:tc .*?</hp:tc>", r)] for r in re.findall(r"(?s)<hp:tr>(.*?)</hp:tr>", xml)]
        out, day = {}, dt.date(2000 + int(row[2]), int(row[3]), 1)
        for name, start in (("exports", "수출"), ("imports", "수입")):       # year before, its total to date, last month, this month, total to date
            before, _, _, now, _ = next(r[1:] for r in cells if len(r) == 6 and r[0].replace(" ", "").startswith(start))
            out[name] = {day: _number(now), day.replace(year=day.year - 1): _number(before)}
        chips = next(r for r in cells if len(r) > 2 and r[0] == "반도체")     # the left half of the table is exports
        return out | {"chips": {day: _number(chips[1])}, "chips_yoy": {day: _number(chips[2])}}
    found = {k: {} for k in keys}
    releases = [r for r in each(rows, one, 4).values() if not isinstance(r, Exception)]
    for r in reversed(releases):        # the newest release wins
        for k in found:
            found[k].update(r.get(k, {}))
    return {k: sorted(v.items()) or LookupError("no release could be read for this key") for k, v in found.items()}
