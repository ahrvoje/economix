"""ESMA European Rating Platform, the official register of credit ratings in the EU. Key: AGENCY/COUNTRY, for example sp/HR, moodys/IT, fitch/FR:
the long-term rating of the central government in foreign currency. The register has text grades, so the value is the place of the grade in the
usual list: 21 = AAA (Aaa), 12 = BBB- (Baa3, lowest investment grade), 0 = default. It is a list of decisions since July 2015: each day has a value."""
import datetime as dt
import json
from collections import defaultdict
from itertools import pairwise
from urllib.parse import quote

from ..net import each
from ..periods import DAY, parse

URL = "https://registers.esma.europa.eu/solr/esma_registers_radar/select?wt=json&rows=60000&q={}&fl={}"
STATES = '+type_s:parent +ratingTypeSubtype:"Sovereign and Public Finance / State rating" +ratedObjectCode:ISR +craName:(standard* moody* fitch*)'
AGENCY = {"STPGB": "sp", "MDYGB": "moodys", "FITGB": "fitch"}
GRADES = "C CC CCC- CCC CCC+ B- B B+ BB- BB BB+ BBB- BBB BBB+ A- A A+ AA- AA AA+ AAA".split()
MOODYS = "C Ca Caa3 Caa2 Caa1 B3 B2 B1 Ba3 Ba2 Ba1 Baa3 Baa2 Baa1 A3 A2 A1 Aa3 Aa2 Aa1 Aaa".split()
VALUE = {g: float(i) for names in (GRADES, MOODYS) for i, g in enumerate(names, 1)} | dict.fromkeys(("D", "SD", "RD"), 0.0)
OTHER = ("Sharjah", "Abu Dhabi", "Ras Al Khaimah", "Republic of the Congo, Government", "Bank", "Certificate Of Deposit", "National Long Term")     # not the central government, or not its issuer rating


def page(key):
    return "https://registers.esma.europa.eu/publication/searchRegister?core=esma_registers_radar"


def fetch(keys, net):
    def ask(q, fields):
        return json.loads(net.get(URL.format(quote(q), fields)))["response"]["docs"]
    who, acts = {}, defaultdict(list)
    for d in ask(STATES, "id,craCode,countryCode,issuerName,issuerRatingName,timeHorizonType,localForeignCurrencyCode"):
        name = d["issuerName"] + d.get("issuerRatingName", "")
        if (d["timeHorizonType"], d["localForeignCurrencyCode"]) == ("L", "FC") and not any(x in name for x in OTHER):
            who[d["id"]] = f"{AGENCY[d['craCode']]}/{d['countryCode']}"
    for a in ask('{!child of="type_s:parent"}' + STATES, "parent_id,actionsActionType,actionsRatingValueLabel,actionsRacValidityDatetimeStr"):
        grade, ends = a.get("actionsRatingValueLabel"), a["actionsActionType"] == "WD"
        if a["parent_id"] in who and (grade or ends):
            acts[who[a["parent_id"]]].append((parse(a["actionsRacValidityDatetimeStr"]), ends, grade))

    def one(k):
        if k not in acts:
            raise LookupError("no rating of this agency for this country")
        steps = sorted(acts[k], key=lambda x: x[:2]) + [(dt.date.today() + DAY, True, None)]
        return [(day + DAY * i, VALUE[grade]) for (day, ends, grade), (end, *_) in pairwise(steps) if not ends for i in range((end - day).days)]
    return each(keys, one)
