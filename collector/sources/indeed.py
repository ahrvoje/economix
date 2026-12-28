"""Indeed Hiring Lab, files on GitHub. Keys: postings/COUNTRY (index of job postings, seasonally adjusted, daily)
and wages/COUNTRY (yearly growth of posted wages, mean of 3 months, as a fraction: 0.03 = 3 %). COUNTRY is for example DE, or EA."""
import csv
import datetime as dt
import io

from ..net import each

POSTINGS = "https://raw.githubusercontent.com/hiring-lab/job_postings_tracker/master/{0}/aggregate_job_postings_{0}.csv"
WAGES = "https://raw.githubusercontent.com/hiring-lab/indeed-wage-tracker/main/posted-wage-growth-by-country.csv"


def page(key):
    return "https://github.com/hiring-lab/" + ("job_postings_tracker" if key.startswith("postings/") else "indeed-wage-tracker")


def fetch(keys, net):
    def one(k):
        kind, country = k.split("/")
        rows = csv.DictReader(io.StringIO(net.text(POSTINGS.format(country) if kind == "postings" else WAGES)))
        if kind == "postings":
            out = [(dt.date.fromisoformat(r["date"]), float(r["indeed_job_postings_index_SA"])) for r in rows if r["variable"] == "total postings"]
        else:
            out = [(dt.datetime.strptime(r["month"], "%b-%y").date(), float(r["posted_wage_growth_yoy_3moavg"]))
                   for r in rows if r["jobcountry"] == country and r["posted_wage_growth_yoy_3moavg"] != "NA"]
        if not out:
            raise LookupError("no values")
        return sorted(out)
    return each(keys, one, 4)
