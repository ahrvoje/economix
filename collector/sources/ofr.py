"""US Office of Financial Research. Keys: fsi/<column> for the Financial Stress Index and its parts, hf/<mnemonic> for the Hedge Fund
Monitor, stf/<mnemonic> for the Short-term Funding Monitor, for example fsi/OFR FSI, hf/FPF-ALLQHF_GNE_SUM and stf/MMF-MMF_TOT-M"""
import csv
import io
import json

from ..net import each
from ..periods import parse

FSI = "https://www.financialresearch.gov/financial-stress-index/data/fsi.csv"
API = {"hf": "https://data.financialresearch.gov/hf/v1/series/multifull?mnemonics=", "stf": "https://data.financialresearch.gov/v1/series/multifull?mnemonics="}
PAGE = {"fsi": "financial-stress-index", "hf": "hedge-fund-monitor", "stf": "short-term-funding-monitor"}


def page(key):
    return f"https://www.financialresearch.gov/{PAGE[key.split('/')[0]]}/"


def fetch(keys, net):
    def one(k):
        kind, name = k.split("/", 1)
        if kind == "fsi":
            return sorted((parse(r["Date"]), float(r[name])) for r in csv.DictReader(io.StringIO(net.text(FSI))) if r[name])
        together = ",".join(sorted(x.split("/", 1)[1] for x in keys if x.startswith(kind + "/")))
        rows = json.loads(net.get(API[kind] + together))[name]["timeseries"]["aggregation"]
        return sorted((parse(d), float(v)) for d, v in rows if v is not None)
    return each(keys, one)
