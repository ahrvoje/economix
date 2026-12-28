"""Headlines of central banks and other public bodies, from the feeds and press pages that they offer. It has no series.
Only the title, the time and the address are used. A date without a time counts as noon UTC."""
import datetime as dt
import html
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

from ..model import N
from ..net import each

DAYS = 10
NOISE = re.compile(r"Factsheet|Daily News|Read-out|European Citizens' Initiative|Weekly meetings|\(Research Paper\)")
FED = "https://www.federalreserve.gov/feeds/"
SNB = "https://www.snb.ch/public/rss/en/"
FEEDS = [                                      # geo, publisher, address of an RSS or RDF feed
    ("US", "Federal Reserve", FED + "press_monetary.xml"), ("US", "Federal Reserve", FED + "press_bcreg.xml"),
    ("US", "Federal Reserve", FED + "speeches_and_testimony.xml"), ("US", "White House", "https://www.whitehouse.gov/presidential-actions/feed/"),
    ("EA", "ECB", "https://www.ecb.europa.eu/rss/press.html"), ("EA", "ECB", "https://www.ecb.europa.eu/rss/statpress.html"),
    ("EU", "European Commission", "https://ec.europa.eu/commission/presscorner/api/rss?language=en&pagesize=50"),
    ("EU", "Council of the EU", "https://www.consilium.europa.eu/en/rss/pressreleases.ashx"),
    ("GB", "Bank of England", "https://www.bankofengland.co.uk/rss/news"), ("GB", "Bank of England", "https://www.bankofengland.co.uk/rss/speeches"),
    ("JP", "Bank of Japan", "https://www.boj.or.jp/en/rss/whatsnew.xml"),
    ("CH", "Swiss National Bank", SNB + "mopo"), ("CH", "Swiss National Bank", SNB + "pressrel"), ("CH", "Swiss National Bank", SNB + "speeches"),
    ("SE", "Sveriges Riksbank", "https://www.riksbank.se/en-gb/rss/press-releases/"),
    ("NO", "Norges Bank", "https://www.norges-bank.no/en/rss-feeds/Press-releases---Norges-Bank/"),
    ("CA", "Bank of Canada", "https://www.bankofcanada.ca/content_type/press-releases/feed/"),
    ("CA", "Bank of Canada", "https://www.bankofcanada.ca/content_type/speeches/feed/"),
    ("NZ", "Reserve Bank of New Zealand", "https://www.rbnz.govt.nz/feeds/news"),
    ("WORLD", "BIS, central bank speeches", "https://www.bis.org/doclist/cbspeeches.rss"), ("WORLD", "BIS", "https://www.bis.org/doclist/all_pressrels.rss"),
    ("WORLD", "WTO", "https://www.wto.org/library/rss/latest_news_e.xml"), ("WORLD", "Financial Stability Board", "https://www.fsb.org/feed/"),
]
PAGES = [                                      # the same for press pages: a pattern for each item, and the format of its date
    ("HR", "Croatian National Bank", "https://www.hnb.hr/en/publicness/press-releases/cnb",
     r'<h4 class="title">\s*<a href="(?P<url>[^"]+)">(?P<title>.*?)</a>.*?<td>(?P<date>\d+/\d+/\d{4})</td>', "%d/%m/%Y"),
    ("EU", "Eurostat", "https://ec.europa.eu/eurostat/en/news/euro-indicators",
     r"PUBLISHED:\s*</strong>\s*(?P<date>\d+ \w+ \d{4}).*?href=\"(?P<url>[^\"]+)\">(?P<title>.*?)</a>", "%d %B %Y"),
    ("US", "US Treasury", "https://home.treasury.gov/news/press-releases",
     r"<time datetime=(?P<date>[\d:TZ-]+).*?<a href=(?P<url>\S+)[^>]*>(?P<title>.*?)</a>", "%Y-%m-%dT%H:%M:%SZ"),
]


def page(key):
    return "https://www.bis.org/rss"


def fetch(keys, net):
    return {k: LookupError("officialnews has headlines only") for k in keys}


def _time(text, form=None):
    """Published time -> UTC, or None if there is no date."""
    try:
        t = dt.datetime.strptime(text, form) if form else parsedate_to_datetime(text) if "," in text else dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    return (t if t.time() != dt.time() else t.replace(hour=12)).replace(tzinfo=t.tzinfo or dt.UTC).astimezone(dt.UTC)


def _feed(url, net):
    for item in ET.fromstring(net.get(url).strip()).iter():
        if item.tag.endswith("item"):
            f = {c.tag.rsplit("}", 1)[-1]: (c.text or "").strip() for c in item}
            url_date = re.search(r"/(20\d\d)/(\d\d)/(\d\d)/", f.get("link", ""))       # the Council of the EU gives the date only in the address
            yield _time(f.get("pubDate") or f.get("date") or ("-".join(url_date.groups()) if url_date else "")), f.get("title", ""), f.get("link", "")


def news(net):
    since = dt.datetime.now(dt.UTC) - dt.timedelta(DAYS)

    def one(x):
        if len(x) == 3:
            items = list(_feed(x[2], net))
        else:
            items = [(_time(m["date"], x[4]), m["title"], m["url"]) for m in re.finditer(x[3], net.text(x[2]), re.S)]
        if not items:
            raise LookupError(f"no headlines from {x[2]}")
        clean = [(t, re.sub(r"^\d{4}-\d\d-\d\d\s*-\s*", "", " ".join(html.unescape(re.sub("<[^>]+>", " ", title)).split())), urljoin(x[2], url)) for t, title, url in items if t]
        return [N(t.strftime("%Y-%m-%dT%H:%M:%SZ"), x[0], x[1], title, url) for t, title, url in clean if t >= since and title and not NOISE.match(title)]

    got = each(FEEDS + PAGES, one).values()
    good = [x for x in got if not isinstance(x, Exception)]
    if len(good) < len(got) / 2:
        raise next(x for x in got if isinstance(x, Exception))
    return [n for x in good for n in x]
