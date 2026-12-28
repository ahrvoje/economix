"""San Francisco Fed. Key: sentiment (daily index of the tone of economic news in US newspapers)."""
import datetime as dt
import io

import openpyxl

from ..net import each

URL = "https://www.frbsf.org/wp-content/uploads/news_sentiment_data.xlsx"


def page(key):
    return "https://www.frbsf.org/research-and-insights/data-and-indicators/daily-news-sentiment-index/"


def fetch(keys, net):
    def one(k):
        rows = openpyxl.load_workbook(io.BytesIO(net.get({"sentiment": URL}[k])), read_only=True)["Data"].iter_rows(values_only=True)
        return sorted((r[0].date(), float(r[1])) for r in rows if isinstance(r[0], dt.datetime) and isinstance(r[1], (int, float)))
    return each(keys, one)
