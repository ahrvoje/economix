"""EU financial sanctions, consolidated list (European Commission). Key: a sanctions programme of the file, for example UKR (Russia and
Ukraine), IRN, BLR, or All. The file is the list of today, so this module counts the names by the date on which they were listed.
Names that were removed later are not in the history."""
import csv
import datetime as dt
import io

from ..net import each

URL = "https://webgate.ec.europa.eu/fsd/fsf/public/files/csvFullSanctionsList_1_1/content?token=dG9rZW4tMjAxNw"     # public link of data.europa.eu


def page(key):
    return "https://data.europa.eu/data/datasets/consolidated-list-of-persons-groups-and-entities-subject-to-eu-financial-sanctions"


def fetch(keys, net):
    csv.field_size_limit(10 ** 8)
    names, today = {}, dt.date.today()
    for r in csv.DictReader(io.StringIO(net.text(URL)), delimiter=";"):
        names[r["Entity_LogicalId"]] = (r["Entity_Regulation_Programme"], (r["Entity_DesignationDate"] or r["Entity_Regulation_PublicationDate"])[:7])
    months = [f"{y}-{m:02d}" for y in range(2008, today.year + 1) for m in range(1, 13) if (y, m) <= (today.year, today.month)]

    def one(k):
        added = [d for programme, d in names.values() if k in ("All", programme)]
        if not added:
            raise LookupError("no data for this key")
        return [(dt.date(int(m[:4]), int(m[5:]), 1), float(sum(d <= m for d in added))) for m in months]
    return each(keys, one)
