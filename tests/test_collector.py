"""Contracts of the collector. No network.  py -m unittest tests.test_collector"""
import datetime as dt
import http.server
import json
import re
import tempfile
import threading
import time
import unittest
import unittest.mock
from pathlib import Path
from types import SimpleNamespace

from collector import check, collect, periods, registry, snapshot, sources
from collector.catalogue import load
from collector.model import E, S
from collector.net import Net

D = dt.date
NOW = dt.datetime(2026, 12, 28, 6, tzinfo=dt.UTC)
TODAY = D(2026, 12, 28)


class Periods(unittest.TestCase):
    def test_effective_dates(self):
        days = {TODAY - dt.timedelta(days=2): 5.0, TODAY: 4.5, TODAY + dt.timedelta(days=1): 4.0}
        self.assertEqual(periods.in_force(days, TODAY), [(D(2026, 12, 26), 5.0), (D(2026, 12, 27), 5.0), (TODAY, 4.5)])

    def test_axes(self):
        for scale, names in periods.axes(TODAY).items():
            self.assertEqual((len(names), len(set(names))), (periods.POINTS, periods.POINTS), scale)
            self.assertEqual(names, sorted(names), scale)
            self.assertTrue(all(periods.label(scale, periods.parse(n)) == n for n in names), scale)

    def test_incomplete_period(self):
        """The current month counts for a price, but not for a sum or an average."""
        axs = periods.axes(TODAY)
        days = [(TODAY - dt.timedelta(n), 2.0) for n in range(800, -1, -1) if (TODAY - dt.timedelta(n)).weekday() < 5]
        self.assertEqual(axs["1m"][-1], "2026-12")
        self.assertIsNotNone(periods.resample(days, "1d", "last", axs)["1m"][-1])
        for agg in ("sum", "avg"):
            m = periods.resample(days, "1d", agg, axs)["1m"]
            self.assertIsNone(m[-1], agg)
            self.assertIsNotNone(m[-2], agg)

    def test_no_finer_scale(self):
        got = periods.resample([(D(2026, m, 1), float(m)) for m in range(1, 12)], "1m", "last", periods.axes(TODAY))
        self.assertFalse({"1d", "1w"} & {k for k, v in got.items() if v})

    def test_sum_and_average(self):
        axs, months = periods.axes(TODAY), [(D(2025, m, 1), float(m)) for m in range(1, 13)]

        def year(points, agg, scale="1y", name="2025"):
            v = periods.resample(points, "1m", agg, axs).get(scale, [])
            return dict(zip(reversed(axs[scale]), reversed(v))).get(name)
        self.assertEqual(year(months, "avg"), 6.5)
        self.assertEqual(year(months, "sum"), 78)
        self.assertEqual([year(months, "sum", "1q", f"2025-Q{q}") for q in (1, 2, 3, 4)], [6, 15, 24, 33])
        hole = [x for x in months if x[0].month != 10]
        self.assertIsNone(year(hole, "sum"), "a sum with a missing month misleads")
        self.assertAlmostEqual(year(hole, "avg"), 68 / 11)
        self.assertIsNone(year(months[:11], "avg"), "the year is not over")

    def test_four_weeks_per_month(self):
        pts = [(D(2026, m, d), float(d)) for m in range(1, 5) for d in (7, 14, 21, 28)]
        axes = periods.axes(D(2026, 4, 25))
        got = periods.resample(pts[:-1], "1w", "avg", axes)
        self.assertEqual(got["1m"], [17.5, 17.5, 17.5, None])
        self.assertEqual(got["1q"], [17.5, None])
        missing = periods.resample(pts[:5] + pts[6:-1], "1w", "sum", axes)
        self.assertEqual(missing["1m"], [70, None, 70, None])
        self.assertNotIn("1q", missing)

    def test_start_in_the_middle(self):
        """The first month of a daily flow that starts on the 15th is not a full month."""
        days = [D(2026, 7, 15) + dt.timedelta(n) for n in range(100)]
        v = periods.resample([(d, 1.0) for d in days if d.weekday() < 5], "1d", "sum", periods.axes(TODAY))["1m"]
        self.assertEqual([x for x in v if x is not None], [21.0, 22.0])

    def test_month_that_ends_on_a_weekend(self):
        days = [(d, 1.0) for d in (D(2026, 9, 1) + dt.timedelta(n) for n in range(60)) if d.weekday() < 5]        # last value Friday 30 October
        v = periods.resample(days, "1d", "sum", periods.axes(TODAY))["1m"]
        self.assertEqual([x for x in v if x is not None], [22.0, 22.0])

    def test_internal_gap(self):
        days = [(d, 1.0) for d in (D(2026, 9, 1) + dt.timedelta(n) for n in range(60)) if d.weekday() < 5]
        axs = periods.axes(TODAY)
        del days[6]
        self.assertEqual([v for v in periods.resample(days, "1d", "sum", axs)["1m"] if v is not None], [22])
        self.assertEqual([v for v in periods.resample(days, "1d", "avg", axs)["1m"] if v is not None], [1, 1])
        del days[2:12]
        self.assertEqual([v for v in periods.resample(days, "1d", "avg", axs)["1m"] if v is not None], [1])


class Snapshots(unittest.TestCase):
    def test_quarterly_base_and_independent_changes(self):
        with tempfile.TemporaryDirectory() as d:
            snap = {"format": 1, "time": "2027-03-31T21:59:59Z", "axes": {"1d": list(range(100))},
                    "series": {"x": {"points": {"1d": list(range(100))}, "error": "old"}, "remove": {}}}
            before = snapshot.write(d, snap)
            for month, hour in (("03", "22"), ("06", "22"), ("09", "22"), ("12", "23")):
                # Midnight in Zagreb, still the previous date in UTC.
                day = "30" if month in ("06", "09") else "31"
                snap["time"] = f"2027-{month}-{day}T{hour}:00:00Z"
                base = snapshot.write(d, snap)
                self.assertNotIn("base", snapshot._file(d, base.name))
                self.assertEqual(snapshot.read(d, base.name), snap)
                middle = snapshot.write(d, dict(snap, time=snap["time"].replace(":00Z", ":01Z")))
                values = list(range(5, 105))
                values[2:4] = [None, -1]
                new = dict(snap, time=snap["time"].replace(":00Z", ":02Z"), axes={"1d": list(range(5, 105))},
                           series={"x": {"points": {"1d": values}}, "added": {"empty": [], "value": None}})
                last = snapshot.write(d, new)
                self.assertEqual(snapshot._file(d, last.name)["base"], base.stem)
                middle.write_text("damaged", encoding="utf-8")
                self.assertEqual(snapshot.read(d, last.name), new)
                self.assertEqual(snapshot.read(d, base.name), snap)
            self.assertTrue(before.exists())

    def test_incomplete_latest_does_not_stop_the_next_update(self):
        with tempfile.TemporaryDirectory() as d:
            snap = {"format": 1, "time": "2026-12-28T06:00:00Z", "series": {"test": {}}, "axes": periods.axes(TODAY)}
            path = snapshot.write(d, snap)
            damaged = path.with_name("2026-12-28T070000Z.js")
            damaged.write_text("economix.snapshot(", encoding="utf-8")
            with unittest.mock.patch("builtins.print") as warn:
                old = collect.previous(d)
            self.assertEqual(old["series"], snap["series"])
            self.assertEqual(old["events"], [])
            self.assertIn(damaged.name, str(warn.call_args))
            self.assertEqual(damaged.read_text("utf-8"), "economix.snapshot(")

    def test_validate_periods_and_values(self):
        axes = periods.axes(TODAY)
        old = {"series": {}}
        record = {"status": "ok", "freq": "1m", "points": {"1m": [1, None, 2]}, "last": ["2026-12-01", 2]}
        snap = {"series": {"test": record}, "axes": axes, "forecasts": {}}
        collect.validate(snap, old)
        for points in ({"1d": [1]}, {"1m": []}, {"1m": [float("inf")]}, {"1m": [True]}, {"1m": [None]}):
            with self.subTest(points=points), self.assertRaises(SystemExit):
                collect.validate({**snap, "series": {"test": {**record, "points": points}}}, old)
        with self.assertRaises(SystemExit):
            collect.validate({**snap, "axes": {**axes, "1w": axes["1w"][::-1]}}, old)

    def test_writer_cannot_change_a_published_file(self):
        """A second writer can start after publication, before the first temporary file is gone."""
        with tempfile.TemporaryDirectory() as d:
            snap = {"format": 1, "time": "2026-12-28T06:00:00Z", "series": {}}
            link = snapshot.os.link

            def publish(temp, path):
                link(temp, path)
                with self.assertRaises(FileExistsError):
                    snapshot.write(d, {**snap, "series": {"changed": 1}})
                self.assertEqual(snapshot.read(d, path.name), snap)

            with unittest.mock.patch.object(snapshot.os, "link", publish):
                snapshot.write(d, snap)

    def test_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            snap = {"format": 1, "time": "2026-12-28T06:00:00Z", "series": {}}
            path = snapshot.write(d, snap)
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                snapshot.write(d, {**snap, "series": {"changed": 1}})
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual([p.name for p in path.parent.iterdir()], [path.name], "no temporary file stays")
            self.assertEqual(json.loads(re.fullmatch(r"economix\.index\((.*)\);\n", (Path(d) / "index.js").read_text())[1]), ["2026-12-28T060000Z"])
            self.assertEqual(snapshot.read(d, path.name), snap)


class Limits(unittest.TestCase):
    def test_daily_limit_stops_other_batches(self):
        net = unittest.mock.Mock()
        net.get.return_value = b'{"status":"REQUEST_FAILED","message":["daily threshold reached"]}'
        keys = [f"TEST{i}@30" for i in range(28)]
        result = sources.source("bls").fetch(keys, net)
        self.assertEqual(net.get.call_count, 1)
        self.assertEqual(set(result), set(keys))
        self.assertTrue(all(isinstance(v, RuntimeError) for v in result.values()))

    """No source and no server can hold the run."""
    @classmethod
    def setUpClass(cls):
        class Server(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path == "/quota":
                    self.send_error(429)
                    return
                self.send_response(200)
                self.send_header("Content-Length", "2" if self.path == "/ok" else "1000000")
                self.end_headers()
                try:
                    for _ in range(1 if self.path == "/ok" else 500):
                        self.wfile.write(b"ok" if self.path == "/ok" else b"x" * 1000)
                        self.wfile.flush()
                        time.sleep(0 if self.path == "/ok" else 0.05)
                except OSError:
                    pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_slow_answer(self):
        """A server that sends a little data all the time does not reach the limit for silence, but the limit of the run."""
        net, start = Net(1.5), time.monotonic()
        self.assertEqual(net.get(self.url + "/ok"), b"ok")
        with self.assertRaises(TimeoutError):
            net.get(self.url + "/slow")
        self.assertLess(time.monotonic() - start, 5)

    def test_rate_limit(self):
        net = Net(1)
        with self.assertRaisesRegex(RuntimeError, "429"):
            net.get(self.url + "/quota")
        self.assertEqual(net.count, 1)

    def test_hourly_file_across_runs(self):
        with tempfile.TemporaryDirectory() as folder, unittest.mock.patch("tempfile.gettempdir", return_value=folder):
            now = time.time()
            first, second = Net(5), Net(5)
            url = self.url + "/ok"
            for _ in range(2):
                self.assertEqual(first.get(url, interval=3600), b"ok")
            self.assertEqual(first.count, 1)
            with self.assertRaisesRegex(RuntimeError, "interval"):
                second.get(url, interval=3600)
            self.assertEqual(second.count, 0)
            with unittest.mock.patch("time.time", return_value=now + 3601):
                self.assertEqual(Net(5).get(url, interval=3600), b"ok")

    def test_cpi_backup_omits_interpolation(self):
        fed = sources.source("atlantafed")
        sample = [(D(2025, m, 1), m) for m in (9, 10, 11)]
        keys = ["InventoryRaw/" + k for k in ("PCU_USECON", "PCUSLFE_USECON", "PCUSSLE_USECON", "UTW_CPIDATA")]
        with unittest.mock.patch.object(fed, "_table", return_value={k.split("/")[1]: sample for k in keys}):
            got = fed.fetch(keys, None)
        for k in keys[:-1]:
            self.assertEqual(got[k], sample[::2])
        self.assertEqual(got[keys[-1]], sample)

    def test_portwatch_limit_stops_both_tables(self):
        source = sources.source("portwatch")
        for error in ('{"error":{"code":429,"message":"Too many requests"}}', RuntimeError("HTTP 429 from host")):
            net = unittest.mock.Mock()
            net.get.side_effect = [error, '{"data":[]}', '{"data":[]}']
            got = source.fetch(["point/1/n_total", "country/HRV/import"], net)
            self.assertEqual(sum("/query?" in c.args[0] for c in net.get.call_args_list), 1)
            self.assertEqual(len(got), 2)
            self.assertTrue(all(isinstance(v, Exception) and "429" in str(v) for v in got.values()))

    def test_portwatch_only_current_files(self):
        source = sources.source("portwatch")
        for status, edition in (("ready", "2026-03-02"), ("stale", "2026-03-02"), ("ready", "2026-02-26")):
            attributes = {"format": "csv", "featureSet": "full", "status": status, "contentLastModified": edition,
                          "source": {"lastEditDate": "2026-03-02"}}
            files = json.dumps({"data": [{"attributes": attributes}]})
            data = b"portid,date,n_total\nchokepoint1,2026/03/02,2\nchokepoint3,2026/03/01,100\nchokepoint1,2026/03/01,0\n"
            net = unittest.mock.Mock()
            net.get.side_effect = [RuntimeError("HTTP 429"), files, data]
            key = "point/1/n_total"
            got = source.fetch([key], net)
            if status == "ready" and edition == "2026-03-02":
                self.assertEqual(got[key], [(D(2026, 3, 1), 0), (D(2026, 3, 2), 2)])
            else:
                self.assertIsInstance(got[key], Exception)
                self.assertEqual(net.get.call_count, 2)

    def test_portwatch_pagination(self):
        source = sources.source("portwatch")
        net = unittest.mock.Mock()
        a = {"portid": "chokepoint1", "date": "2026-03-01", "n_total": 2}
        b = {"portid": "chokepoint2", "date": "2026-03-01", "n_total": 10}
        net.get.side_effect = [json.dumps({"features": [{"attributes": a}, {"attributes": b}], "exceededTransferLimit": True}),
                               json.dumps({"features": [{"attributes": {**a, "date": "2026-03-02", "n_total": 4}}]})]
        x, y = "point/1/n_total", "point/2/n_total"
        data = source.fetch([x, y], net)
        self.assertEqual(net.get.call_count, 2)
        self.assertIn("resultOffset=2", net.get.call_args.args[0])
        self.assertEqual(data[x], [(D(2026, 3, 1), 2), (D(2026, 3, 2), 4)])
        self.assertEqual(data[y], [(D(2026, 3, 1), 10)])

    def test_uk_house_price_languages(self):
        source = sources.source("landreg")
        key = "united-kingdom/House price index All property types"
        net = unittest.mock.Mock()
        for column in ("House price index All property types", "Mynegai prisiau tai Pob math o eiddo"):
            net.text.return_value = f"Period,Other,{column}\n2026-03,12000,101.2\n"
            self.assertEqual(source.fetch([key], net)[key], [(D(2026, 3, 1), 101.2)])

    def test_unemployment_chart_and_eci_levels(self):
        source = sources.source("metrics500")
        net = unittest.mock.Mock()
        start = (D(2026, 2, 15) - D(1970, 1, 1)).days
        chart = {"d": [start, 28, 31], "s": [{"n": "Other", "v": [1, 2, 3]}, {"n": "Age 20 to 24", "v": [7, None, 8]}]}
        html = '<div data-kit-view="' + json.dumps(chart).replace('"', '&quot;') + '">'
        csv = 'quarter,line,section,value,change_12m_ours\n2026-04,"Private, wages and salaries",Wages,145.5,2\n'
        net.text.side_effect = lambda url, **kw: csv if url.endswith(".csv") else html
        a, b = "unemployment-rate", "employment-cost-index"
        data = source.fetch([a, b], net)
        self.assertEqual(data[a], [(D(2026, 2, 1), 7), (D(2026, 4, 1), 8)])
        self.assertEqual(data[b], [(D(2026, 4, 1), 145.5)])

    def test_bls_mirror(self):
        source = sources.source("traderinput")
        net = unittest.mock.Mock()
        net.text.side_effect = lambda url, interval: (
            'month,CUSR0000SA0,CUSR0000SAF1\nlabel,Test,Food\n2025-09,10,20\n2025-10,,\n2025-11,11,22\n'
            if url.endswith("cpi-items-sa.csv") else
            'series_id,month,index,preliminary\nWPSFD4,2026-04,100.1,1\nWPSFD41,2026-04,25,0\n'
            if url.endswith("series.csv") else '{"id":"wrong","observations":[["2026-04",10]]}')
        data = source.fetch(["CUSR0000SA0", "CUSR0000SAF1", "WPSFD4", "EIUIR"], net)
        self.assertEqual(net.text.call_count, 3)
        self.assertTrue(all(call.kwargs["interval"] == 3600 for call in net.text.call_args_list))
        self.assertEqual(data["CUSR0000SA0"], [(D(2025, 9, 1), 10), (D(2025, 11, 1), 11)])
        self.assertEqual(data["CUSR0000SAF1"][-1][1], 22)
        self.assertEqual(data["WPSFD4"], [(D(2026, 4, 1), 100.1)])
        self.assertIsInstance(data["EIUIR"], Exception)

    def test_grouped_oecd_requests(self):
        """Select only the requested keys from a reply with several indicators and countries."""
        net = unittest.mock.Mock()
        net.text.return_value = ("DATAFLOW,AREA,FREQ,MEASURE,UNIT,TIME_PERIOD,OBS_VALUE\n"
                                 "flow,DEU,M,EX,USD,2026-11,4\nflow,FRA,M,IM,USD,2026-11,2\nflow,DEU,M,IM,USD,2026-11,8\n")
        got = sources.source("oecd").fetch(["flow/DEU.M.EX.USD", "flow/FRA.M.IM.USD"], net)
        net.text.assert_called_once()
        self.assertIn("DEU+FRA.M.EX+IM.USD", net.text.call_args.args[0])
        self.assertEqual(got, {"flow/DEU.M.EX.USD": [(D(2026, 11, 1), 4)], "flow/FRA.M.IM.USD": [(D(2026, 11, 1), 2)]})

    def test_price_archive_then_daily_download(self):
        """The first pull covers two years. A short refresh cannot remove the first month."""
        key = "cochilco:Cobre/LME"
        spans = []

        def prices(url, data):
            start = D(data["anio"], int(data["mes"]), data["dia"])
            end = D(data["anio1"], int(data["mes1"]), data["dia1"])
            spans.append((start, end))
            return "".join(f"<TD>{(start + dt.timedelta(days=i)):%d/%m/%Y}</TD><TD>10,25</TD>"
                           for i in range((end - start).days + 1)).encode()

        net = SimpleNamespace(get=prices, deadline=time.monotonic() + 10)
        got, _ = check.fetch_all([key], net, history={"cochilco"})
        self.assertEqual(len(spans), 5)
        self.assertTrue(all(b[1] + dt.timedelta(days=1) == a[0] for a, b in zip(spans, spans[1:])))
        today = spans[0][1]
        axes = periods.axes(today)
        s = S("cmd.test", "Test price", "US cents per pound", "1d", "last", "Commodities", "WORLD", key)
        old, errors = collect.one_series(s, got, {}, None, {}, axes, today, NOW)
        self.assertFalse(errors)
        self.assertEqual(old["points"]["1m"][-25:], [10.25] * 25)
        daily, _ = check.fetch_all([key], net)
        self.assertEqual(len(spans), 6)
        fresh, errors = collect.one_series(s, daily, {}, old, axes, axes, today, NOW)
        self.assertFalse(errors)
        self.assertEqual(fresh["points"], old["points"])

    def test_chinese_food_price_names(self):
        adapter = sources.source("nbsprices")
        # Soybean meal and soybeans are separate products.
        index = '<a href="./x">Market Prices of Important Means of Production in Circulation, December 21-31, 2025</a>'
        page = "".join(f"<tr><td>{name}</td><td>unit</td><td>{i}</td><td></td><td></td></tr>"
                       for i, name in enumerate(("Soybean Meal", "Soybean", "Live Pig (External Triple Crossbreed)")))
        net = SimpleNamespace(text=lambda url: page if url.endswith("/x") else index)
        got = adapter.fetch_history(["Soybean (Soy)", "Live Hog"], net)
        self.assertEqual(got["Soybean (Soy)"], [(D(2025, 12, 31), 1)])
        self.assertEqual(got["Live Hog"], [(D(2025, 12, 31), 2)])

    def test_one_source_fails_alone(self):
        """An error while a source gives the dates of its forecasts makes only its own refs unusable."""
        good = SimpleNamespace(vintages=lambda keys, net: {k: D(2026, 10, 1) for k in keys})
        bad = SimpleNamespace(vintages=lambda keys, net: 1 / 0)
        got = {"good:a": [1], "bad:b": [2], "bad:c": [3]}
        with unittest.mock.patch.object(collect, "source", {"good": good, "bad": bad, "plain": SimpleNamespace()}.get):
            made = collect.vintages(got, {"good:a", "bad:b", "plain:d"}, None, TODAY)
        self.assertEqual((made["good:a"].made, made["plain:d"].through, got["good:a"], got["bad:c"]), (D(2026, 10, 1), TODAY, [1], [3]))
        self.assertIsInstance(got["bad:b"], ZeroDivisionError)

    def test_missing_vintage_fails_only_the_affected_series(self):
        provider = SimpleNamespace(vintages=lambda keys, net: {"a": D(2026, 9, 1)})
        got = {"x:a": [1], "x:b": [2]}
        with unittest.mock.patch.object(collect, "source", return_value=provider):
            collect.vintages(got, set(got), None, TODAY)
        self.assertEqual(got["x:a"], [1])
        self.assertIsInstance(got["x:b"], LookupError)

    def test_imf_estimate_in_a_past_year(self):
        ref = "imf:IMF.RES,WEO/JPN.GGXWDG_NGDP.A"
        points = [(D(y, 1, 1), float(y)) for y in range(2021, 2028)]
        got = {ref: points}
        net = unittest.mock.Mock()
        net.text.return_value = ("COUNTRY,INDICATOR,LATEST_ACTUAL_ANNUAL_DATA,COUNTRY_UPDATE_DATE,PUBLICATION_DATE\n"
                                 "JPN,GGXWDG_NGDP,2024,9/30/2026,2026-10-13T02:00:00Z\n")
        versions = collect.vintages(got, {ref}, net, TODAY)
        self.assertEqual((versions[ref].made, versions[ref].through), (D(2026, 10, 13), D(2024, 12, 31)))
        s = S("jp.test", "Test", "%", "1y", "last", "Public finance", "JP", ref)
        rec, errors = collect.one_series(s, got, versions, None, {}, periods.axes(TODAY), TODAY, NOW)
        self.assertEqual(errors, [])
        self.assertEqual(rec["last"], ["2024-01-01", 2024])

    def test_imf_fiscal_years_and_aggregates(self):
        net = unittest.mock.Mock()
        net.text.return_value = ("COUNTRY,INDICATOR,LATEST_ACTUAL_ANNUAL_DATA,PUBLICATION_DATE,START_END_MONTHS_OF_REPORTING_YEAR\n"
                                 "IND,NGDP_RPCH,FY2025/26,2026-10-13,April/March\nEGY,NGDP_RPCH,FY2024/25,2026-10-13,July/June\n"
                                 "G001,NGDP_RPCH,,2026-10-13,\n")
        keys = [f"IMF.RES,WEO/{geo}.NGDP_RPCH.A" for geo in ("IND", "EGY", "G001")]
        versions = sources.source("imf").vintages(keys, net)
        self.assertEqual([versions[k].through for k in keys], [D(2025, 12, 31)] * 3)

    def test_imf_values_and_dates(self):
        net = unittest.mock.Mock()
        net.text.side_effect = ["COUNTRY,TIME_PERIOD,OBS_VALUE\nIND,2024,4\nIND,2025,5\n",
                                "COUNTRY,INDICATOR,LATEST_ACTUAL_ANNUAL_DATA,PUBLICATION_DATE\nIND,NGDP_RPCH,2024,2026-10-13\n"]
        keys = ["IMF.RES,WEO/IND.NGDP_RPCH.A", "IMF.RES,WEO/IND.LUR.A"]
        imf = sources.source("imf")
        self.assertEqual(imf.fetch(keys[:1], net)[keys[0]][-1], (D(2025, 1, 1), 5))
        got = {"imf:" + k: [] for k in keys}
        made = collect.vintages(got, set(got), net, TODAY)
        self.assertEqual(made["imf:" + keys[0]].through, D(2024, 12, 31))
        self.assertIsInstance(got["imf:" + keys[1]], LookupError)
        values, dates = [c.args[0] for c in net.text.call_args_list]
        self.assertIn("detail=dataonly", values)
        self.assertIn("lastNObservations=1", dates)


class Futures(unittest.TestCase):
    def test_power_settlements(self):
        from collector.sources.omip import _prices
        text = 'Prices at 2026-12-30' + ''.join(
            f'<a href="/en/javali/get_chart/{code}"><span class="name">Name</span> <span class="price up">€{value}</span></a>'
            for code, value in [('FDBMJAN-27', 60), ('FTBMJAN-27', 200), ('FDBMFEB-27', -2), ('FDBQ2-27', 75)])
        self.assertEqual(_prices(text), {'m': [60, -2], 'q': [75]})
        with self.assertRaises(ValueError):
            _prices(text.replace('FEB', 'MAR'))

    def test_freight_indices(self):
        from collector.sources.shikyo import fetch
        from collector.sources.valenciaport import _history
        class Net:
            def text(self, url):
                return '<p>2026年12月24日（木曜日）<br />Baltic Dry Index BDI 3248 (-11)<br />Baltic Capesize Index BCI 5398 (-13)</p>'
        day = D(2026, 12, 24)
        self.assertEqual(fetch(['BDI', 'BCI'], Net()), {'BDI': [(day, 3248)], 'BCI': [(day, 5398)]})
        self.assertEqual(_history('render_data: {"options":{"xAxis":{"categories":["01/2018","02/2018"]},'
                                  '"series":[{"name":"VCFI","data":[1000,1010.5]}]}},'),
                         [(D(2018, 1, 1), 1000), (D(2018, 2, 1), 1010.5)])

    def test_delivery_months(self):
        from collector.sources.steo_futures import _curve
        rows = [(None, "Month", "STEO", "Settle"),
                (None, dt.datetime(2027, 1, 1), 85, 84.648),
                (None, dt.datetime(2027, 2, 1), 86, "#N/A"),
                (None, dt.datetime(2027, 3, 1), 85, 82.39),
                (None, "Note: Futures curve is the average settlement price for five trading days ending December 3, 2026.")]
        self.assertEqual(_curve(rows), {1: [(D(2026, 12, 3), 84.648)], 3: [(D(2026, 12, 3), 82.39)]})

    def test_monthly_vx_contracts(self):
        from collector.sources.cboe import _monthly
        data = """Product,Symbol,Expiration Date,Price
VX,VX52/Z6,2026-12-30,17.8561
VX,VX/G7,2027-02-17,18.8672
VXM,VXM/F7,2027-01-20,17.8561
VX,VX/F7,2027-01-20,17.8561
"""
        self.assertEqual(_monthly(data, TODAY), [17.8561, 18.8672])
        self.assertEqual(_monthly(data, D(2027, 1, 20)), [18.8672])
        with self.assertRaises(ValueError):
            _monthly(data.replace("2027-02-17", "2027-03-17"), TODAY)


class Calendar(unittest.TestCase):
    def test_payrolls_and_producer_price_vintages(self):
        body = {"payroll-revisions.csv": "month,first_print,second_estimate,final_estimate,today\n2026-09,12,8,7,9\n2026-10,-3,,,-2\n",
                "release-dates.csv": "reference_month,release_date,time_et,status,bls_url\n2026-10,2026-11-06,08:30,published,\n2026-10,2026-11-06,08:30,scheduled,\n",
                "revisions.csv": "month,measure,printed_in_release_of,release_date,percent_change\n2026-09,fd,2026-09,2026-10-14,0.2\n2026-09,fd,2026-10,2026-11-13,0.3\n2026-10,fd,2026-10,2026-11-13,-0.1\n"}
        net = SimpleNamespace(text=lambda url, interval: body[url.split("/")[-1]])
        source = sources.source("traderinput")
        payrolls, prices = source._releases(net, TODAY)
        self.assertEqual((payrolls.time, payrolls.actual, payrolls.previous, payrolls.revised), ("2026-11-06T13:30:00Z", -3, 12, 8))
        self.assertEqual((prices.period, prices.actual, prices.previous, prices.revised), ("2026-10", -0.1, 0.2, 0.3))
        self.assertTrue(prices.date_only)

    def test_weekly_claims(self):
        release = """8:30 A.M. (Eastern) Wednesday, January 3, 2024
                     In the week ending December 30, the advance figure for seasonally adjusted initial claims
                     was 123,000, unchanged from the previous week's unrevised level of 123,000.
                     The advance number for seasonally adjusted insured unemployment during the week ending
                     December 23 was 1,650,000, a decrease from the previous week's revised level.
                     The previous week's level was revised down by 2,000 from 1,670,000 to 1,668,000."""
        initial, insured = sources.source("dol")._release(release)
        self.assertEqual((initial.time, initial.period, initial.actual, initial.previous, initial.revised),
                         ("2024-01-03T13:30:00Z", "2023-12-29", 123, 123, None))
        self.assertEqual((insured.period, insured.actual, insured.previous, insured.revised), ("2023-12-22", 1650, 1670, 1668))
        poll = E("poll", "2024-01-04T13:30:00Z", "US", "Unemployment Claims", 3, "poll", "thousand", consensus=125)
        series, _, patterns = load()
        for entries in ([initial, poll], [poll, initial]):
            old = {"events": [vars(e) for e in entries], "news": []}
            result, _ = collect.calendar({}, None, patterns, old, D(2024, 1, 5), {}, series)
            event, = result
            self.assertEqual((event["time"], event["actual"], event["consensus"], event["actual_source"]),
                             (initial.time, 123, 125, "dol"))

    def test_release_values(self):
        release = sources.source("beacal").values
        self.assertEqual(release("Real gross domestic product (GDP ) decreased at an annual rate of 1.2 percent."), {"gdp": -1.2})
        self.assertEqual(release("From the preceding month, the PCE price index for May increased 0.3 percent. "
                                 "Excluding food and energy, the PCE price index also decreased 0.1 percent."), {"pce": 0.3, "core": -0.1})
        self.assertEqual(release("The goods and services deficit was $85.7 billion in May."), {"trade": -85.7})
        self.assertEqual(release("The current-account deficit widened by $10.0 billion, or 10.0 percent, to $110.0 billion."), {"account": -110.0})
        self.assertEqual(release("From the same month one year ago, the PCE price index increased 3.2 percent."), {})

    def test_calendar_uses_the_release_time(self):
        source = sources.source("beacal")
        net = unittest.mock.Mock()
        net.text.return_value = ('<tr><a href="/news/2024/gdp">GDP (Advance Estimate), 3rd Quarter 2024</a>'
                                 '<time datetime="2024-10-28T15:00:00-04:00"></time></tr>')
        event = E("us.test", "2024-10-30T12:30:00Z", "US", "GDP (Advance Estimate)", 3, "beacal", period="2024-Q3")
        article, = source._articles(net, [event]).values()
        self.assertEqual(article.time, event.time)
        event.period = "2024-Q2"
        self.assertFalse(source._articles(net, [event]))

    def test_calendar_names_and_series(self):
        events = [E("a", collect.iso(NOW), "US", "FOMC Minutes", 3, "official"),
                  E("b", collect.iso(NOW), "US", "FOMC Meeting Minutes", 3, "copy"),
                  E("c", collect.iso(NOW), "US", "EIA Crude Oil Inventories", 1, "other"),
                  E("d", collect.iso(NOW), "ES", "Consumer prices, flash", 3, "schedule", period="2026-12"),
                  E("e", collect.iso(NOW), "ES", "Flash CPI y/y", 1, "poll", "%", previous=4.1, consensus=3.7)]
        old = {"events": [vars(e) for e in events], "news": []}
        series, _, patterns = load()
        merged, _ = collect.calendar({}, None, patterns, old, NOW, {}, series)
        self.assertEqual(len(merged), 3)
        oil, = [e for e in merged if e.get("series") == "en.us_crude_stocks"]
        self.assertEqual(oil["basis"], "diff")
        flash, = [e for e in merged if e["geo"] == "ES"]
        self.assertEqual((flash["series"], flash["period"], flash["consensus"], flash["importance"]),
                         ("es.cpi_national", "2026-12", 3.7, 3))

    def test_calendar_merges_and_revisions(self):
        time = "2026-12-28T07:00:00Z"
        poll = E("us.test", time, "US", "Test", 3, "poll", "%", previous=3, consensus=4)
        day = E("us.test", "2026-12-28T00:00:00Z", "US", "Test", 3, "schedule", period="2026-11", date_only=True)
        release = E("us.test", time, "US", "Test", 3, "release", "%", previous=3.1, actual=4.2)

        def run(items, old):
            feeds = {e.source: SimpleNamespace(events=lambda net, e=e: [e]) for e in items}
            report = dict((i, {"ok": 0, "failed": 0}) for i in feeds)
            with unittest.mock.patch.object(collect, "source", feeds.get):
                return collect.calendar(feeds, None, [], {"events": old, "news": []}, NOW, report, {})[0]

        initial = run([poll, day], [])
        self.assertEqual((initial[0]["time"], initial[0]["period"], initial[0]["date_only"]), (time, "2026-11", False))
        event, = run([release], initial)
        self.assertEqual([event[k] for k in ("actual", "consensus", "previous", "revised")], [4.2, 4, 3, 3.1])
        self.assertEqual(event["consensus_source"], "poll")
        self.assertEqual(event["previous_source"], "poll")
        self.assertEqual(event["revised_source"], "release")


class OneSeries(unittest.TestCase):
    """What happens when a source fails, disagrees or sends nonsense."""
    def setUp(self):
        self.axes = periods.axes(TODAY)
        self.s = S("us.test", "Test", "index", "1d", "last", "Equities", "US", ("ecb:X/A", "bis:X/B"))
        self.days = [TODAY - dt.timedelta(n) for n in range(60, 0, -1)]
        self.good = [(d, 100.0 + i % 3) for i, d in enumerate(self.days)]

    def one(self, a, b, old=None):
        return collect.one_series(self.s, {"ecb:X/A": a, "bis:X/B": b}, {}, old, self.axes, self.axes, TODAY, NOW)[0]

    def test_ok_and_check(self):
        r = self.one(self.good, self.good)
        self.assertEqual((r["status"], r["source"], r["check"]["agrees"]), ("ok", "ecb", True))

    def test_backup(self):
        r = self.one(RuntimeError("HTTP 500"), self.good)
        self.assertEqual((r["status"], r["source"]), ("backup", "bis"))
        self.assertIn("HTTP 500", r["error"])

    def test_slower_source_keeps_confirming_the_common_period(self):
        slow = self.good[:-4]
        old = self.one(self.good, slow)
        again = self.one(self.good, slow, old)
        self.assertNotIn("error", again)
        self.assertEqual(again["check"], old["check"])
        self.assertEqual(self.one([], slow, old)["status"], "stale")
        backed = self.one(slow, self.good)
        self.assertNotIn("error", self.one(slow, self.good, backed))
        self.assertEqual(self.one(slow, [], backed)["last"], backed["last"])

    def test_newest_period_wins(self):
        r = self.one(self.good[:-4], self.good)
        self.assertEqual((r["source"], r["check"]["source"], r["check"]["agrees"]), ("bis", "ecb", True))
        self.s = S("us.test", "Test", "index", "1m", "last", "Equities", "US", ("ecb:X/A", "bis:X/B"))
        start = [(D(2026, m, 1), 100 + m) for m in range(1, 12)]
        end = [(periods.end_of("1m", d), v) for d, v in start]
        old = self.one([], end)
        self.assertEqual(self.one(start, end, old)["source"], "ecb")
        self.assertEqual(check.compare(self.s, start, end), ("2026-11", 111, 111, True))
        self.assertIsNone(check.compare(self.s, start, []))

    def test_conflict_keeps_both(self):
        r = self.one(self.good, [(d, v * 1.05) for d, v in self.good])
        self.assertFalse(r["check"]["agrees"])
        self.assertNotEqual(r["check"]["ours"], r["check"]["theirs"])
        self.assertAlmostEqual(r["last"][1], self.good[-1][1])

    def test_stale_copy(self):
        old = self.one(self.good, self.good)
        old["retrieved"] = "2026-12-27T06:00:00Z"
        r = self.one(RuntimeError("x"), RuntimeError("y"), old)
        self.assertEqual((r["status"], r["retrieved"], r["last"]), ("stale", "2026-12-27T06:00:00Z", old["last"]))

    def test_bad_data_never_replaces_good(self):
        old = self.one(self.good, self.good)
        nonsense = self.good[:-1] + [(self.days[-1], 100000.0)]
        self.assertEqual(self.one(nonsense, self.good, old)["source"], "bis")
        self.assertEqual(self.one(nonsense, nonsense, old)["status"], "stale")
        self.assertEqual(self.one(self.good[:-5], RuntimeError("x"), old)["status"], "stale", "an older end than before")

    def test_no_data_at_all(self):
        self.assertIsNone(self.one(RuntimeError("x"), []))

    def test_future_and_missing_values(self):
        r = self.one(self.good + [(TODAY + dt.timedelta(9), 5.0), (TODAY, float("nan"))], [])
        self.assertEqual(r["last"][0], self.days[-1].isoformat())

    def test_short_price_feed(self):
        """A feed with only the latest close builds a history without shifting the dates."""
        self.assertIsNone(self.one(self.good[-1:], []), "a truncated history is not a closing quote")
        self.s = S("co.test", "Test", "EUR per share", "1d", "last", "Equities", "DE", "xetra:TEST")
        friday = TODAY - dt.timedelta(days=3)
        old_axes = periods.axes(friday)
        old, _ = collect.one_series(self.s, {"xetra:TEST": [(friday, 101)]}, {}, None, {}, old_axes, friday, NOW)
        self.assertEqual(old["points"]["1d"], [101])
        rec, _ = collect.one_series(self.s, {"xetra:TEST": [(TODAY, 102)]}, {}, old, old_axes, self.axes, TODAY, NOW)
        self.assertEqual(rec["points"]["1d"], [101, 102])
        self.assertEqual(rec["points"]["1w"], [101, 102])
        self.assertEqual(rec["points"]["1m"], [102])


class Registry(unittest.TestCase):
    HEAD = "| " + " | ".join(registry.COLUMNS) + " |\n|" + "---|" * len(registry.COLUMNS) + "\n"

    def row(self, i, status):
        return "| " + " | ".join([i] + ["x"] * (len(registry.COLUMNS) - 3) + [status, "2026-12-28"]) + " |\n"

    def test_tables(self):
        got = registry.sources(f"text\n{self.HEAD}{self.row('a', 'active')}\n| other | table |\n|---|---|\n| 1 | 2 |\n\n{self.HEAD}{self.row('b', 'rejected')}")
        self.assertEqual({k: v["Status"] for k, v in got.items()}, {"a": "active", "b": "rejected"})

    def test_bad_rows(self):
        for bad in (self.row("a", "active") * 2, self.row("a", "good"), self.row("A b", "active")):
            with self.assertRaises(ValueError):
                registry.sources(self.HEAD + bad)
        with self.assertRaises(ValueError):
            registry.sources("no table")


class Catalogue(unittest.TestCase):
    """Three lists must agree: the catalogue, the adapters and the table in SOURCE.md."""
    @classmethod
    def setUpClass(cls):
        cls.series, cls.forecasts, cls.events = load()          # stops at repeated IDs and unknown series

    def test_sources(self):
        used = {r.split(":")[0] for s in self.series.values() for r in s.refs} | {f.ref.split(":")[0] for f in self.forecasts.values()}
        self.assertFalse(used - set(sources.NAMES), "no adapter")
        registry.in_use(used)
        active = {i for i, r in registry.sources().items() if r["Status"] == "active"}
        feeds = {i for i in active & set(sources.NAMES) if any(hasattr(sources.source(i), k) for k in ("events", "news"))}
        self.assertFalse(active - used - feeds, "active in SOURCE.md, but not used")
        self.assertFalse(set(sources.NAMES) - active - {i for i, r in registry.sources().items() if r["Status"] == "failed"}, "adapter without an active row")

    def test_adapters(self):
        for i in sources.NAMES:
            m = sources.source(i)
            self.assertTrue(m.__doc__ and (hasattr(m, "fetch") and hasattr(m, "page") or hasattr(m, "events") or hasattr(m, "news")), i)

    def test_no_secrets_or_personal_data(self):
        for p in Path(collect.ROOT / "collector").rglob("*.py"):
            text = p.read_text("utf-8")
            self.assertNotRegex(text, r"(?i)api_?key\s*=\s*['\"]\w{12,}|abraham|gmail", p.name)

    def test_event_patterns(self):
        for m in self.events:
            re.compile(m.pattern)
            self.assertTrue(m.id and m.geo)
            if m.series is not None:
                self.assertIn(m.series, self.series, m.id)


if __name__ == "__main__":
    unittest.main()
