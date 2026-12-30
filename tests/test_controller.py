"""The arithmetic of js/controller.js, with synthetic values that can be checked by hand.  py -m tests.run controller"""
import datetime as dt
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from collector import periods

ROOT = Path(__file__).parent.parent
TODAY = dt.date(2026, 12, 28)
AXES = periods.axes(TODAY)


def series(freq, values, unit="index", topic="Inflation", agg="last", points=None, **more):
    """A record as the collector writes it, from {period: value} on its own scale."""
    names = AXES[freq]
    v = [values.get(n) for n in names]
    while v and v[0] is None:
        v.pop(0)
    last = max(values)
    return {"name": "SYNTHETIC", "unit": unit, "freq": freq, "agg": agg, "topic": topic, "geo": "US", "source": "test", "page": "", "retrieved": "2026-12-28T06:00:00Z", "status": "ok",
            "last": [periods.parse(last).isoformat(), values[last]], "points": {freq: v, **(points or {})}, **more}


def months(f, first=(2023, 1), last=(2026, 11)):
    out, (y, m) = {}, first
    while (y, m) <= last:
        out[f"{y}-{m:02d}"] = f(y, m)
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    return out


class Controller(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.play = sync_playwright().start()
        cls.browser = cls.play.chromium.launch(channel="chrome")
        cls.page = cls.browser.new_page()
        cls.page.clock.install(time=dt.datetime(2026, 12, 28, 6, 30, tzinfo=dt.UTC))
        cls.page.goto((ROOT / "index.html").as_uri())
        days = {n: 100 + i for i, n in enumerate(AXES["1d"])}                   # 100 ... 199
        weeks = {n: 50 + i for i, n in enumerate(AXES["1w"])}
        cls.snap = {"format": 1, "time": "2026-12-28T06:00:00Z", "axes": AXES, "sources": {}, "geo": {}, "news": [], "events": [
            {"id": "e1", "time": "2027-01-10T13:30:00Z", "geo": "US", "name": "Consumer prices", "importance": 3, "source": "test", "unit": "%", "series": "t.poll", "basis": "yoy", "period": "2026-12", "actual": None, "consensus": 2.4, "previous": 2.5, "revised": None},
            {"id": "e2", "time": "2026-12-20T13:30:00Z", "geo": "US", "name": "Jobless rate", "importance": 3, "source": "test", "unit": "%", "series": "us.unemp", "basis": "level", "period": "2026-11", "actual": 7.3, "consensus": 7.1, "previous": 7.0, "revised": None},
            {"id": "e3", "time": "2027-01-08T13:30:00Z", "geo": "US", "name": "Jobs, wrong basis", "importance": 3, "source": "test", "unit": "", "series": "t.grow", "basis": "yoy", "period": "2026-12", "actual": None, "consensus": 105.6, "previous": 106.1, "revised": None},
            {"id": "e4", "time": "2027-01-08T13:30:00Z", "geo": "US", "name": "Jobs, other size", "importance": 3, "source": "test", "unit": "thousand", "series": "t.jobs", "basis": "diff", "period": "2026-12", "actual": None, "consensus": 150.0, "previous": 200.0, "revised": None}],
            "forecasts": {
                "t.rate.q": {"series": "t.rate", "basis": "level", "scale": "1q", "method": "official", "author": "Quarterly", "made": "2026-12-10", "points": [["2026-Q4", 4.5], ["2027-Q1", 4.7]]},
                "t.rate.y": {"series": "t.rate", "basis": "level", "scale": "1y", "method": "official", "author": "Annual", "made": "2026-12-02", "points": [["2026", 4.4], ["2030", 3.5]]},
                "us.weo.inflation.imf": {"series": "us.weo.inflation", "basis": "level", "scale": "1y", "method": "official", "author": "IMF", "made": "2026-10-10", "points": [["2026", 2.7], ["2027", 2.1]]},
                "t.gdp.f": {"series": "t.gdp", "basis": "qoq", "scale": "1q", "method": "model", "author": "Nowcast", "made": "2026-12-20", "points": [["2026-Q4", 0.8]]}},
            "series": {
                "t.grow": series("1m", months(lambda y, m: 100 * 1.02 ** (y - 2023) * (1 + m / 100))),         # 2 % more than a year ago in each month
                "t.poll": series("1m", months(lambda y, m: 100 * 1.025 ** (y - 2023))),
                "t.steady": series("1m", months(lambda y, m: 1.01 ** ((y - 2023) * 12 + m))),                       # 1 % more each month
                "t.flow": series("1m", months(lambda y, m: float(m)), unit="USD bn", agg="sum", topic="Economic activity"),
                "t.rate": series("1m", months(lambda y, m: 4.0 + m / 100), unit="%", topic="Bonds"),
                "t.base": series("1m", months(lambda y, m: 3.0), unit="%", topic="Bonds"),
                "t.copper": series("1m", {"2026-09": 453.59237, "2026-10": 400, "2026-11": 453.59237}, "US cents per pound"),
                "t.fx": series("1m", {"2026-09": 1.25, "2026-11": 1.6}, "USD per GBP"),
                "t.gdp": series("1q", {f"{y}-Q{q}": 100.0 * 1.01 ** ((y - 2020) * 4 + q) for y in range(2020, 2027) for q in (1, 2, 3, 4) if (y, q) < (2026, 4)}, topic="Economic activity"),
                "t.day": series("1d", days, unit="points", topic="Equities", points={"1w": list(weeks.values())}),
                "t.old": series("1d", {n: 1.0 + i for i, n in enumerate(AXES["1d"][:-12])}, unit="points", topic="Equities"),
                "t.close": series("1d", {AXES["1d"][-1]: 100}, unit="TWD", topic="Equities"),
                "t.zero": series("1m", {"2026-09": 0, "2026-10": 5, "2026-11": 6}),
                "t.gap": series("1m", {k: v for k, v in months(lambda y, m: 100 * 1.02 ** (y - 2023)).items() if k != "2024-12"}),
                "t.late": series("1m", {k: v for k, v in months(lambda y, m: 100 + m, last=(2026, 10)).items() if k != "2025-10"}),
                "t.conflict": series("1m", months(lambda y, m: 5.0), check={"source": "x", "period": "2026-11", "ours": 5, "theirs": 6, "agrees": False}),
                "t.failed": series("1m", months(lambda y, m: float(m)), status="stale"),
                "t.jobs": series("1m", months(lambda y, m: 150.0 + 0.2 * (12 * (y - 2023) + m)), unit="mn persons", topic="Economic activity"),
                "t.share": series("1m", months(lambda y, m: 0.031), unit="fraction (0.01 = 1 %)", topic="Economic activity"),
                "t.grade": series("1m", months(lambda y, m: 12.0 if (y, m) == (2026, 11) else 11.0), unit="grade (21 = AAA, 12 = BBB-, 0 = default)", topic="Credit"),
                "us.unemp": series("1m", months(lambda y, m: 4.0 + (y - 2023)), unit="%", topic="Economic activity"),
                "us.cpi": series("1m", months(lambda y, m: 100.0 * 1.03 ** (y - 2023)), points={"1y": [100.0, 103.0, 106.09]  + [None]}),
            }}

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.play.stop()

    def line(self, spec, scale="1m"):
        return self.page.evaluate("""([snap, spec, scale]) => { economix.index([snap.time.replaceAll(':', '')]); economix.snapshot(snap); return economix.controller.open(snap.time.replaceAll(':', '')).then(v => { const l = v.line(spec, scale); return { ...l, table: economix.controller.withEstimate(l) }; }); }""", [self.snap, spec, scale])

    def test_london_metal_conversion(self):
        x = self.line("t.copper@gbptonne:t.fx")
        self.assertEqual(x["unit"], "GBP per tonne")
        self.assertAlmostEqual(x["last"], 6250)
        self.assertAlmostEqual(x["prev"], 8000)
        self.assertIsNone(x["v"][x["p"].index("2026-10")])
        self.assertTrue(self.line("t.copper@gbptonne:t.rate")["missing"])

    def test_year_on_year(self):
        x = self.line("t.grow@yoy")
        self.assertAlmostEqual(x["last"], 2.0, places=9)
        self.assertEqual((x["unit"], x["tag"], x["p"][x["i"]], x["lastText"]), ("%", "y/y", "2026-11", "2.0%"))
        self.assertIsNone(x["v"][x["p"].index("2023-12")], "no base in the first year")

    def test_latest_equivalent_rate(self):
        snap = {**self.snap, "series": {"cn.cpi": self.snap["series"]["t.grow"],
                "cn.cpi_yoy": series("1m", {"2026-12": 1.6}, "%")}}
        data = self.page.evaluate("""async snap => {
            const name = snap.time.replaceAll(':', '');
            economix.index([name]); economix.snapshot(snap);
            const view = await economix.controller.open(name);
            return [['cn.cpi@yoy', 'cn.cpi_yoy'], ['cn.cpi_yoy', 'cn.cpi@yoy']].map(specs => {
                const l = view.first(specs, 'SYNTHETIC');
                return [l.last, l.p[l.i]];
            });
        }""", snap)
        self.assertEqual(data, [[1.6, "2026-12"]] * 2)

    def test_real_rate_uses_the_same_inflation_release(self):
        snap = {**self.snap, "series": {"cn.cpi": self.snap["series"]["t.grow"],
                "cn.cpi_yoy": {**series("1m", {"2026-12": 1.6}, "%"), "source": "new"},
                "cn.policy": series("1m", {"2026-12": 3.0}, "%")}}
        data = self.page.evaluate("""async snap => {
            const name = snap.time.replaceAll(':', '');
            economix.index([name]); economix.snapshot(snap);
            const view = await economix.controller.open(name);
            const real = view.line('cn.policy@real:cn.cpi');
            return [real.last, real.source];
        }""", snap)
        self.assertEqual(data, [1.4, "test / new"])

    def test_changes(self):
        self.assertAlmostEqual(self.line("t.steady@chg")["last"], 1.0, places=9)
        self.assertAlmostEqual(self.line("t.steady@3m")["last"], (1.01 ** 12 - 1) * 100, places=6)
        self.assertAlmostEqual(self.line("t.steady@saar")["last"], (1.01 ** 12 - 1) * 100, places=6)
        self.assertAlmostEqual(self.line("t.gdp@saar", "1q")["last"], (1.01 ** 4 - 1) * 100, places=6)
        self.assertAlmostEqual(self.line("t.flow@diff")["last"], 1.0)
        self.assertAlmostEqual(self.line("t.flow@roll")["last"], sum(range(1, 13)))
        self.assertAlmostEqual(self.line("t.steady@index")["v"][-13], 100 * 1.01 ** 35, places=6)

    def test_two_series(self):
        self.assertAlmostEqual(self.line("t.rate@spread:t.base")["last"], 111.0)
        self.assertEqual(self.line("t.rate@spread:t.base")["lastText"], "111bp")
        self.assertAlmostEqual(self.line("t.rate@minus:t.base")["last"], 1.11)
        self.assertAlmostEqual(self.line("t.rate@ratio:t.base")["last"], 4.11 / 3)
        self.assertAlmostEqual(self.line("t.rate@share:t.base")["last"], 137.0)
        self.assertAlmostEqual(self.line("t.rate@real:t.grow")["last"], 2.11, places=9)

    def test_rates_move_in_basis_points(self):
        self.assertAlmostEqual(self.line("t.rate@move")["last"], 1.0, places=6)
        self.assertAlmostEqual(self.line("t.rate@year")["last"], 0.0)
        self.assertEqual(self.line("t.rate@move")["unit"], "bp")
        self.assertAlmostEqual(self.line("t.steady@move")["last"], 1.0, places=9)

    def test_daily_year_on_year(self):
        """100 days do not reach one year back, so the base comes from the weekly values."""
        x = self.line("t.day@yoy", "1d")
        base = dict(zip(AXES["1w"], self.snap["series"]["t.day"]["points"]["1w"]))
        friday = periods.label("1w", dt.date(2026, 12, 28) - dt.timedelta(364))
        self.assertAlmostEqual(x["last"], (199 / base[friday] - 1) * 100, places=9)

    def test_scale(self):
        self.assertEqual(self.line("t.gdp@yoy", "1d")["scale"], "1q", "the next coarser scale that exists")
        self.assertEqual(self.line("t.day", "1y")["scale"], "1w", "or the coarsest one")
        self.assertTrue(self.line("t.gdp@chg~1m")["missing"], "a fixed scale has no substitute")
        self.assertEqual(self.line("t.day@chg~1w", "1y")["scale"], "1w")

    def group(self, lines, **card):
        return self.page.evaluate("""([snap, lines, card]) => { economix.index([snap.time.replaceAll(':', '')]); economix.snapshot(snap); return economix.controller.open(snap.time.replaceAll(':', '')).then(v => v.group(lines, card)); }""", [self.snap, lines, card])

    def test_natural_interval(self):
        """Without a wish, a line has the interval of its data. The lines of one plot share the longest one."""
        self.assertEqual([self.line(s, None)["scale"] for s in ("t.day", "t.grow", "t.gdp")], ["1d", "1m", "1q"])
        self.assertEqual([x["scale"] for x in self.group([["a", "t.grow@yoy"], ["b", "t.rate"]])], ["1m", "1m"])
        self.assertEqual([x["scale"] for x in self.group([["a", "t.gdp@yoy"], ["b", "t.gdp@chg"]])], ["1q", "1q"])
        self.assertEqual([x["scale"] for x in self.group([["a", "t.gdp@yoy"], ["b", "t.grow@yoy"]])], ["1q", "1m"], "quarterly data joins a monthly plot")
        self.assertEqual([x["scale"] for x in self.group([["a", "t.day"]], natural="1w")], ["1w"], "the card fixes the interval")
        self.assertEqual(self.group([["a", "no.such", "t.grow"]])[0]["id"], "t.grow", "the first series that exists")

    def test_fixed_history_before_rebasing(self):
        long, short = self.group([["complete", "t.grow"], ["late start", "t.zero"]], years=2, rebase=True)
        self.assertEqual(len(long["p"]), 25)
        self.assertEqual(long["p"], short["p"])
        self.assertEqual((long["start"], short["start"]), ("2024-12", "2026-10"))
        self.assertEqual(long["y"][0], 0)
        self.assertIsNone(short["y"][0])
        self.assertAlmostEqual(self.line("t.grow@move2y~1m")["last"], (1.02 ** 2 - 1) * 100)
        yields, = self.group([["yield", "t.rate"]], years=4)
        self.assertEqual((yields["scale"], len(yields["p"]), yields["p"][0]), ("1m", 49, "2022-12"))
        self.assertEqual(len(self.line("t.grow")["p"]), 100)

    def test_common_start(self):
        """Lines with different units show the change since their common start; the values stay as published."""
        a, b = self.group([["a", "t.steady"], ["b", "t.flow"]])
        self.assertEqual((a["start"], a["y"][a["p"].index("2023-01")], b["y"][b["p"].index("2023-01")]), ("2023-01", 0, 0))
        self.assertAlmostEqual(a["y"][a["p"].index("2024-01")], (1.01 ** 12 - 1) * 100, places=9)
        self.assertAlmostEqual(b["y"][b["i"]], 1000.0, places=9)
        self.assertEqual(b["lastText"], "11.00")
        self.assertNotIn("y", self.group([["a", "t.grow"], ["b", "t.poll"]])[0], "the same unit: the published values")
        self.assertIn("y", self.group([["a", "t.grow"], ["b", "t.poll"]], rebase=True)[0])
        x = self.group([["a", "t.grow@yoy"], ["b", "t.poll@yoy"]], rebase=True)[0]
        self.assertAlmostEqual(x["est"][0]["y"], (x["est"][0]["v"] / x["v"][x["p"].index(x["start"])] - 1) * 100, places=9)

    def test_separate_price_histories(self):
        """A new close after a market holiday must not remove the other market's history."""
        a, b = self.group([["a", "t.old"], ["b", "t.close"]])
        self.assertEqual((a["start"], b["start"]), (AXES["1d"][0], AXES["1d"][-1]))
        self.assertAlmostEqual(a["y"][a["i"]], 8700)
        self.assertEqual(b["y"][b["i"]], 0)
        z = self.group([["a", "t.zero"]], rebase=True)[0]
        self.assertEqual(z["start"], "2026-10")
        self.assertAlmostEqual(z["y"][z["i"]], 20)

    def test_missing_month_is_not_a_zero_price(self):
        self.assertAlmostEqual(self.line("t.gap@yoy")["est"][0]["v"], 2, places=9)

    def test_period_changes_need_adjacent_months(self):
        for show in ("chg", "diff", "saar"):
            x = self.line("t.gap@" + show)
            self.assertIsNone(x["v"][x["p"].index("2025-01")], show)
            self.assertEqual(x["v"][x["p"].index("2025-02")], 0)
        x = self.line("t.gap@yoy")
        self.assertIsNone(x["v"][x["p"].index("2025-12")])

    def test_shares_and_grades(self):
        """A share of 1 is shown in %, a credit rating in letters."""
        self.assertEqual(self.line("t.share")["lastText"], "3.1%")
        self.assertEqual((self.line("t.grade")["lastText"], self.line("t.grade")["stepText"]), ("BBB−", "+1"))

    def test_estimates(self):
        """Poll before own calculation; official forecast for years; one value for each period; none in the past."""
        x = self.line("t.poll@yoy")
        self.assertEqual([(e["p"], e["v"], e["method"]) for e in x["est"]], [("2026-12", 2.4, "poll")])
        self.assertEqual(x["table"], "2.5% (2.4%)")
        x = self.line("t.grow@yoy")
        self.assertEqual([(e["p"], e["method"]) for e in x["est"]], [("2026-12", "model")])
        self.assertAlmostEqual(x["est"][0]["v"], 2.0, places=9)
        x = self.line("t.gdp@chg", "1q")
        self.assertEqual([(e["p"], e["v"]) for e in x["est"]], [("2026-Q4", 0.8)])
        x = self.line("us.cpi@yoy", "1y")
        self.assertEqual([(e["p"], e["v"], e["method"]) for e in x["est"]], [("2026", 2.7, "official"), ("2027", 2.1, "official")])
        self.assertAlmostEqual(x["last"], 3.0, places=9)
        self.assertEqual(self.line("t.gdp@yoy", "1q")["est"][0]["method"], "model", "a forecast on another basis does not count")

    def test_event_must_fit_its_series(self):
        """A calendar link with a wrong basis gives no estimate. A link with another size (thousand and mn) is converted."""
        self.assertEqual([e["method"] for e in self.line("t.grow@yoy")["est"]], ["model"])
        x = self.line("t.jobs@diff")
        self.assertEqual([(e["method"], round(e["v"], 9)) for e in x["est"]], [("poll", 0.15)])
        self.assertAlmostEqual(x["last"], 0.2)

    def test_forecast_basis_and_horizon(self):
        self.assertEqual(self.line("us.cpi", "1y")["est"], [], "a percentage forecast cannot extend a price index")
        rate = self.line("t.rate")
        self.assertEqual([(x["p"], x["v"]) for x in rate["est"]], [("2026-Q4", 4.5), ("2027-Q1", 4.7), ("2030", 3.5)])
        self.assertEqual(len(rate["est"][0]["all"]), 2)

    def test_change_of_price_index_base(self):
        forecasts = {basis: {"series": "us.cpi.nsa", "scale": "1m", "basis": basis, "method": "model",
                             "author": "SYNTHETIC", "made": "2026-12-01", "points": [["2026-12", v]]}
                     for basis, v in (("yoy", 3.5), ("level", 300))}
        snap = {**self.snap, "series": {"us.cpi.nsa2010": self.snap["series"]["t.grow"]}, "forecasts": forecasts}
        data = self.page.evaluate("""async snap => {
            const name = snap.time.replaceAll(':', '');
            economix.index([name]); economix.snapshot(snap);
            const view = await economix.controller.open(name);
            return ['us.cpi.nsa2010@yoy', 'us.cpi.nsa2010'].map(s => view.line(s).est.map(e => e.v));
        }""", snap)
        self.assertEqual(data, [[3.5], []])

    def test_derived_series_uses_both_statuses(self):
        self.assertTrue(self.line("t.rate@minus:t.failed")["stale"])
        self.assertTrue(self.line("t.rate@ratio:t.conflict")["conflict"])

    def test_large_plot_identifies_estimates(self):
        labels = self.page.evaluate("""async snap => {
            const name = snap.time.replaceAll(':', '');
            economix.index([name]); economix.snapshot(snap);
            const view = await economix.controller.open(name);
            const card = {title:'SYNTHETIC', short:'TEST', lines:[['a','t.rate'],['b','t.poll@yoy'],['c','t.grow@yoy'],['d','t.base']]};
            const svg = economix.forms.line(card, view, 560, 300).svg;
            return new DOMParser().parseFromString('<svg>' + svg + '</svg>', 'image/svg+xml').documentElement.textContent;
        }""", self.snap)
        for label in ("official", "2026-12-10", "poll", "model"):
            self.assertIn(label, labels)
        self.assertEqual(labels.count("days old"), 4)

    def test_age(self):
        self.assertFalse(self.line("t.grow")["stale"])
        x = self.line("t.old", "1d")
        self.assertTrue(x["stale"])
        self.assertEqual((x["state"], x["age"]), ("off", 18))

    def test_age_of_last_valid_change(self):
        x = self.line("t.late@yoy")
        self.assertEqual((x["p"][x["i"]], x["date"], x["age"], x["stale"]), ("2026-09", "2026-09", 89, True))
        self.assertFalse(self.line("t.late")["stale"])

    def test_conflict_and_missing(self):
        conflict = self.line("t.conflict")
        self.assertEqual((conflict["conflict"]["theirs"], conflict["state"]), (6, "flat"))
        failed = self.line("t.failed")
        self.assertEqual((failed["stale"], failed["state"], failed["last"]), (True, "off", 11))
        x = self.line("no.such.series@yoy")
        self.assertEqual((x["missing"], x["state"], x["table"]), (True, "off", "–"))

    def test_tile_status(self):
        tile = self.page.evaluate("""async snap => {
            const name = snap.time.replaceAll(':', '');
            economix.index([name]); economix.snapshot(snap);
            const view = await economix.controller.open(name);
            const card = {title:'SYNTHETIC', short:'TEST', lines:[['a','t.failed'],['b','t.conflict'],['c','t.grow'],['d','no.such']]};
            return economix.forms.line(card, view, 40, 24).svg;
        }""", self.snap)
        self.assertIn('class="conflict"', tile)
        self.assertEqual(tile.count('fill="var(--off)"'), 2)

    def test_colour(self):
        """Direction and meaning are different things."""
        self.assertEqual(self.line("us.unemp")["state"], "flat", "7 % is the centre of the rule")
        self.assertEqual(self.line("us.cpi@yoy")["state"], "good" if self.line("us.cpi@yoy")["score"] > 0.15 else "flat")
        self.assertEqual(self.line("t.day", "1d")["state"], "good", "no rule: a rise is green")

    def test_meaning(self):
        """The rule of a published rate is the rule of the calculated one, and similar names do not share a rule by accident."""
        want = {"us.cpi@yoy": {"target": 2}, "gb.cpi_yoy.core": {"target": 2}, "tr.cpi_yoy": {"target": 3.5}, "now.us.cpi_core_yoy": {"target": 2}, "gb.wages_yoy": {"target": 3}, "gb.gdp_qoq": {"centre": 0.1},
                "us.bci.x.costs": {"rank": -1}, "us.bci.x": {"rank": 1}, "us.capex.software": {"up": 0}, "eq.us.cape": {"rank": -1}, "risk.us.growth_at_risk.p50": {"centre": 1}, "risk.us.ciss": {"rank": -1},
                "us.y10": {"up": -1}, "en.brent": {"up": -1}, "en.us_crude_stocks": {"up": 1}, "cmd.gold": {"up": 0}, "ea.cpi_contrib.food": {"up": -1}, "it.loans_firms_yoy": {"target": 4}, "us.weo.unemp": {"centre": 7}, "fx.eurusd": {"up": 0}}
        snap = {**self.snap, "series": {k.split("@")[0]: series("1m", months(lambda y, m: 3.0), unit="%") for k in want}, "forecasts": {}, "events": []}
        got = self.page.evaluate("""([snap, keys]) => { economix.index([snap.time.replaceAll(':', '')]); economix.snapshot(snap); return economix.controller.open(snap.time.replaceAll(':', '')).then(v => keys.map(k => v.line(k).rule)); }""", [snap, list(want)])
        for (k, w), g in zip(want.items(), got):
            self.assertEqual({x: g.get(x) for x in w}, w, k)

    def test_events(self):
        e = self.page.evaluate("([snap]) => { economix.index([snap.time.replaceAll(':', '')]); economix.snapshot(snap); return economix.controller.open(snap.time.replaceAll(':', '')).then(v => v.events()); }", [self.snap])
        jobs = next(x for x in e if x["id"] == "e2")
        self.assertAlmostEqual(jobs["surprise"], 0.2)
        self.assertEqual((jobs["state"], jobs["past"], jobs["text"]["actual"]), ("bad", True, "7.3%"), "more unemployment than expected is bad")
        when = self.line("t.poll@when")
        self.assertEqual((when["lastText"], when["stepText"]), ("10 Jan", "in 13 days"))

    def test_dates_without_hours_and_intrahour_release(self):
        test = self.snap["events"][0]
        snap = {**self.snap, "events": [{**test, "time": "2026-12-28T00:00:00Z", "date_only": True}]}
        data = self.page.evaluate("""async snap => {
            const name = snap.time.replaceAll(':', ''), now = Date.now;
            economix.index([name]);
            async function view() { economix.snapshot(snap); return economix.controller.open(name); }
            try {
                Date.now = () => Date.parse('2026-12-28T06:25:00Z');
                const day = await view(), today = day.line('t.poll@when').stepText, past = day.events()[0].past;
                Date.now = () => Date.parse('2026-12-28T23:01:00Z');
                const tomorrow = day.events()[0].past;
                snap.events = [{...snap.events[0], time: '2026-12-28T06:30:00Z', date_only: false}];
                Date.now = () => Date.parse('2026-12-28T06:29:00Z');
                const timed = await view(), before = timed.line('t.poll@when').missing;
                Date.now = () => Date.parse('2026-12-28T06:31:00Z');
                return [today, past, tomorrow, before, timed.line('t.poll@when').missing];
            } finally { Date.now = now; }
        }""", snap)
        self.assertEqual(data, ["today", False, True, False, True])

    def test_calendar_order_and_hit_testing(self):
        events = [{**self.snap["events"][1], "time": f"2026-12-{d}T12:00:00Z", "name": f"TEST {d}", "id": f"r{d}", "importance": 1 + d % 3}
                  for d in (30, 25, 28, 27, 24, 31, 26, 29)]
        ordered = self.page.evaluate("""async snap => {
            const name = snap.time.replaceAll(':', '');
            economix.index([name]); economix.snapshot(snap);
            const v = await economix.controller.open(name), card = {title:'SYNTHETIC',short:'TEST'};
            const calendar = economix.forms.calendar(card, v, 870, 54);
            const values = (plot, xs, ys) => xs.flatMap(x=>ys.map(y=>plot.hover(x,y).title.slice(-2)));
            return [values(calendar, [10,445], [16,26,36,46]), ...[true,false].map(released =>
                values(economix.forms.events({...card,released}, v, 280, 191), [10,150], [20,110]))];
        }""", {**self.snap, "events": events})
        past, future = ["27", "26", "25", "24"], ["28", "29", "30", "31"]
        self.assertEqual(ordered, [past + future, past, future])

    def test_calendar_vintage_and_units(self):
        """Only a matching period can show the snapshot value. A revision cannot become a surprise."""
        past = {**self.snap["events"][1], "actual": None, "revised": 7.1}
        gdp = {**self.snap["events"][0], "series": "t.gdp", "basis": "qoq", "period": "2026-Q4", "previous": 1.0, "consensus": 1.1}
        snap = {**self.snap, "events": [past, {**past, "period": "2026-12"}, {**past, "time": gdp["time"]}, gdp],
                "series": {**self.snap["series"], "t.gdp": {**self.snap["series"]["t.gdp"], "unit": "USD mn"}}}
        results, estimate = self.page.evaluate("""snap => {
            const name = snap.time.replaceAll(':', '');
            economix.index([name]); economix.snapshot(snap);
            return economix.controller.open(name).then(v => [v.events(), v.line('t.gdp@chg').est[0]]);
        }""", snap)
        current = results[0]
        self.assertIsNone(current["actual"])
        self.assertIsNone(current["surprise"])
        self.assertEqual(current["text"]["revised"], "7.1%")
        self.assertEqual([x["text"]["observed"] for x in results], ["7.0%", "", "", ""])
        self.assertEqual((estimate["method"], estimate["v"]), ("poll", 1.1))


if __name__ == "__main__":
    unittest.main()
