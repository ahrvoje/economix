"""Bank of Albania. Key: repo for the official rate, or TABLE/PERIOD/label > label, for example 722/1/Private non-financial corporations

TABLE is the number cregtab_id in the address of a table: 705 balance of payments, 722 loans of banks. PERIOD is 1 for months, 3 for quarters.
The labels are the English texts of the table, from top to bottom. The tool shows a row only together with its parent rows.
"""
import datetime as dt
import html
import io
import re
from collections import defaultdict

import openpyxl

from ..net import each
from ..periods import in_force

SITE = "https://www.bankofalbania.org"
URL = SITE + "/Statistics/Time_series/?evb=agregate&evn=agregate_detaje&cregtab_id={}&periudha_id={}"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
QUARTERS = "I II III IV".split()


def page(key):
    if key == "repo":
        return SITE + "/Statistics/Interest_rates_statistics/Official_interest_rates/"
    return URL.format(*key.split("/")[:2])


def _repo(net):
    """The bank lists only changes. A rate stays in force until the next change."""
    url = re.search(r'href="([^"]+\.xlsx)"[^>]*>Official interest rates', net.text(page("repo")))[1]
    book = openpyxl.load_workbook(io.BytesIO(net.get(url)), read_only=True, data_only=True)
    changes = {}
    for label, _, rate, *_ in book.active.values:
        if re.fullmatch(r"\d{4}", str(label)):
            year = int(label)
        elif isinstance(rate, (int, float)):
            day, month = label.split("-")
            changes[dt.date(year, MONTHS.index(month) + 1, int(day))] = float(rate)
    return in_force(changes, dt.date.today())


def period(text):
    """'Oct 2026' or 'Q III 2026' -> date"""
    if m := re.fullmatch(r"Q (\w+) (\d{4})", text):
        return dt.date(int(m[2]), QUARTERS.index(m[1]) * 3 + 1, 1)
    m = re.fullmatch(r"(\w{3}) ?(\d{4})", text)
    return dt.date(int(m[2]), MONTHS.index(m[1]) + 1, 1)


def clean(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def fetch(keys, net):
    tables = defaultdict(list)
    for k in keys:
        if k != "repo":
            tables[tuple(k.split("/", 2)[:2])].append(k)

    def one(table):
        text = net.text(URL.format(*table))
        rows = [(re.findall(r"\d+", ids), clean(code), clean(label)) for ids, code, label in
                re.findall(r"id_parent=\"([-\d]+)\"[^>]*name='cregfld'[^>]*>([^<]*)</th>\s*<td>(.*?)</td>", text, re.S)]
        wanted = each(tables[table], lambda k: _pick(rows, k.split("/", 2)[2].split(" > ")))
        fields = {i for w in wanted.values() if not isinstance(w, Exception) for i in w[0]}
        start = text.index("periudha_nga")
        periods = re.findall(r"<option value='(\d+)'", text[start:text.index("</select>", start)])
        action = html.unescape(re.search(r'id="id_skeda_submit"[^>]*action="([^"]+)"', text)[1])
        answer = net.text(SITE + action, data={
            "agr_format": 0, "agr_id": table[0], "agr_periudha_id": table[1], "agr_shfaq": 1, "agr_shfaq_sel": 0,
            "agr_periudha_nga": periods[0], "agr_periudha_deri": periods[-1], "agr_cregfld_bashkesi": ",".join(sorted(fields))})
        lines = [[clean(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)] for r in re.findall(r"<tr[^>]*>(.*?)</tr>", answer, re.S)]
        head = next(x for x in lines if x[:2] == ["Code", "Index description"])
        values = {x[0]: x for x in lines if len(x) == len(head)}
        return {k: w if isinstance(w, Exception) else sorted((period(h), float(v.replace(",", ""))) for h, v in zip(head[2:], values[w[1]][2:]) if v)
                for k, w in wanted.items()}
    out = {k: v for t, got in each(tables, one, 2).items() for k, v in (dict.fromkeys(tables[t], got) if isinstance(got, Exception) else got).items()}
    if "repo" in keys:
        out.update(each(["repo"], lambda _: _repo(net)))
    return out


def _pick(rows, path):
    i = -1
    for part in path:
        i = next((n for n in range(i + 1, len(rows)) if rows[n][2] == part), None)
        if i is None:
            raise LookupError(f"no label {part!r}")
    return rows[i]
