"""US Treasury auctions (TreasuryDirect web service). Key: type/original term/field, for example Note/10-Year/bidToCoverRatio
and TIPS/10-Year/highYield (types: Note, Bond, TIPS). A reopening counts as an auction of the original term.
The date is the auction date. The service lists only securities that have not matured: the 2-year note has two years of history."""
import json

from ..net import each
from ..periods import parse

URL = "https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type={}&days=3650"


def page(key):
    return "https://www.treasurydirect.gov/auctions/announcements-data-results/"


def fetch(keys, net):
    def one(k):
        kind, term, field = k.split("/")
        return sorted((parse(r["competitiveAuctionCloseDate"]), float(r[field])) for r in json.loads(net.get(URL.format(kind)))
                      if r["originalSecurityTerm"] == term and r["floatingRate"] != "Yes" and r[field])
    return each(keys, one)
