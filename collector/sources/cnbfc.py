"""Czech National Bank, newest forecast. Key: name of a row in the table, for example Inflation (%),
Gross domestic product (annual changes in %) and 3M PRIBOR interest rates (%). Yearly averages."""
import datetime as dt
import html
import re

URL = "https://www.cnb.cz/en/monetary-policy/forecast/"


def page(key):
    return URL


def fetch(keys, net):
    rows = [[" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[hd]\b.*?</t[hd]>", r, re.S)]
            for r in re.findall(r"<tr\b.*?</tr>", re.search(r"<table\b.*?</table>", net.text(URL), re.S)[0], re.S)]
    years, table = rows[0][1:], {r[0]: r[1:] for r in rows[1:]}
    return {k: [(dt.date(int(y), 1, 1), float(v)) for y, v in zip(years, table[k])] if k in table else LookupError("no such row") for k in keys}


def vintages(keys, net):
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", net.text(URL))).split())
    return dict.fromkeys(keys, dt.datetime.strptime(re.search(r"was published on (\d+ \w+ \d{4})", text)[1], "%d %B %Y").date())
