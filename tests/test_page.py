"""The checklist of AGENTS.md, section 9, in real browsers, with the page opened from disk.

  py -m tests.run page                              all, in parallel
  py -m unittest tests.test_page.Page.test_zoom     one

The tests use a copy of the page and of the latest snapshot in a temporary folder. Changed values exist only there.
Needs: py -m pip install playwright, and an installed Chrome and Edge.
"""
import json
import os
import re
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from collector import snapshot
from collector.catalogue import load

ROOT = Path(__file__).parent.parent
DATA = Path(os.environ.get("ECONOMIX_DATA", ROOT / "data"))
SCREENS = {"desktop": (1920, 1200), "tablet": (1180, 820), "tablet upright": (820, 1180), "phone": (390, 844)}
CARDS = """() => [...document.querySelectorAll('section')].map(e => { const r = e.getBoundingClientRect(); return { id: e.dataset.id, hidden: e.hidden, x: r.x, y: r.y, w: r.width, h: r.height, past: e.classList.contains('past') }; })"""
STATE = "() => ({ context: economix.wall.state.context.key, zoomed: economix.wall.state.zoomed })"
LATEST = "economix.controller.open(economix.controller.names().at(-1))"


def stamp(name):
    return re.sub(r"T(\d\d)(\d\d)(\d\d)Z", r"T\1:\2:\3Z", name)


class Page(unittest.TestCase):
    channel = "chrome"

    @classmethod
    def setUpClass(cls):
        cls.dog = threading.Timer(300, lambda: (print("TIME LIMIT", flush=True), os._exit(2)))
        cls.dog.daemon = True
        cls.dog.start()
        cls.play = sync_playwright().start()
        cls.browser = cls.play.chromium.launch(channel=cls.channel)
        cls.snap = snapshot.read(DATA, snapshot.names(DATA)[-1])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.play.stop()
        cls.dog.cancel()

    def setUp(self):
        """Three updates: 20 December; 28 December at 06:00; 28 December at 07:00. They differ in one series."""
        self.dir = Path(tempfile.mkdtemp(prefix="economix-test-"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        for x in ("js", "css"):
            shutil.copytree(ROOT / x, self.dir / x)
        shutil.copy(ROOT / "index.html", self.dir)
        with open(self.dir / "js/cards.js", "a", encoding="utf-8") as f:
            f.write("economix.cards.push({ id: 'test_unknown', group: 'risk', domain: 'risk', size: 9, form: 'line', title: 'TEST unknown', short: 'TEST', lines: [['x', 'no.such.series']] });\n"
                    "economix.cards.push({ id: 'test_known', group: 'risk', domain: 'risk', size: 9, form: 'line', title: 'TEST known', short: 'TEST', lines: [['x', 'test.value']] });\n")
        self.times = ["2026-12-20T060000Z", "2026-12-28T060000Z", "2026-12-28T070000Z"]
        for i, t in enumerate(self.times):
            self.write(t, 101 + i)
        self.log = []

    def write(self, name, value):
        snap = json.loads(json.dumps(self.snap))
        snap["time"] = stamp(name)
        snap["series"]["test.value"] = {"name": "SYNTHETIC TEST", "unit": "points", "freq": "1d", "agg": "last", "topic": "Risks", "geo": "US", "source": "test", "page": "", "retrieved": stamp(name),
                                        "status": "ok", "last": [snap["axes"]["1d"][-1], value], "points": {k: [100] * 98 + [100.5, value] for k in snap["axes"]}}
        snapshot.write(self.dir / "data", snap)

    def open(self, screen="desktop", clock=False, ready=True):
        w, h = SCREENS[screen]
        c = self.browser.new_context(viewport={"width": w, "height": h}, has_touch=screen != "desktop")
        self.addCleanup(c.close)
        p = c.new_page()
        p.on("console", lambda m: self.log.append(m.text) if m.type in ("error", "warning") else None)
        p.on("pageerror", lambda e: self.log.append(str(e)))
        if clock:
            p.clock.install()
        p.goto((self.dir / "index.html").as_uri())
        if ready:
            p.wait_for_function("document.querySelectorAll('section svg').length > 5", timeout=15000)
        return p

    def tearDown(self):
        self.assertEqual(self.log, [], "the console must stay empty")

    def value(self, p, card="test_known"):
        return p.evaluate("id => document.querySelector(`section[data-id=${id}] [data-k]`)?.dataset.v ?? document.querySelector(`section[data-id=${id}] [data-k]`)?.textContent", card)

    # ---------- the checklist ----------

    def test_contexts(self):
        p = self.open()
        want = None
        places = []
        for key in "1234":
            p.keyboard.press(key)
            cards = p.evaluate(CARDS)
            ids = sorted(c["id"] for c in cards)
            want = want or ids
            self.assertEqual(ids, want, key)
            self.assertFalse([c["id"] for c in cards if c["hidden"] or c["w"] < 1 or c["h"] < 1], f"context {key}: invisible cards")
            places.append([(c["id"], c["x"], c["y"]) for c in cards])
        self.assertEqual(len(want), len(set(want)), "card IDs are unique")
        self.assertEqual(len({str(x) for x in places}), 4, "each context has its own layout")
        for key in "567890":
            p.keyboard.press(key)
            self.assertEqual(p.evaluate(STATE)["context"], "4", "a placeholder does nothing")
        p.keyboard.press("1")
        self.assertEqual([(c["id"], c["x"], c["y"]) for c in p.evaluate(CARDS)], places[0], "the same context gives the same layout")

    def test_shortcuts(self):
        """A key and a click give the same result, and the bar shows all shortcuts."""
        p = self.open()
        keys = p.evaluate("economix.bar.SHORTCUTS.map(s => s.key)")
        self.assertEqual("".join(keys[:11]), "1234567890Esc")
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(p.evaluate("[...document.querySelectorAll('#bar kbd')].filter(e => e.offsetWidth).map(e => e.textContent)"), keys)
        for i, key in enumerate(keys[:11]):
            p.keyboard.press("1")
            p.keyboard.press("Escape" if key == "Esc" else key)
            a = p.evaluate(STATE)
            p.keyboard.press("1")
            p.locator("#bar nav button").nth(i).click(force=True)
            self.assertEqual(p.evaluate(STATE), a, key)
        self.assertIn("Copyright Hrvoje Abraham, ahrvoje@gmail.com", p.inner_text("#bar"))
        p.keyboard.press("1"), p.focus("#bar input"), p.keyboard.press("2")
        self.assertEqual(p.evaluate(STATE)["context"], "1", "no shortcut while the reader types")

    def test_navigation_buttons(self):
        p = self.open()
        shortcuts = p.evaluate("economix.bar.SHORTCUTS.filter(s => !s.on).map(s => [s.key, (s.ctrl?'Control+':'') + s.code])")
        for label, key in shortcuts:
            def act(click):
                p.evaluate("() => {search.blur(); economix.wall.reset()}")
                p.keyboard.press("PageUp")
                p.keyboard.press("PageUp")
                if click:
                    p.locator("#bar nav").get_by_text(label, exact=True).click(timeout=3000)
                else:
                    p.keyboard.press(key)
                p.wait_for_function("!stage.style.transform")
                return p.evaluate("""() => {
                    const r = document.querySelector('.frame').getBoundingClientRect();
                    return [r.x, r.y, r.width, document.activeElement === search];
                }""")
            self.assertEqual(act(False), act(True), key)
            p.keyboard.press("Escape")

    def test_search_and_navigation(self):
        p = self.open()
        p.keyboard.press("Control+f")
        search = p.locator("#search")
        self.assertTrue(search.evaluate("e => document.activeElement === e"))
        search.fill("infaltion")
        titles = p.locator("#results [role=option]").all_text_contents()
        for title in p.evaluate("economix.cards.map(c => c.title).filter(t => /inflation/i.test(t))"):
            self.assertIn(title, titles)
        search.fill("commodty prices")
        p.keyboard.press("PageUp")
        self.assertFalse(p.evaluate(STATE)["zoomed"])
        p.keyboard.press("Enter")
        p.wait_for_function("document.querySelector('section.chosen') && !stage.style.transform")
        self.assertEqual(p.locator("section.chosen").get_attribute("data-id"), "cmd_perf")
        self.assertTrue(p.evaluate(STATE)["zoomed"])
        p.keyboard.press("Control+f")
        search.fill("2")
        p.keyboard.press("Escape")
        self.assertEqual(search.input_value(), "")
        self.assertTrue(p.is_hidden("#results"))
        self.assertEqual(p.evaluate(STATE), {"context": "1", "zoomed": True})
        p.keyboard.press("Escape")
        self.assertFalse(p.evaluate(STATE)["zoomed"])
        p.keyboard.press("Control+f")
        search.fill("futures")
        matches = p.locator("#results [role=option]")
        self.assertGreater(matches.count(), 1)
        p.keyboard.press("ArrowDown")
        self.assertEqual(matches.nth(1).get_attribute("aria-selected"), "true")
        matches.first.click()
        self.assertIn("futures", p.evaluate("economix.wall.state.selected.card.title"))
        p.keyboard.press("Escape")

        def left():
            return p.evaluate("document.querySelector('.frame').getBoundingClientRect().left")

        p.keyboard.press("PageUp")
        p.keyboard.press("PageUp")
        self.assertTrue(p.evaluate(STATE)["zoomed"])
        x = left()
        direction = "Right" if x > -960 else "Left"
        p.keyboard.press("Arrow" + direction)
        y = left()
        p.keyboard.press("Control+Arrow" + direction)
        self.assertAlmostEqual(y - x, -288 if direction == "Right" else 288, delta=2)
        self.assertGreater(abs(left() - y), abs(x - y))
        p.keyboard.press("PageDown")
        p.keyboard.press("PageDown")
        self.assertFalse(p.evaluate(STATE)["zoomed"])

    def test_date_controls_fit(self):
        """A long card title must leave the time, date and reset buttons visible."""
        p = self.open()
        longest = p.evaluate("economix.cards.reduce((a,b) => a.title.length > b.title.length ? a : b).id")
        p.locator(f"section[data-id='{longest}']").click(force=True)
        p.select_option("#bar select", self.times[1])
        p.wait_for_selector("#bar .back:visible")
        for w in (320, 390, 768, 820, 1001, 1251, 1366):
            p.set_viewport_size({"width": w, "height": 820})
            margin = p.evaluate("""() => { const b = document.querySelector('#bar');
              return [b.scrollWidth - b.clientWidth, b.scrollHeight - b.clientHeight]; }""")
            with self.subTest(width=w):
                self.assertLessEqual(max(margin), 1)
                self.assertTrue(p.is_visible("#bar nav"))

    def test_touch_shortcuts(self):
        """Only the input devices determine whether the shortcut row takes space."""
        p = self.open("phone")
        for w, h in ((390, 844), (844, 390), (980, 780), (1440, 900)):
            p.set_viewport_size({"width": w, "height": h})
            with self.subTest(width=w):
                self.assertFalse(p.is_visible("#bar nav"))
                self.assertTrue(p.is_visible("#bar input"))
                self.assertLessEqual(p.locator("#bar").bounding_box()["height"], 42 if w == 390 else 23)
                self.assertEqual(p.evaluate("wall.getBoundingClientRect().bottom"), p.locator("#bar").bounding_box()["y"])
        p.keyboard.press("2")
        self.assertEqual(p.evaluate(STATE)["context"], "2")
        self.assertFalse(p.is_visible("#bar nav"))

    def test_natural_scale(self):
        """Each plot has the natural interval of its data: the longest one of its lines. Quarterly data beside shorter intervals is monthly."""
        p = self.open()
        plots = p.evaluate("() => " + LATEST + """.then(v => economix.cards.filter(c => c.form === 'line').map(c => { const L = v.group(c.lines, c).filter(l => !l.missing); return { id: c.id, natural: c.natural, freq: L.map(l => l.freq), scale: L.map(l => l.scale), fixed: L.some(l => l.spec.includes('~')) }; }))""")
        order = ["1d", "1w", "1m", "1q", "1y"]
        seen = set()
        for x in plots:
            if not x["freq"] or x["fixed"]:
                continue
            long = max(x["freq"], key=order.index)
            want = x["natural"] or ("1m" if long == "1q" and set(x["freq"]) != {"1q"} else long)
            seen.add(want)
            for f, s in zip(x["freq"], x["scale"]):
                self.assertEqual(s, max(f, want, key=order.index), x["id"])
        self.assertEqual(seen, set(order), "all kinds of data are on the wall")
        for key in "1234":
            p.keyboard.press(key)
            text = p.evaluate("document.getElementById('stage').textContent")
            self.assertNotRegex(text, "NaN|undefined|null|Infinity", key)

    def test_plot_colours(self):
        """Every series has its own colour, including the largest country group."""
        p = self.open()
        colours = p.evaluate("""() => {
          const n = Math.max(...economix.cards.map(c => c.form === 'line' ? c.lines.length : c.curves?.length ?? 0));
          const el = document.body.appendChild(document.createElement('span'));
          const result = Array.from({length:n}, (_,i) => {
            el.className = 's' + (i+1);
            return getComputedStyle(el).getPropertyValue('--c').trim();
          });
          el.remove();
          return result;
        }""")
        self.assertGreaterEqual(len(colours), 7)
        self.assertNotIn("", colours)
        self.assertEqual(len(set(colours)), len(colours))
        used = p.evaluate("() => " + LATEST + """.then(v => economix.cards.filter(c => c.form === 'line').map(c => { const el = document.querySelector(`section[data-id=${c.id}]`), L = v.group(c.lines, c);
            return { id: c.id, big: el.offsetWidth > 160 && el.offsetHeight > 90, want: L.flatMap((l, i) => l.missing ? [] : ['s' + (i + 1)]), lines: [...el.querySelectorAll('g[class^=s]')].filter(g => g.querySelector('.line')).map(g => g.getAttribute('class')).sort() }; }))""")
        for x in used:
            if x["big"]:
                self.assertLessEqual(set(x["lines"]), set(x["want"]), x["id"])

        missing = p.evaluate("""() => {
          const E = economix, el = document.createElement('div'), bad = [];
          for (const c of E.cards.filter(c => c.form === 'line' && c.lines.length > 4)) {
            const v = E.wall.view(c);
            el.innerHTML = '<svg>' + E.forms.line(c, v, 320, 180).svg + '</svg>';
            v.group(c.lines, c).forEach((l, i) => {
              if (l.missing || !el.querySelector('.s' + (i+1) + ' path.line')) bad.push([c.id, l.spec]);
            });
          }
          return bad;
        }""")
        self.assertEqual(missing, [])

    def test_regional_groups(self):
        p = self.open()
        groups = p.evaluate("""() => Object.fromEntries(economix.cards.filter(c=>c.form==='line').map(c=>
            [c.id,c.lines.map(([label])=>label.split('|').at(-1).toLowerCase())]))""")
        for ids, codes in (("cpi_hr gdp_ring unemp_ring eq_ring debt_ring balance_ring wages_ring industry_power", "hr si hu it rs ba me"),
                           ("ex_yu_cpi ex_yu_gdp ex_yu_unemp ex_yu_wages ex_yu_equity ex_yu_debt ex_yu_balance", "hr si rs ba me mk"),
                           ("cpi_cee y10_cee policy_cee spread_cee gdp_cee wages_cee eq_cee unemp_cee debt_cee balance_cee power_cee", "pl cz hu sk ro")):
            for name in ids.split():
                self.assertEqual(groups[name], codes.split(), name)

    def test_market_inputs(self):
        p = self.open()
        rows = p.evaluate("""() => {
          const E = economix;
          return Object.fromEntries(E.cards.filter(c => c.lines).map(c => [c.id,
            E.forms.references(c, E.wall.view(c)).map(r => [r.unit, r.value, r.inputs.map(i => i.id)])]));
        }""")
        for group, unit in (("lme_gbp", "GBP per tonne"), ("cn_metals", "CNY per tonne"), ("copper_venues", "US cents per pound"),
                            ("wage_growth", "%"), ("inflation_forwards", "%"), ("feed", "EUR per tonne"), ("crops", "USD per tonne"),
                            ("milk", "EUR per 100 kg"), ("baltic_dry", "index points"), ("container_freight", "index Jan 2018=1000")):
            for got, value, inputs in rows[group]:
                self.assertEqual(got, unit, inputs)
                self.assertTrue(value, inputs)
        self.assertEqual([r[2] for r in rows["lme_gbp"]], [r[2] + ["fx.gbpusd"] for r in rows["eu_raw"]])

    def test_market_visibility(self):
        """The overview identifies each market before the reader zooms or searches."""
        for screen in ("phone", "desktop"):
            p = self.open(screen)
            for term, ids in (("electricity futures", [f"power_futures_{k}" for k in "wmqy"]),
                              ("industrial metal", ["eu_raw", "lme_gbp", "cn_metals", "copper_venues"]),
                              ("milk", ["milk", "dairy"]), ("animal feed", ["feed"]),
                              ("agricultural", ["crops"]), ("industrial electricity", ["industry_power"]),
                              ("industrial gas", ["industry_gas"]), ("freight", ["baltic_dry", "container_freight"]),
                              ("inflation forwards", ["inflation_forwards"]), ("national wage growth", ["wage_growth"])):
                p.fill("#search", term)
                for cid in ids:
                    with self.subTest(screen=screen, card=cid):
                        self.assertTrue(p.is_visible("#hit-" + cid))
                        card = p.locator(f"section[data-id={cid}]")
                        self.assertTrue(card.locator("text.b").count(), "missing overview label")
                        if cid.startswith("power_futures"):
                            self.assertTrue(card.locator("path.line, path.trend").count())
            p.context.close()

    def test_blocks(self):
        """The plots of one subject in the trios and in the commodities are exactly above each other, and one row has one height."""
        for screen in SCREENS:
            p = self.open(screen)
            for key in "1234":
                p.keyboard.press(key)
                rect = {c["id"]: c for c in p.evaluate(CARDS)}
                groups = p.evaluate("""() => Object.entries(Object.groupBy(economix.cards, c => c.domain))
                    .filter(([d]) => d in economix.domains).map(([d,c]) => [d,c.map(x=>x.id)])""")
                frames = p.evaluate("""() => Object.fromEntries([...document.querySelectorAll('.frame')].map(e=>{
                    const r=e.getBoundingClientRect();return [e.dataset.domain,[r.left,r.top,r.right,r.bottom]]}))""")
                for domain, members in groups:
                    left, top, right, bottom = frames[domain]
                    for cid in members:
                        c = rect[cid]
                        self.assertTrue(left <= c["x"] <= right - c["w"] and top <= c["y"] <= bottom - c["h"], (domain, cid))
                curves, yields = p.evaluate("""() => ['curves','yields'].map(k => economix.cards.filter(c => c.row === k).map(c=>c.id))""")
                for row in (curves, yields):
                    self.assertTrue(row)
                    self.assertEqual(len({(rect[k]["y"], rect[k]["h"]) for k in row}), 1)
                self.assertEqual(rect[curves[0]]["y"] + rect[curves[0]]["h"], rect[yields[0]]["y"])
                self.assertEqual([rect[k]["x"] for k in curves], [rect[k]["x"] for k in yields])
                for group, across, ids in p.evaluate("Object.entries(Object.groupBy(economix.cards.filter(c => c.across), c => c.group)).map(([g, l]) => [g, l[0].across, l.map(c => c.id)])"):
                    with self.subTest(screen=screen, context=key, group=group):
                        self.assertEqual(len(ids) % across, 0, "full rows")
                        for i in range(0, len(ids), across):
                            row = [rect[k] for k in ids[i:i + across]]
                            self.assertEqual(len({(c["y"], c["h"]) for c in row}), 1, ids[i])
                            self.assertEqual([c["x"] for c in row], sorted(c["x"] for c in row))
                        columns = len({rect[k]["x"] for k in ids})
                        self.assertEqual(columns % across, 0)
                        self.assertLessEqual(columns, len(ids))
            p.context.close()

    def test_fill(self):
        """Cards fill the area without gaps and overlaps, and no text leaves its card."""
        for screen in SCREENS:
            p = self.open(screen)
            W, H, top = p.evaluate("[wall.clientWidth, wall.clientHeight, wall.getBoundingClientRect().top]")
            self.assertEqual(p.inner_text("h1"), "Economics")
            self.assertIn("2%", p.evaluate("decodeURIComponent(document.querySelector('link[rel=icon]').href)"))
            self.assertTrue(p.evaluate("""() => titlebar.scrollWidth <= titlebar.clientWidth && titlebar.offsetHeight === wall.offsetTop &&
                [...document.querySelectorAll('.frame')].every(e => {
                    const key = document.querySelector('#legend [data-domain='+e.dataset.domain+']');
                    const mark = getComputedStyle(key, '::before');
                    return getComputedStyle(e).borderTopColor === (mark.display === 'none' ? getComputedStyle(key).borderBottomColor : mark.borderTopColor);
                })"""))
            self.assertLessEqual(p.evaluate("document.scrollingElement.scrollHeight - innerHeight"), 0)
            for key in "1234":
                p.keyboard.press(key)
                cards = p.evaluate(CARDS)
                with self.subTest(screen=screen, context=key):
                    self.assertAlmostEqual(sum(c["w"] * c["h"] for c in cards), W * H, delta=1)
                    for i, c in enumerate(cards):
                        self.assertTrue(c["x"] >= 0 and c["y"] >= top and c["x"] + c["w"] <= W and c["y"] + c["h"] <= top + H, c)
                        for b in cards[:i]:
                            self.assertTrue(c["x"] + c["w"] <= b["x"] or b["x"] + b["w"] <= c["x"] or
                                            c["y"] + c["h"] <= b["y"] or b["y"] + b["h"] <= c["y"], (c, b))
                    out = p.evaluate("""() => [...document.querySelectorAll('section')].flatMap(s => { const b = s.getBoundingClientRect(); return [...s.querySelectorAll('text')].filter(t => { const r = t.getBoundingClientRect(); return r.width && (r.left < b.left - 1.5 || r.right > b.right + 1.5 || r.top < b.top - 3 || r.bottom > b.bottom + 4); }).map(t => s.dataset.id + ': ' + t.textContent); })""")
                    self.assertEqual(out, [], "text outside of its card")
            p.context.close()

    def test_text_overlap(self):
        """Two texts of a card do not cover each other."""
        for screen, keys in (("desktop", "1234"), ("tablet", "12"), ("phone", "13")):
            p = self.open(screen)
            for key in keys:
                p.keyboard.press(key)
                bad = p.evaluate("""() => [...document.querySelectorAll('section')].flatMap(s => { const T = [...s.querySelectorAll('text')].map(t => { const r = t.getBoundingClientRect(), k = r.height * 0.22; return { t: t.textContent, l: r.left, r: r.right, a: r.top + k, b: r.bottom - k }; }).filter(t => t.t.trim()); const out = [];
                    for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const w = Math.min(T[i].r, T[j].r) - Math.max(T[i].l, T[j].l), h = Math.min(T[i].b, T[j].b) - Math.max(T[i].a, T[j].a); if (w > 2 && h > 1.5) out.push(s.dataset.id + ': ' + T[i].t + ' / ' + T[j].t); } return out; })""")
                with self.subTest(screen=screen, context=key):
                    self.assertEqual(bad[:25], [], f"{len(bad)} overlaps")
            p.context.close()

    def test_traceable_plots_after_reload(self):
        p = self.open()
        p.reload()
        p.wait_for_function("document.querySelectorAll('section svg').length >= economix.cards.length", timeout=15000)
        x, y = p.evaluate("""() => {
            const t = document.querySelector('section path.trend'), b = t.getBoundingClientRect();
            return [b.x + b.width / 2, b.y + b.height / 2];
        }""")
        p.mouse.move(x, y)
        self.assertTrue(p.is_visible("#tip"))
        self.assertRegex(p.inner_text("#tip"), r"(19|20)\d{2}")
        self.assertEqual(p.evaluate("""() => {const e=document.getElementById('cross'),s=getComputedStyle(e);
            return [e.hidden,s.borderLeftWidth,s.borderLeftStyle,s.borderLeftColor]}"""), [False, '1px', 'dashed', 'rgb(255, 255, 255)'])
        result = p.evaluate("""() => {
            const E = economix, bad = [], seen = new Set(), box = document.createElement('div');
            box.style.cssText = 'visibility:hidden;position:fixed;inset:0';document.body.appendChild(box);
            for (const c of E.cards.filter(c => !c.map && c.form !== 'news')) {
                const out = E.forms[c.form](c, E.wall.view(c), 980, 710);
                box.innerHTML = '<svg width="980" height="710">' + out.svg + '</svg>';
                for (const t of box.querySelectorAll('path.line,path.hair,rect.bar')) {
                    const r = t.getBBox(), v = t.ownerSVGElement.viewBox.baseVal;
                    const y = v.width ? v.y + v.height / 2 : r.y + r.height / 2;
                    const hit = out.hover(r.x + r.width / 2, y);
                    if (!(hit?.h > 0) || !Number.isFinite(hit.x) || !hit.rows.some(a => a.value && a.value !== '–') ||
                        !/(19|20)[0-9]{2}/.test([hit.title,...hit.rows.map(a=>a.label)].join(' '))) bad.push(c.id);
                    seen.add(c.form);
                }
            }
            box.remove();return [bad, [...seen].sort()];
        }""")
        self.assertEqual(result[0][:10], [])
        self.assertEqual(result[1], ["calendar", "curve", "events", "line", "quotes", "range", "table"])

    def test_table_time_alignment(self):
        """A missing start, wider label and extra estimate must not shift a shared observation."""
        p = self.open()
        positions = p.evaluate("""() => {
            const E = economix, v = E.wall.view({}), l = v.line('test.value');
            const t = l.t.at(-1) + 31 * 864e5;
            const short = {...l, v:l.v.map((n,i)=>i<25?null:n), lastText:'12345.6789',
                est:[{p:new Date(t).toISOString().slice(0,10),t,v:105,text:'105'}]};
            const card = {title:'TEST dates', rows:[['One','a'],['Two','b']], cols:[['Test','{}']]};
            const out = E.forms.table(card, {first:([id])=>id==='a'?l:short}, 400, 110);
            const box = document.createElement('div');
            box.innerHTML = '<svg>'+out.svg+'</svg>';
            return [...box.querySelectorAll('path.line:not(.guess)')].map(path=>{
                const [x,y] = path.getAttribute('d').split(' ').at(-20).split(',').map(Number);
                const hit = out.hover(x,y);
                return [x,hit.x,hit.title.split(' · ').at(-1)];
            });
        }""")
        self.assertEqual(len(positions), 2)
        self.assertEqual(positions[0], positions[1])

    def test_extreme_values_fit(self):
        p = self.open()
        bounds = p.evaluate("""() => {
            const E = economix, l = E.wall.view({}).line('test.value','1m');
            const v = [...l.v]; v[15] = -100; v[55] = 300;
            const out = E.forms.line({title:'TEST peaks',lines:[]}, {group:()=>[{...l,v}],next:()=>null}, 530, 350);
            const box = document.createElement('div');
            box.innerHTML = '<svg>'+out.svg+'</svg>';
            const ys = box.querySelector('path.line').getAttribute('d').split(' ').map(pt=>+pt.split(',')[1]);
            const hit = out.hover(200);
            return [Math.min(...ys)-hit.y,hit.y+hit.h-Math.max(...ys)];
        }""")
        self.assertGreater(min(bounds), 0)

    def test_register_and_windows(self):
        p = self.open()
        issues = p.evaluate("""() => {
            const E = economix, bad = [];
            for (const c of E.cards) {
                const v = E.wall.view(c), a = E.forms.references(c,v);
                if (!a.length || a.some(r=>!r.label || !(r.item || r.inputs?.length))) bad.push(c.id);
                if (c.form === 'line' && c.domain === 'commodities' && c.natural === '1y') {
                    if (v.group(c.lines,c).some(l => l.missing || l.scale !== '1y')) bad.push(c.id);
                } else if (c.form === 'line' && (c.domain === 'commodities' || c.row === 'yields')) {
                    const years = c.domain === 'commodities' ? 2 : 4;
                    if (c.years !== years || v.group(c.lines,c).some(l => !l.missing &&
                        (l.scale !== '1m' || l.p.length !== years * 12 + 1))) bad.push(c.id);
                }
                if (c.form === 'quotes') {
                    const svg = E.forms.quotes(c, v, 695, 550).svg;
                    if (!svg.includes('1 year + estimate') || !svg.includes('History up to 8y') ||
                        (a.some(r=>r.estimates?.length) && !svg.includes('line guess'))) bad.push(c.id);
                }
                if (c.form === 'table' && c.domain === 'commodities' && c.years) {
                    for (const [w,h] of [[1050,695],[347,117],[318,103],[202,480],[389,544]]) {
                        const svg = E.forms.table(c, v, w, h).svg;
                        if ((svg.match(/class="line"/g)||[]).length < c.rows.length ||
                            c.rows.some(([,id])=>!svg.includes('data-k="'+id+'"') || !svg.includes('data-k="'+id+'@move2y~1m"')))
                            bad.push([c.id,w,h]);
                    }
                    for (const s of ['wheat','maize','rice','soybeans','eu.milk','eu.milk_hr','eu.maize_hr','eu.feed_wheat_de','copper_ny','cn.copper','cn.aluminium']) {
                        if (!a.some(r=>r.spec==='cmd.'+s+'@move2y~1m' && r.value)) bad.push(s);
                    }
                }
            }
            return bad;
        }""")
        self.assertEqual(issues, [])
        p.click("#sources")
        self.assertEqual(p.locator("#sourcebook option").count(), len(p.evaluate(CARDS)))
        p.select_option("#sourcebook select", "spread_euro")
        labels = p.locator("#sourcebook tbody tr").first.inner_text()
        self.assertIn("it.y10", labels)
        self.assertIn("de.y10", labels)
        self.assertEqual(p.locator("#sourcebook tbody tr").first.locator("a").count(), 2)

    def test_market_curves(self):
        p = self.open()
        checks = p.evaluate("""() => {
          const E = economix;
          return E.cards.filter(c => c.contract || c.implied || c.title.includes('instantaneous forward')).map(c => {
            const v = E.wall.view(c), refs = E.forms.references(c, v), out = E.forms[c.form](c, v, 990, 550);
            const hit = out.hover(300, 225), current = refs.filter(r => r.value && r.label.startsWith('now'));
            return [c.domain, c.contract, c.implied, current.map(r=>r.label), hit?.title, out.svg.includes('bp'),
                    (out.svg.match(/class="line guess"/g)||[]).length, refs.every(r => r.inputs[0].page)];
          });
        }""")
        self.assertEqual({row[0] for row in checks}, {"commodities", "rates", "risk", "inflation"})
        for domain, prefix, implied, labels, title, bp, dashed, linked in checks:
            self.assertTrue(linked, title)
            if prefix:
                self.assertIn(prefix, title)
                self.assertFalse(bp, title)
                count = {"M+": 12, "VX": 8, "W#": 4, "M#": 6, "Q#": 6, "Y#": 6}[prefix]
                self.assertEqual(labels, [f"now · {prefix}{n}" for n in range(1, count + 1)])
            elif implied:
                self.assertEqual(dashed, 4)
            else:
                self.assertIn("now · 20y", labels)
                self.assertTrue(bp)

    def test_static_when_zoomed_out(self):
        p = self.open()
        before = p.evaluate(CARDS)
        p.mouse.move(900, 500), p.mouse.down(), p.mouse.move(500, 300, steps=4), p.mouse.up()
        p.mouse.wheel(0, 400)
        p.wait_for_timeout(200)
        self.assertEqual(p.evaluate(CARDS), before)

    def zoom_point(self, p, factor):
        """Find a grip with room for the whole domain. A layout change can move any card."""
        return p.evaluate("""k => {
            const b = wall.getBoundingClientRect();
            for (const frame of document.querySelectorAll('.frame')) {
                const r = frame.getBoundingClientRect(), x = Math.round(r.left + r.width / 2);
                const y = r.top === b.top ? b.top + 1 : r.bottom === b.bottom ? b.bottom - 1 : Math.round(r.top + r.height / 2);
                if (x - k * (x - r.left) >= b.left && x + k * (r.right - x) <= b.right &&
                    y - k * (y - r.top) >= b.top - 2 && y + k * (r.bottom - y) <= b.bottom + 2) return [x, y];
            }
        }""", factor)

    def test_zoom(self):
        """Where the area fits without a correction, keep the point fixed. Esc restores the full wall."""
        p = self.open()
        before = p.evaluate(CARDS)
        top = p.locator("#wall").bounding_box()["y"]
        for x, y in (self.zoom_point(p, 2.62), (1919, top + 1)):
            under = "([x, y]) => { const s = document.elementFromPoint(x, y).closest('section'), r = s.getBoundingClientRect(); return [s.dataset.id, (x - r.x) / r.width, (y - r.y) / r.height, r.width]; }"
            a = p.evaluate(under, [x, y])
            p.mouse.move(x, y)
            for _ in range(5):
                p.mouse.wheel(0, -120)
            p.wait_for_timeout(250)
            b = p.evaluate(under, [x, y])
            self.assertEqual(a[0], b[0])
            self.assertAlmostEqual(a[1], b[1], delta=0.012)
            self.assertAlmostEqual(a[2], b[2], delta=0.02)
            self.assertGreater(b[3], a[3] * 1.5)
            p.mouse.down(), p.mouse.move(x - 150 if x > 200 else x + 150, y + 60, steps=5), p.mouse.up()
            p.wait_for_timeout(200)
            visible = [c for c in p.evaluate(CARDS) if not c["hidden"]]
            self.assertLessEqual(min(c["x"] for c in visible), 0, "no empty border after a pan")
            p.keyboard.press("Escape")
            self.assertEqual([(c["id"], c["x"], c["y"], c["w"]) for c in p.evaluate(CARDS)], [(c["id"], c["x"], c["y"], c["w"]) for c in before])

    def test_pinch(self):
        """Two fingers zoom and pan. One finger cannot move the wall."""
        p = self.open("tablet")
        cdp = p.context.new_cdp_session(p)

        def touch(kind, *points):
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(points)]})
        cx, cy = self.zoom_point(p, 2)
        under = "([x,y]) => { const s = document.elementFromPoint(x,y).closest('section'), r = s.getBoundingClientRect(); return [s.dataset.id, (x - r.x) / r.width, r.width]; }"
        a = p.evaluate(under, [cx, cy])
        touch("touchStart", (cx - 20, cy), (cx + 20, cy))
        for k in range(1, 5):
            touch("touchMove", (cx - 20 - 5 * k, cy), (cx + 20 + 5 * k, cy))
        p.wait_for_timeout(250)
        b = p.evaluate(under, [cx, cy])
        self.assertEqual(a[0], b[0])
        self.assertAlmostEqual(a[1], b[1], delta=0.02)
        self.assertGreater(b[2], a[2] * 1.5)
        x = p.evaluate("id => document.querySelector(`section[data-id=${id}]`).getBoundingClientRect().x", b[0])
        touch("touchMove", (cx - 10, cy + 20), (cx + 70, cy + 20))
        touch("touchEnd")
        p.wait_for_timeout(200)
        card = p.locator(f"section[data-id={b[0]}]")
        self.assertAlmostEqual(card.bounding_box()["width"], b[2], delta=1)
        self.assertAlmostEqual(card.bounding_box()["x"], x + 30, delta=2)
        touch("touchStart", (400, 300)), touch("touchMove", (440, 320)), touch("touchMove", (460, 330)), touch("touchEnd")
        p.wait_for_timeout(250)
        self.assertAlmostEqual(card.bounding_box()["x"], x + 30, delta=2)
        self.assertAlmostEqual(card.bounding_box()["width"], b[2], delta=1)

    def test_phone_tracking_and_reset(self):
        p = self.open("phone")
        p.evaluate("economix.wall.locate(economix.cards.find(c=>c.id==='test_known'))")
        r = p.locator("section.chosen").bounding_box()
        y = r["y"] + r["height"] / 2
        cdp = p.context.new_cdp_session(p)

        def finger(kind, x):
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if x is None else [{"x": x, "y": y}]})

        finger("touchStart", 50)
        finger("touchMove", 100)
        p.wait_for_selector("#cross:visible", timeout=2000)
        x = p.locator("#cross").bounding_box()["x"]
        finger("touchMove", 200)
        p.wait_for_function("x=>cross.getBoundingClientRect().x > x", arg=x, timeout=2000)
        self.assertAlmostEqual(p.locator("#cross").bounding_box()["x"] - x, 100, delta=5)
        finger("touchMove", 340)
        p.wait_for_function("() => cross.getBoundingClientRect().x > 310", timeout=2000)
        tip = p.locator("#tip").bounding_box()
        self.assertLess(tip["x"] + tip["width"], 340)
        self.assertLess(tip["y"] + tip["height"], y)
        finger("touchEnd", None)
        self.assertEqual(p.locator("section.chosen").bounding_box(), r)
        p.touchscreen.tap(100, y)
        tip = p.locator("#tip").bounding_box()
        self.assertGreaterEqual(tip["x"], 0)
        self.assertLess(tip["y"] + tip["height"], y)
        self.assertTrue(p.evaluate(STATE)["zoomed"])
        p.touchscreen.tap(105, y)
        self.assertFalse(p.evaluate(STATE)["zoomed"])
        p.set_viewport_size({"width": 844, "height": 390})
        self.assertFalse(p.is_visible("#bar nav"))
        p.wait_for_function("() => [...document.querySelectorAll('.frame')].some(e=>e.getBoundingClientRect().right > 390)")
        p.keyboard.press("PageUp")
        self.assertTrue(p.evaluate(STATE)["zoomed"])
        p.mouse.dblclick(150, 300)
        self.assertFalse(p.evaluate(STATE)["zoomed"])

    def test_pinch_past_fit(self):
        """A new grip can enlarge a full-screen card until all its details are available."""
        p = self.open("phone")
        cdp = p.context.new_cdp_session(p)
        for cid, query in (("region_table", "Croatia and wider region"), ("milk", "milk")):
            p.fill("#search", query)
            p.tap("#hit-" + cid)
            card = p.locator("section.chosen")
            self.assertEqual(card.get_attribute("data-id"), cid)
            for _ in range(2):
                r = card.bounding_box()
                for kind, radius in (("touchStart", 40), ("touchMove", 90), ("touchEnd", 0)):
                    points = [{"x": 195 + sign * radius, "y": 420, "id": i} for i, sign in enumerate((-1, 1))]
                    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points if radius else []})
                p.wait_for_function("() => !stage.style.transform", timeout=2000)
                self.assertGreater(card.bounding_box()["width"], r["width"] * 2)
            self.assertTrue(card.locator("path.line").count())
            if cid == "milk":
                self.assertIn("days old", card.text_content())

    def test_live_touches(self):
        """A missed release, cancellation or new grip must not cause a zoom or pan jump."""
        p = self.open("phone")
        def touch(kind, *points):
            return p.evaluate("""([type,points]) => {
                const touches = points.map(([identifier,clientX,clientY]) => new Touch({identifier,clientX,clientY,target:wall}));
                wall.dispatchEvent(new TouchEvent(type,{touches,bubbles:true}));
                const r = document.querySelector('.frame').getBoundingClientRect();
                return [r.x, r.y, r.width];
            }""", [kind, points])
        a = touch("touchstart", (4, 150, 360), (6, 250, 360))
        b = touch("touchmove", (4, 100, 360), (6, 300, 360))
        self.assertAlmostEqual(b[2], 2 * a[2], delta=2)
        c = touch("touchmove", (6, 320, 390), (4, 120, 390))
        self.assertAlmostEqual(c[0] - b[0], 20, delta=1)
        self.assertAlmostEqual(c[1] - b[1], 30, delta=1)
        touch("touchmove", (4, 150, 390))
        d = touch("touchmove", (4, 180, 400))
        self.assertAlmostEqual(d[2], c[2], delta=1)
        self.assertAlmostEqual(d[0], c[0], delta=1)
        touch("touchcancel")
        touch("touchstart", (8, 80, 320))
        e = touch("touchmove", (8, 20, 320))
        self.assertAlmostEqual(e[2], c[2], delta=1)
        self.assertAlmostEqual(e[0], d[0], delta=1)
        touch("touchcancel")
        for y in (65, 360, 720):
            start = touch("touchstart", (9, 10, y), (10, 130, y))
            pan = touch("touchmove", (9, 20, y), (10, 140, y))
            self.assertAlmostEqual(pan[0] - start[0], 10, delta=1)
            zoom = touch("touchmove", (9, 20, y), (10, 141, y))
            self.assertLess(abs(zoom[0] - pan[0]), 12)
            self.assertLess(abs(zoom[1] - pan[1]), 20)
            touch("touchend", (10, 141, y))
            replaced = touch("touchstart", (10, 141, y), (11, 350, y))
            for before, after in zip(zoom, replaced):
                self.assertAlmostEqual(before, after, delta=1)
            reverse = touch("touchmove", (10, 141, y), (11, 349, y))
            self.assertLess(abs(reverse[0] - replaced[0]), 8)
            self.assertLess(abs(reverse[1] - replaced[1]), 12)
            touch("touchend")

    def test_zoom_bounds(self):
        """A domain and then its block and card stay inside the wall on each axis that fits."""
        p = self.open()
        target = p.evaluate("""() => {
          const c = economix.cards.find(c => c.group === 'trio'), s = document.querySelector('[data-id='+c.id+']');
          const b = s.getBoundingClientRect();
          return [c.id, b.right - 2, b.bottom - 2];
        }""")
        p.mouse.move(*target[1:])
        for _ in range(10):
            p.mouse.wheel(0, -180)
            p.wait_for_timeout(160)
            overflow = p.evaluate("""id => {
              const b = wall.getBoundingClientRect(), r = document.querySelector('[data-id='+id+']');
              const block = economix.cards.filter(c => c.group === 'trio').map(c=>document.querySelector('[data-id='+c.id+']'));
              const row = block.slice(0, economix.cards.find(c=>c.id===id).across);
              return [[document.querySelector('.frame[data-domain=inflation]')],block,row,[r]].some(group => {
                if (group.some(s=>s.hidden)) return group.length === 1;
                const rects = group.map(s=>s.getBoundingClientRect());
                const l=Math.min(...rects.map(r=>r.left)), t=Math.min(...rects.map(r=>r.top));
                const x=Math.max(...rects.map(r=>r.right)), y=Math.max(...rects.map(r=>r.bottom));
                return x-l<=b.width && (l<b.left || x>b.right) || y-t<=b.height && (t<b.top || y>b.bottom);
              });
            }""", target[0])
            self.assertFalse(overflow)

    def test_unknown_series(self):
        p = self.open()
        self.assertIn("no data", p.evaluate("document.querySelector('section[data-id=test_unknown]').textContent"))
        self.assertTrue(self.value(p).startswith("103"))

    def test_past_wall(self):
        p = self.open()
        self.assertTrue(self.value(p).startswith("103"))
        self.assertEqual(p.locator("#bar select option").count(), 2, "two updates on this day")
        p.select_option("#bar select", self.times[1])
        p.wait_for_function("document.querySelectorAll('section.past').length > 5")
        self.assertTrue(self.value(p).startswith("102"))
        p.fill("#bar input[type=date]", "2026-12-24")
        p.wait_for_timeout(400)
        self.assertTrue(self.value(p).startswith("101"), "no update on 24 December: the last one before it")
        self.assertEqual(p.inner_text("#bar select").strip(), "12-20 07:00", "the true date and time are on the screen, in Zagreb time")
        p.locator("#bar input[type=date]").blur()
        self.assertEqual(p.input_value("#bar input[type=date]"), "2026-12-20")
        self.assertTrue(all(c["past"] for c in p.evaluate(CARDS)))
        p.click("#bar .fresh")
        p.wait_for_function("!document.querySelector('section.past')")
        self.assertTrue(self.value(p).startswith("103"))

    def test_unavailable_date(self):
        (self.dir / "data/snapshots" / (self.times[1] + ".js")).write_text("", encoding="utf-8")
        p = self.open()
        p.select_option("#bar select", self.times[1])
        p.wait_for_function("document.querySelector('#bar .feeds').classList.contains('bad')", timeout=2500)
        p.keyboard.press("2")
        self.assertEqual(p.input_value("#bar select"), self.times[-1])
        self.assertTrue(self.value(p).startswith("103"))
        self.assertFalse(p.locator("section.past").count())

    def test_damaged_latest_on_start(self):
        broken = self.dir / "data/snapshots" / (self.times[-1] + ".js")
        broken.write_text("", encoding="utf-8")
        p = self.open(clock=True, ready=False)
        p.wait_for_function("document.querySelector('#bar .feeds').classList.contains('bad')", timeout=7000)
        self.assertEqual(p.input_value("#bar select"), self.times[1])
        self.assertTrue(self.value(p).startswith("102"))
        self.assertTrue(all(c["past"] for c in p.evaluate(CARDS)))
        self.write("2026-12-28T080000Z", 104)
        p.clock.fast_forward(61000)
        p.wait_for_function("!document.querySelector('section.past')", timeout=15000)
        self.assertTrue(self.value(p).startswith("104"))

    def test_change_date_while_loading(self):
        p = self.open()
        p.evaluate("""async ([a, b]) => {
            const C = economix.controller, W = economix.wall, open = C.open;
            let release;
            C.open = name => name === a ? new Promise(ok => release = () => ok(open(a))) : open(name);
            const first = W.date(a);
            W.context(economix.contexts[1]);
            await W.date(b);
            release();
            await first;
            W.reset();
        }""", self.times[:2])
        self.assertEqual(p.input_value("#bar select"), self.times[1])
        self.assertTrue(self.value(p).startswith("102"))

    def test_updates_in_same_minute(self):
        self.write("2026-12-28T070013Z", 104)
        p = self.open()
        self.assertEqual(p.locator("#bar select option").all_text_contents(), ["07:00", "08:00:00", "08:00:13"])

    def test_past_card(self):
        p = self.open()
        c = next(c for c in p.evaluate(CARDS) if c["id"] == "test_known")
        p.mouse.click(c["x"] + c["w"] / 2, c["y"] + c["h"] / 2)
        self.assertIn("TEST known", p.inner_text("#bar .what"))
        p.fill("#bar input[type=date]", "2026-12-20")
        p.wait_for_function("document.querySelectorAll('section.past').length === 1")
        self.assertTrue(self.value(p).startswith("101"))
        p.click("#sources")
        self.assertEqual(p.input_value("#sourcebook select"), "test_known")
        self.assertIn("2026-12-20", p.inner_text("#source-date"))
        self.assertIn("101", p.inner_text("#sourcebook tbody"))
        p.keyboard.press("Escape")
        self.assertFalse(p.is_visible("#sourcebook"))
        self.assertIn("TEST known", p.inner_text("#bar .what"))
        p.keyboard.press("Escape")
        p.select_option("#bar select", self.times[1])
        p.wait_for_function("document.querySelectorAll('section.past').length > 5")
        self.assertTrue(self.value(p).startswith("101"), "the card keeps its date when the wall date changes")
        p.click("#bar .fresh")
        p.wait_for_function("!document.querySelector('section.past')")
        self.assertTrue(self.value(p).startswith("103"), "one action returns the wall and all cards")

    def test_live_update(self):
        """A new snapshot changes and blinks only the cards with new values. All settings stay."""
        p = self.open(clock=True)
        p.keyboard.press("2")
        p.evaluate("""() => { window.touched = new Set(); window.flashed = new Set();
            for (const s of document.querySelectorAll('section')) new MutationObserver(m => { for (const x of m) { if (x.target === s) touched.add(s.dataset.id); for (const n of x.addedNodes) if (n.classList?.contains('flash')) flashed.add(s.dataset.id); } }).observe(s, { childList: true, subtree: true }); }""")
        self.write("2026-12-28T080000Z", 150)
        p.clock.fast_forward(61000)
        p.wait_for_function("[...document.querySelectorAll('section[data-id=test_known] [data-k]')].some(e => (e.dataset.v ?? e.textContent).startsWith('150'))", timeout=15000)
        self.assertEqual(p.evaluate("[...touched]"), ["test_known"])
        self.assertEqual(p.evaluate("[...flashed]"), ["test_known"])
        self.assertEqual(p.evaluate(STATE)["context"], "2")

    def test_new_release_blinks_once(self):
        self.snap["events"] = [{"id": "test_release", "time": "2026-12-20T06:00:00Z", "geo": "US", "name": "SYNTHETIC TEST",
                                "unit": "%", "importance": 3, "previous": 1.4, "consensus": 1.5, "source": "test"}]
        self.write("2026-12-28T071000Z", 103)
        p = self.open(clock=True)
        p.keyboard.press("3")
        card = p.locator("section[data-id=calendar]")
        self.assertIn("1.5%", card.text_content())
        self.snap["events"][0]["actual"] = 1.7
        self.write("2026-12-28T080000Z", 103)
        p.clock.fast_forward(61000)
        p.wait_for_function("document.querySelector('section[data-id=calendar]').textContent.includes('1.7%')", timeout=10000)
        self.assertEqual(card.locator(".flash + text").all_text_contents(), ["1.7%"])
        # A small delta can arrive before the first 1.1 second animation has finished.
        card.locator(".flash").wait_for(state="detached", timeout=4000)
        self.write("2026-12-28T090000Z", 103)
        p.clock.fast_forward(61000)
        p.wait_for_function("economix.wall.latest() === '2026-12-28T090000Z'", timeout=10000)
        self.assertFalse(card.locator(".flash").count())

    def test_update_while_in_the_past(self):
        """The wall stays on its past date, and the status bar shows that a new update exists."""
        p = self.open(clock=True)
        p.select_option("#bar select", self.times[1])
        p.wait_for_function("document.querySelectorAll('section.past').length > 5")
        self.write("2026-12-28T080000Z", 150)
        p.clock.fast_forward(61000)
        p.wait_for_function("document.querySelector('#bar .fresh').classList.contains('new')", timeout=15000)
        self.assertTrue(self.value(p).startswith("102"))

    def test_update_with_a_pinned_card(self):
        p = self.open(clock=True)
        p.locator("section[data-id=test_known]").click()
        p.select_option("#bar select", self.times[1])
        p.wait_for_function("document.querySelectorAll('section.past').length === 1")
        p.keyboard.press("Escape")
        self.write("2026-12-28T080000Z", 150)
        p.clock.fast_forward(61000)
        p.wait_for_function("economix.wall.latest() === '2026-12-28T080000Z'", timeout=15000)
        self.assertEqual(p.locator("#bar .fresh.new").count(), 1)
        self.assertTrue(self.value(p).startswith("102"))
        p.click("#bar .fresh")
        self.assertTrue(self.value(p).startswith("150"))
        self.assertEqual(p.locator("#bar .fresh.new").count(), 0)

    def test_blink_waits_for_the_reader(self):
        p = self.open(clock=True)
        p.evaluate("Object.defineProperty(document, 'hidden', { get: () => window.away, configurable: true }); window.away = true;")
        self.write("2026-12-28T080000Z", 150)
        p.clock.fast_forward(61000)
        p.wait_for_function("[...document.querySelectorAll('section[data-id=test_known] [data-k]')].some(e => (e.dataset.v ?? e.textContent).startsWith('150'))", timeout=15000)
        self.assertEqual(p.locator(".flash").count(), 0)
        p.evaluate("window.away = false; document.dispatchEvent(new Event('visibilitychange'));")
        self.assertGreaterEqual(p.locator("section[data-id=test_known] .flash").count(), 1)

    def test_small_cards_have_colour(self):
        p = self.open("phone")
        small = p.evaluate("[...document.querySelectorAll('section')].filter(e => e.offsetWidth < 55 || e.offsetHeight < 28).map(e => [e.dataset.id, e.querySelectorAll('[fill]').length])")
        self.assertFalse([i for i, n in small if not n and i != "test_unknown"])

    def test_no_data_at_all(self):
        shutil.rmtree(self.dir / "data")
        p = self.open(clock=True)
        self.assertGreater(p.evaluate("document.getElementById('stage').textContent.split('no data').length"), 5)
        self.log = [x for x in self.log if "ERR_FILE_NOT_FOUND" not in x]
        self.write(self.times[-1], 103)
        p.clock.fast_forward(61000)
        p.wait_for_function("economix.wall.latest() === '2026-12-28T070000Z'", timeout=15000)
        self.assertTrue(self.value(p).startswith("103"))
        self.assertEqual(p.input_value("#bar select"), self.times[-1])
        self.assertTrue(p.locator("#bar input[type=date]").is_enabled())


class Edge(Page):
    """The same checks in Edge."""
    channel = "msedge"


class Cards(unittest.TestCase):
    """Cards, contexts and catalogue are separate lists. A wrong name in one of them must not stay unnoticed."""
    @classmethod
    def setUpClass(cls):
        with sync_playwright() as play:
            b = play.chromium.launch(channel="chrome")
            p = b.new_page()
            p.goto((ROOT / "index.html").as_uri())
            cls.cards, cls.contexts = p.evaluate("[economix.cards, economix.contexts]")
            cls.shapes = p.evaluate("Object.fromEntries(Object.entries(economix.shapes).map(([k, s]) => [k, { views: Object.keys(s.views), codes: Object.keys(s.paths) }]))")
            b.close()
        cls.series = set(load()[0])

    def known(self, spec):
        """All series of a text such as us.y10@spread:de.y10~1w exist."""
        m = re.fullmatch(r"([^@~]+)(?:@(\w+)(?::([^~]+))?)?(?:~1[dwmqy])?", spec)
        self.assertTrue(m, f"bad text {spec!r}")
        return m[1] in self.series and (not m[3] or m[3] in self.series)

    def test_series(self):
        bad = []
        for c in self.cards:
            for label, *specs in c.get("lines", []):
                if not any(self.known(s) for s in specs):
                    bad.append(f"{c['id']}: {label} {specs}")
            for v in c.get("curves", []):
                bad += [f"{c['id']}: {s}" for _, s in v["points"] if not self.known(s)]
            if "rows" in c:
                have = {(r, k) for r, (_, key) in enumerate(c["rows"]) for k, (_, *specs) in enumerate(c["cols"]) if any(self.known(s.replace("{}", key)) for s in specs)}
                bad += [f"{c['id']}: row {row}" for r, row in enumerate(c["rows"]) if not any(x[0] == r for x in have)]
                bad += [f"{c['id']}: column {col}" for k, col in enumerate(c["cols"]) if not any(x[1] == k for x in have)]
            if "map" in c:
                self.assertIn(c["view"], self.shapes[c["map"]]["views"], c["id"])
                n = sum(any(self.known(s.replace("{}", code.lower())) for s in c["of"]) for code in self.shapes[c["map"]]["codes"])
                if n < 10:
                    bad.append(f"{c['id']}: only {n} areas have data")
        self.assertEqual(bad, [])

    def test_registry(self):
        ids = [c["id"] for c in self.cards]
        self.assertEqual(len(ids), len(set(ids)))
        for c in self.cards:
            self.assertTrue(c["title"] and c["short"] and c["size"] > 0 and c["group"], c["id"])

    def test_contexts(self):
        ids, groups = {c["id"] for c in self.cards}, {c["group"] for c in self.cards}
        self.assertEqual([c["key"] for c in self.contexts], list("1234567890"))
        for c in self.contexts:
            self.assertLessEqual(set(c.get("groups", {})), groups, c["key"])
            self.assertLessEqual(set(c.get("cards", {})), ids, c["key"])
            self.assertTrue(all(isinstance(w, (int, float)) and w > 0 for w in [*c.get("groups", {}).values(), *c.get("cards", {}).values()]), c["key"])


class Files(unittest.TestCase):
    """Contracts that a look into the files can prove."""
    def test_colours_only_in_the_style(self):
        for f in (ROOT / "js").glob("*.js"):
            if f.name != "shapes.js":
                self.assertEqual(re.findall(r"#[0-9a-fA-F]{6}\b|rgb\(|hsl\(", f.read_text("utf-8")), [], f.name)

    def test_only_classic_scripts(self):
        text = (ROOT / "index.html").read_text("utf-8")
        self.assertNotIn("module", text)
        self.assertNotRegex(text, r"https?://")
        for f in (ROOT / "js").glob("*.js"):
            code = f.read_text("utf-8").replace("http://www.w3.org/", "")
            self.assertEqual(re.findall(r"\bfetch\(|XMLHttpRequest|^import |^export |https?://", code, re.M), [], f.name)
            self.assertIn(f"js/{f.name}", text)

    def test_only_the_controller_reads_data(self):
        for f in (ROOT / "js").glob("*.js"):
            if f.name != "controller.js":
                found = re.findall(r"data/|snapshots/|economix\.snapshot|economix\.index", f.read_text("utf-8"))
                self.assertEqual(found, [], f.name)

    def test_oldest_snapshot_of_each_format(self):
        """Old data works with the present page."""
        oldest = {}
        for n in snapshot.names(DATA):
            oldest.setdefault(snapshot.read(DATA, n)["format"], n)
        self.assertTrue(oldest)
        with sync_playwright() as play:
            b = play.chromium.launch(channel="chrome")
            for n in oldest.values():
                with tempfile.TemporaryDirectory() as d:
                    for x in ("js", "css"):
                        shutil.copytree(ROOT / x, Path(d) / x)
                    shutil.copy(ROOT / "index.html", d)
                    (Path(d) / "data/snapshots").mkdir(parents=True)
                    shutil.copy(DATA / "snapshots" / n, Path(d) / "data/snapshots")
                    snapshot.write_index(Path(d) / "data")
                    p, log = b.new_page(), []
                    p.on("pageerror", lambda e: log.append(str(e)))
                    p.on("console", lambda m: log.append(m.text) if m.type == "error" else None)
                    p.goto((Path(d) / "index.html").as_uri())
                    p.wait_for_function("document.querySelectorAll('section [data-k]').length > 50", timeout=15000)
                    self.assertEqual(log, [], n)
                    p.close()
            b.close()


if __name__ == "__main__":
    unittest.main()
