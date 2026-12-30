'use strict';
/* The controller is the only code that reads snapshot files. It gives cards a standard form of data and never draws.
   Data -> controller -> cards: a change on one side does not touch the other side. */
economix.controller = (() => {
  const { num, signed, clamp } = economix.tools;
  const SCALES = ['1d', '1w', '1m', '1q', '1y'];
  const YEAR = { '1w': 52, '1m': 12, '1q': 4, '1y': 1 };
  const DAY = 864e5;
  const day = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Zagreb' }).format;

  /* ---------- snapshot files ---------- */

  /* format number -> function that gives the present form. Old files are never rewritten; a new format adds a reader here. */
  const READ = { 1: s => ({ sources: {}, events: [], forecasts: {}, ...s }) };
  const views = new Map();
  const packed = new Map(), loading = new Map();
  let full;
  let names = [];

  economix.index = list => { names = [...list]; };
  economix.snapshot = s => {
    if (s.gzip) {
      packed.set(s.time.replaceAll(':', ''), s);
      return;
    }
    full = s;
    register(s);
  };
  function register(s) {
    const read = READ[s.format];
    if (!read) throw new Error(`unknown snapshot format ${s.format}`);
    views.set(s.time.replaceAll(':', ''), new View(read(s)));
  }

  // See collector/snapshot.py. Copy changed branches only. Never edit the quarterly base.
  function apply(old, patch) {
    if (!Array.isArray(patch)) {
      const out = { ...old };
      for (const [k, change] of Object.entries(patch)) {
        if (Array.isArray(change) && !change.length) delete out[k];
        else out[k] = apply(old[k], change);
      }
      return out;
    }
    if (patch.length === 1) return patch[0];
    const [length, offset] = patch;
    const out = Array.from({ length }, (_, i) => old[i + offset] ?? null);
    for (let i = 2; i < patch.length; i += 2) out[patch[i]] = patch[i + 1];
    return out;
  }

  /* Load a script again and again: it works on a page opened from disk, where fetch does not. */
  function script(src) {
    return new Promise((ok, no) => {
      const el = document.createElement('script');
      const timer = setTimeout(() => { el.remove(); no(new Error('time limit: ' + src)); }, 30000);
      el.onload = () => { clearTimeout(timer); el.remove(); ok(); };
      el.onerror = () => { clearTimeout(timer); el.remove(); no(new Error('cannot load ' + src)); };
      el.src = src;
      document.head.append(el);
    });
  }
  const checkIndex = () => script('data/index.js?' + Date.now()).then(() => names);
  const EMPTY = { time: new Date().toISOString(), sources: {}, axes: {}, series: {}, forecasts: {}, events: [] };
  /* The view of a snapshot. Without a name (no data yet) the view is empty, and all cards show "no data". */
  async function load(name) {
    await script(`data/snapshots/${name}.js`);
    const record = packed.get(name);
    if (record) {
      packed.delete(name);
      const bytes = Uint8Array.from(atob(record.gzip), c => c.charCodeAt(0));
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
      let data = await new Response(stream).json();
      if (record.base) {
        if (!/^\d{4}-\d\d-\d\dT\d{6}Z$/.test(record.base) || record.base >= name) throw new Error('invalid base');
        const base = full?.time.replaceAll(':', '') === record.base ? full : await raw(record.base);
        if (!base) throw new Error('missing full snapshot ' + record.base);
        data = apply(base, data);
      }
      if (data.time !== record.time) throw new Error('wrong snapshot time ' + name);
      register(data);
      if (!record.base) full = data;
    }
    if (!views.has(name)) throw new Error('incomplete snapshot ' + name);
    return full?.time.replaceAll(':', '') === name ? full : null;
  }
  function raw(name) {
    if (!loading.has(name)) loading.set(name, load(name).finally(() => loading.delete(name)));
    return loading.get(name);
  }
  async function open(name) {
    if (!name) return new View(EMPTY);
    if (!views.has(name)) await raw(name);
    return views.get(name);
  }
  const keep = used => { for (const name of views.keys()) if (!used.has(name)) views.delete(name); };

  /* ---------- time ---------- */

  const moments = new Map();
  /* The end of a period as a number: 2026-12-25, 2026-11, 2026-Q4, 2026 */
  function moment(p) {
    let t = moments.get(p);
    if (t === undefined) {
      const [, y, q, m, d] = /^(\d{4})(?:-Q(\d)|-(\d\d)(?:-(\d\d))?)?$/.exec(p);
      t = d ? Date.UTC(+y, m - 1, +d) : Date.UTC(+y, q ? q * 3 : m ? +m : 12, 0);
      moments.set(p, t);
    }
    return t;
  }
  function following(scale, p) {
    if (scale === '1y') return String(+p + 1);
    if (scale === '1q') { const [y, q] = p.split('-Q').map(Number); return q === 4 ? `${y + 1}-Q1` : `${y}-Q${q + 1}`; }
    if (scale === '1m') { const [y, m] = p.split('-').map(Number); return m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, '0')}`; }
    const t = new Date(moment(p) + (scale === '1w' ? 7 : 1) * DAY);
    if (scale === '1d') while (t.getUTCDay() % 6 === 0) t.setUTCDate(t.getUTCDate() + 1);
    return t.toISOString().slice(0, 10);
  }

  /* ---------- how a card can show a series ---------- */

  const change = (a, b) => a == null || b == null || b === 0 || a * b < 0 ? null : (a / b - 1) * 100;
  const before = (v, i) => { while (--i >= 0) if (v[i] != null) return v[i]; return null; };
  // Daily changes use the previous trading day. Longer periods require the preceding period.
  const prior = (r, i) => r.scale === '1d' ? before(r.v, i) : r.v[i - 1];
  const each = (r, f, more) => ({ ...r, v: r.v.map((x, i) => x == null ? null : f(x, i)), ...more });
  const lag = (r, n, f, more) => each(r, (x, i) => i < n ? null : f(x, r.v[i - n]), more);
  const pop = { '1d': 'd/d', '1w': 'w/w', '1m': 'm/m', '1q': 'q/q', '1y': 'y/y' };

  const BP = { unit: 'bp', dp: 0 }, isRate = r => r.unit === '%' && r.dp === 2;
  const inflation = id => [`${id}.nsa@yoy`, `${id}.nsa2010@yoy`, `${id}@yoy`, `${id}_yoy`];
  const SHOW = {
    level: r => r,
    yoy: (r, _, view) => { const b = ago(r, view); return each(r, (x, i) => change(x, b[i]), { unit: '%', dp: 1, tag: 'y/y' }); },
    year: (r, _, view) => { const b = ago(r, view), k = isRate(r) ? 100 : 1; return each(r, (x, i) => b[i] == null ? null : (x - b[i]) * k, { tag: 'in 1 year', ...(k > 1 && BP) }); },
    /* Price change in %, or for an interest rate the difference in basis points: from one point to the next, or in one year */
    move: r => isRate(r) ? each(SHOW.diff(r), x => x * 100, BP) : SHOW.chg(r),
    move1y: (r, _, view) => isRate(r) ? SHOW.year(r, _, view) : SHOW.yoy(r, _, view),
    move2y: r => lag(r, 2 * YEAR[r.scale], change, { unit: '%', dp: 1, tag: '2y change' }),
    chg: r => each(r, (x, i) => change(x, prior(r, i)), { unit: '%', dp: r.scale === '1d' ? 2 : 1, tag: pop[r.scale] }),
    diff: r => each(r, (x, i) => { const b = prior(r, i); return b == null ? null : x - b; }, { tag: pop[r.scale] }),
    saar: r => each(r, (x, i) => { const c = change(x, prior(r, i)); return c == null ? null : ((1 + c / 100) ** (YEAR[r.scale] ?? 252) - 1) * 100; }, { unit: '%', dp: 1, tag: 'annual rate' }),
    '3m': r => r.scale === '1m' ? lag(r, 3, (a, b) => { const c = change(a, b); return c == null ? null : ((1 + c / 100) ** 4 - 1) * 100; }, { unit: '%', dp: 1, tag: '3m annual rate' }) : SHOW.saar(r),
    roll: r => r.scale === '1y' || !YEAR[r.scale] ? r : each(r, (_, i) => { const w = r.v.slice(i - YEAR[r.scale] + 1, i + 1); return i + 1 < YEAR[r.scale] || w.includes(null) ? null : w.reduce((a, b) => a + b, 0); }, { tag: '1y sum' }),
    index: r => { const i = r.v.findIndex(Boolean); return each(r, (x, j) => i < 0 || j < i ? null : x / r.v[i] * 100, { unit: 'index', dp: 1, tag: 'start = 100' }); },
    spread: (r, other, view) => pair(r, view.raw(other, r.scale), (a, b) => (a - b) * 100, BP),
    minus: (r, other, view) => pair(r, view.raw(other, r.scale), (a, b) => a - b, {}),
    ratio: (r, other, view) => pair(r, view.raw(other, r.scale), (a, b) => b ? a / b : null, { unit: 'ratio', dp: undefined }),
    gbptonne: (r, other, view) => {
      const fx = view.raw(other, r.scale, true);
      if (r.unit !== 'US cents per pound' || fx?.unit !== 'USD per GBP') return null;
      return each(r, (cents, i) => fx.v[i] ? cents * 10 / (0.45359237 * fx.v[i]) : null, { unit: 'GBP per tonne', dp: 0, tag: 'converted' });
    },
    share: (r, other, view) => pair(r, view.raw(other, r.scale), (a, b) => b ? a / b * 100 : null, { unit: '%', dp: 1 }),
    real: (r, other, view) => {
      const rhs = view.first(inflation(other), '', r.scale);
      return pair(r, !rhs.missing && rhs, (x, y) => x - y, { unit: '%', dp: 1, tag: 'real', rhs });
    },
  };
  /* The value one year before each point. 100 days do not reach that far, so daily points use the weekly values. */
  function ago(r, view) {
    if (r.scale !== '1d') return r.v.map((_, i) => r.v[i - YEAR[r.scale]] ?? null);
    const w = view.raw(r.id, '1w'), at = new Map(w.p.map((p, i) => [p, w.v[i]]));
    return r.t.map(t => { const d = new Date(t - 364 * DAY); d.setUTCDate(d.getUTCDate() + 5 - d.getUTCDay()); return at.get(d.toISOString().slice(0, 10)) ?? null; });
  }
  /* Two series together. The second can have a coarser scale: its last value before each date counts. */
  function pair(a, b, f, more) {
    if (!b) return null;
    let k = -1, last = null;
    return each(a, (x, i) => {
      while (k + 1 < b.t.length && b.t[k + 1] <= a.t[i]) if (b.v[++k] != null) last = b.v[k];
      return last == null ? null : f(x, last);
    }, more);
  }

  /* ---------- meaning of a number: the only place that decides good or bad ---------- */

  /* First match of "id@show" counts. up: 1 a rise is good, -1 a rise is bad, 0 no direction (rise green, fall red).
     target: good near this value, bad at a distance of "far". centre: good above it by "far" (dir -1: below).
     rank: 1 a high place in the own history is good, -1 bad. */
  let RULES = [[/^/, { up: 0 }]];
  const rules = list => { RULES = [...list, [/^/, { up: 0 }]]; };
  /* A published rate is judged as the calculated one: gb.cpi_yoy.core@level -> gb.cpi.core@yoy */
  const same = key => key.replace(/_(yoy|qoq)((?:\.\w+)*)@level$/, (_, k, part) => `${part}@${k === 'yoy' ? 'yoy' : 'chg'}`)
    .replace(/^us\.cpi\.nsa2010@yoy$/, 'us.cpi.nsa@yoy');
  const rule = key => RULES.find(([re]) => re.test(same(key)))[1];

  /* Score from -1 (bad) to 1 (good), 0 neutral, null unknown */
  function judge(key, v, i) {
    const r = rule(key), x = v[i];
    if (x == null) return null;
    if (r.target != null) return clamp(1 - 2 * Math.max(0, Math.abs(x - r.target) - r.far / 5) / r.far, -1, 1);
    if (r.centre != null) return clamp((x - r.centre) / r.far, -1, 1) * (r.dir ?? 1);
    if (r.rank) {
      const known = v.filter(y => y != null);
      return known.length < 5 ? 0 : (2 * known.filter(y => y < x).length / (known.length - 1) - 1) * r.rank;
    }
    const steps = [];
    for (let k = Math.max(1, i - 60); k <= i; k++) { const b = before(v, k); if (v[k] != null && b != null) steps.push(v[k] - b); }
    const move = steps.pop();
    if (move == null) return 0;
    const usual = Math.sqrt(steps.reduce((a, b) => a + b * b, 0) / (steps.length || 1));
    return clamp(move / ((usual || Math.abs(move) || 1) * 1.5), -1, 1) * (r.up || 1);
  }
  const state = score => score == null ? 'off' : score > 0.15 ? 'good' : score < -0.15 ? 'bad' : 'flat';
  /* Colour of a score, mixed from the colours of the page. */
  const paint = score => score == null ? 'var(--off)' : `color-mix(in oklab,var(--${score < 0 ? 'bad' : 'good'}) ${Math.round(Math.abs(score) ** 0.7 * 100)}%,var(--flat))`;

  /* ---------- estimates ---------- */

  const METHODS = ['poll', 'official', 'market', 'model'];
  /* basis of an event or a forecast -> the way to show the series that gives the same number */
  const SHOWN = { level: 'level', yoy: 'yoy', mom: 'chg', qoq: 'chg', saar: 'saar', diff: 'diff' };
  const SIZE = { thousand: 1e3, mn: 1e6, million: 1e6, bn: 1e9, billion: 1e9, tn: 1e12, trillion: 1e12 };
  const size = unit => SIZE[unit.split(' ').find(word => word in SIZE)] ?? 1;
  /* Yearly forecasts of the IMF belong to other series IDs than the monthly and quarterly data. */
  const YEARLY = [[/^(\w+)\.(?:cpi@yoy|cpi_yoy@level)$/, 'inflation'], [/^(\w+)\.(?:gdp@(?:yoy|chg)|gdp_yoy@level)$/, 'gdp_growth'], [/^(\w+)\.unemp@level$/, 'unemp'],
    // US federal debt and balance differ from the IMF general government measures.
    [/^(?!us\.)(\w+)\.gov_debt@level$/, 'debt'], [/^(?!us\.)(\w+)\.gov_balance@level$/, 'balance']];
  /* Days after the end of a period in which its value is still normally the latest one */
  const LATE = { '1d': 12, '1w': 16, '1m': 80, '1q': 170, '1y': 800 };

  /* ---------- one snapshot, as cards see it ---------- */

  class View {
    #s; #memo = new Map(); #next; #from; #until; #forecasts; #links = new Map();
    constructor(s) {
      this.#s = s; this.time = Date.parse(s.time); this.name = s.time.replaceAll(':', '');
      this.#forecasts = Map.groupBy(Object.entries(s.forecasts).map(([id, f]) => ({ id, ...f })), f => f.series);
      for (const e of s.events) if (e.series) this.#links.set(e, this.#link(e));
    }

    /* The latest update is compared with the clock, so old data shows its real age. A past update keeps its own time. */
    get now() { return names.length && this.name !== names.at(-1) ? this.time : Date.now(); }

    /* A timed release can change the calendar and estimates before the next hourly age check. */
    clock() {
      const now = this.now;
      if (this.#from <= now && now < this.#until) return this.#from;
      this.#from = now;
      this.#until = (Math.floor(now / 36e5) + 1) * 36e5;
      for (const e of this.#s.events) {
        const time = Date.parse(e.time);
        if (!e.date_only && time > now && time < this.#until) this.#until = time;
      }
      this.#memo.clear();
      this.#next = undefined;
      return this.#from;
    }

    has(id) { return id in this.#s.series; }
    ids(re) { return Object.keys(this.#s.series).filter(id => re.test(id)); }
    place(geo) { return this.#s.geo?.[geo]?.name ?? geo; }
    sources() { return Object.entries(this.#s.sources).map(([id, x]) => ({ id, ...x })); }
    news() { return this.#s.news ?? []; }

    /* A published rate and a change of the same index can arrive on different days. Use the latest period. */
    first(specs, label, want) {
      let best;
      for (const s of specs) {
        const x = this.line(s, want);
        if (!best || best.missing) best = x;
        else if (!x.missing && same(`${x.id}@${x.show}`) === same(`${best.id}@${best.show}`)
          && (x.t[x.i] > best.t[best.i] || x.t[x.i] === best.t[best.i] && best.failed && !x.failed)) best = x;
      }
      return { ...best, label, choices: specs };
    }

    /* Describe the inputs actually selected in this snapshot. Keep the report independent of the current catalogue. */
    describe(l) {
      const inputs = [l.spec, l.other].filter(Boolean).map(spec => {
        const id = spec.split(/[@~]/)[0], s = this.#s.series[id];
        if (!s) return { id, spec, missing: true };
        const { name, source, freq, unit, adj, agg, page, retrieved, status, check, note } = s;
        return { id, spec, name, source, publisher: this.#s.sources[source]?.name, freq, unit, adj, agg, page, retrieved, status, check, note };
      });
      const e = this.next(l.id, l.show === 'when' ? undefined : l.show);
      const event = e && { id: e.id, name: e.name, time: e.time, source: e.source };
      return { spec: l.spec, choices: l.choices, inputs, event, scale: l.scale, unit: l.unit, basis: l.tag, start: l.start,
        period: l.missing ? null : l.p[l.i], value: l.missing ? null : l.lastText, stale: l.stale,
        estimates: l.est.map(({ p, text, method, author, made, ref, source }) => ({ p, text, method, author, made, ref, source })) };
    }

    /* The lines of one plot: [[label, spec, substitute, ...], ...]. They share one interval: the longest natural one, or "natural" if the card fixes it.
       Quarterly data beside data with a shorter interval joins a monthly plot.
       Lines with different units, and all lines of a card with "rebase", get y: the change in % since their common start. */
    group(lines, { natural, rebase, years } = {}) {
      const known = specs => specs.map(s => SCALES.indexOf(this.#s.series[s.split(/[@~]/)[0]]?.freq)).find(i => i >= 0), all = lines.map(([, ...specs]) => known(specs)).filter(i => i >= 0);
      const long = Math.max(0, ...all), want = natural ?? SCALES[long === 3 && all.some(i => i < 3) ? 2 : long];
      const L = lines.map(([label, ...specs]) => this.history(this.first(specs, label, years ? '1m' : want), years)), live = L.filter(l => !l.missing);
      if (!rebase && new Set(live.map(l => l.unit)).size < 2) return L;
      /* A single close cannot set the start for the other markets. Each tooltip gives the actual base date. */
      const start = years ? -Infinity : Math.max(...live.filter(l => l.prev != null).map(l => l.t[l.v.findIndex(Boolean)] ?? -Infinity));
      return L.map(l => {
        if (l.missing) return l;
        const common = l.t.findIndex((t, i) => t >= start && l.v[i]), k = common >= 0 ? common : l.v.findIndex(Boolean);
        const since = v => v == null || k < 0 ? null : (v / l.v[k] - 1) * 100;
        return { ...l, start: l.p[k], y: l.v.map((v, i) => i < k ? null : since(v)), est: l.est.map(e => ({ ...e, y: since(e.v) })) };
      });
    }

    /* A common calendar window, before rebasing. A late start must not erase the other series' history. */
    history(l, years) {
      if (!years || l.missing) return l;
      const end = moment(this.#s.axes['1m'].at(-1)), d = new Date(end);
      const start = Date.UTC(d.getUTCFullYear() - years, d.getUTCMonth() + 1, 0), i = l.t.findIndex(t => t >= start);
      if (i < 0 || i > l.i) return { ...l, missing: true, score: null, state: 'off', est: [] };
      return { ...l, p: l.p.slice(i), t: l.t.slice(i), v: l.v.slice(i), i: l.i - i, from: start, until: end };
    }

    /* 100 daily closes cannot cover a year. Use the same instrument at weekly and monthly intervals. */
    horizons(l) {
      const at = (n, scale) => {
        const x = scale ? this.line(l.spec, scale) : l;
        const part = this.history(x, n);
        const from = !part.missing && n > 1 ? part.t[part.v.findIndex(Number.isFinite)] : part.from;
        return { ...part, from, label: l.label, est: n === 1 ? l.est.slice(0, 1) : [] };
      };
      return [at(1, l.scale === '1d' && '1w'), at(8, ['1d', '1w'].includes(l.scale) && '1m')];
    }

    /* Published values at the wanted interval, or (if not exact) at the next longer one that exists */
    raw(id, want, exact) {
      const s = this.#s.series[id];
      if (!s) return null;
      const from = SCALES.indexOf(want), scale = (exact ? [want] : [...SCALES.slice(from), ...SCALES.slice(0, from).reverse()]).find(k => s.points[k]?.some(x => x != null));
      if (!scale) return null;
      const p = this.#s.axes[scale], v = s.points[scale];
      const part = s.unit.startsWith('fraction');                            // 0.031 is shown as 3.1%
      return { id, scale, p, t: p.map(moment), v: Array(p.length - v.length).fill(null).concat(part ? v.map(x => x == null ? null : x * 100) : v), unit: part ? '%' : s.unit, dp: part ? 1 : decimals(s, id) };
    }

    /* The standard form of one line, cell or quote. spec: 'id', 'id@show', 'id@show:other id', and with '~1w' only at this interval.
       'id@when' is the date of the next event of the series. want: an interval such as '1m'. Without it, the natural interval of the data. */
    line(spec, want) {
      this.clock();
      const key = spec + '|' + want;
      let x = this.#memo.get(key);
      if (!x) this.#memo.set(key, x = this.#make(spec, want));
      return x;
    }

    #make(spec, want) {
      const [what, fixed] = spec.split('~'), [id, how = 'level'] = what.split('@'), [show, other] = how.split(/:(.*)/), s = this.#s.series[id];
      const base = { spec, id, show, other, label: s?.name ?? id, missing: true, state: 'off', score: null, est: [] };
      if (show === 'when') return this.#when(base, s);
      const r = s && this.raw(id, fixed ?? want ?? s.freq, !!fixed), shown = r && SHOW[show](r, other, this);
      if (!shown) return base;
      let i = shown.v.length - 1;
      while (i >= 0 && shown.v[i] == null) i--;
      if (i < 0) return base;
      const { v, unit, dp, tag, scale, p, t } = shown;
      const last = v[i], prev = before(v, i), key = `${id}@${show}`;
      const own = this.raw(id, s.freq), rhs = shown.rhs ?? (other && this.line(other));
      // The latest observation can lack the base for a change. Date the change by its own last usable period.
      const latest = own.v.findLastIndex(x => x != null), earlier = scale === own.scale && i < latest;
      const days = Math.max(0, Math.floor((this.now - (earlier ? t[i] : own.t[latest])) / DAY));
      const failed = s.status === 'stale' || !!rhs?.failed, stale = failed || days > LATE[s.freq] || !!rhs?.stale, age = Math.max(days, rhs?.age ?? 0);
      const conflict = s.check && !s.check.agrees ? s.check : rhs?.conflict ?? null, score = stale ? null : conflict ? 0 : judge(key, v, i);
      const points = unit === '%' || unit === 'bp', ratio = show === 'index' || show === 'gbptonne' || show === 'level' && !unit.startsWith('grade');
      const step = prev == null ? null : points ? (last - prev) * (unit === '%' && dp === 2 ? 100 : 1) : ratio ? change(last, prev) : last - prev;
      const x = { spec, id, show, other: rhs?.spec, label: s.name, name: s.name, geo: s.geo, unit, dp, tag: tag ?? '', scale, p, t, v, i, last, prev, score, stale, age,
        state: state(score), conflict, failed, source: rhs?.source && rhs.source !== s.source ? `${s.source} / ${rhs.source}` : s.source, page: s.page, retrieved: s.retrieved,
        date: scale === '1d' || earlier ? p[i] : s.last[0], agg: s.agg, adj: s.adj ?? '', note: s.note ?? '', check: conflict ?? s.check,
        rule: rule(key), freq: s.freq,
        lastText: text(last, unit, dp),
        stepText: step == null ? '' : points ? signed(step, unit === '%' && dp === 2 ? 0 : dp) + (unit === '%' && dp === 2 ? 'bp' : '') : ratio ? signed(step, 2 - (Math.abs(step) >= 10)) + '%' : signed(step, dp) };
      x.est = this.#estimates(x, r, other);
      return x;
    }

    #when(base, s) {
      const e = this.next(base.id), days = e && (Date.parse(day(Date.parse(e.time))) - Date.parse(day(this.now))) / DAY;
      return e ? { ...base, missing: false, name: e.name, geo: s.geo, unit: '', tag: '', scale: 'date', p: [e.time.slice(0, 10)], t: [Date.parse(e.time)], v: [days], i: 0, last: days, score: 0, state: 'flat', rule: rule(''), date: e.time.slice(0, 10), source: e.source,
        lastText: new Date(e.time).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'Europe/Zagreb' }), stepText: days ? `in ${days} day${days === 1 ? '' : 's'}` : 'today' } : base;
    }

    /* Next values that are not published yet: the best method first, one value for each period. */
    #estimates(x, r) {
      const found = [], known = x.t[x.i], add = (p, v, method, author, made, ref, source) => { if (v != null && moment(p) > known) found.push({ p, t: moment(p), v, method, author, made, ref, source }); };
      const next = this.next(x.id, x.show);
      if (next?.consensus != null && x.scale === x.freq) add(next.period || following(x.scale, x.p[x.i]), next.consensus * this.#links.get(next).size, 'poll', 'consensus', this.#s.time.slice(0, 10), next.id, next.consensus_source ?? next.source);
      /* Forecasts at the interval of the line. A rate or a price can also continue with forecasts at a longer interval: each one stands at the end of its period. */
      const yearly = x.scale === '1y' && YEARLY.map(([re, k]) => { const m = re.exec(`${x.id}@${x.show}`); return m && `${m[1]}.weo.${k}`; }).find(Boolean);
      // Changing the CPI base leaves its annual growth rate unchanged. Index levels still need the same base.
      const id = x.show === 'yoy' ? same(`${x.id}@yoy`).split('@')[0] : x.id;
      const usable = [id, yearly].flatMap(key => (this.#forecasts.get(key) ?? []).filter(f => key === yearly || SHOWN[f.basis] === x.show));
      const scales = x.agg === 'last' ? SCALES.slice(SCALES.indexOf(x.scale)) : [x.scale];
      for (const f of usable) if (scales.includes(f.scale)) for (const [p, v] of f.points) add(p, v, f.method, f.author, f.made, f.id, f.source);
      const n = YEAR[x.scale];
      if (n > 1 && x.show === 'yoy' && x.scale === x.freq && !found.length) {      // own calculation: usual change of this month or quarter in the last 3 years
        const growth = [1, 2, 3].map(k => change(r.v[x.i + 1 - n * k], r.v[x.i - n * k])).filter(Number.isFinite).map(c => 1 + c / 100), base = r.v[x.i + 1 - n];
        if (growth.length > 1 && base) add(following(x.scale, x.p[x.i]), (r.v[x.i] * growth.reduce((a, b) => a + b, 0) / growth.length / base - 1) * 100, 'model', 'own calculation: base effect', this.#s.time.slice(0, 10));
      }
      found.sort((a, b) => a.t - b.t || METHODS.indexOf(a.method) - METHODS.indexOf(b.method) || (b.made ?? '').localeCompare(a.made ?? ''));
      return [...Map.groupBy(found, e => e.t).values()].map(([e, ...rest]) => ({ ...e, text: text(e.v, x.unit, x.dp), all: [e, ...rest] }));
    }

    /* Calendar */
    #past(e, now, today) {
      if (!e.date_only) return Date.parse(e.time) <= now;
      const date = e.time.slice(0, 10);
      return date < today || date === today && (e.actual != null || !!this.#links.get(e)?.observed);
    }
    events() {
      const now = this.now, today = day(now);
      return this.#s.events.map(e => {
        const t = Date.parse(e.time), known = e.actual != null, dp = e.unit === '%' ? 1 : undefined, link = this.#links.get(e), spec = link?.spec ?? '';
        const surprise = known && e.consensus != null ? e.actual - e.consensus : null, r = spec ? rule(spec) : null;
        const dir = r ? r.up ?? r.dir ?? r.rank ?? (r.target != null ? Math.sign(r.target - e.actual) : 0) : 0;
        const values = Object.fromEntries(['actual', 'consensus', 'previous', 'revised'].map(k => [k, e[k] == null ? '' : text(e[k], e.unit, dp)]));
        // A later snapshot can include revisions. Its observation is never the first release or a surprise.
        values.observed = !known && t <= this.time ? link?.observed ?? '' : '';
        if (surprise != null) values.surprise = text(surprise, e.unit, dp);
        return { ...e, t, past: this.#past(e, now, today), state: surprise == null ? 'off' : surprise === 0 ? 'flat' : (surprise > 0 ? 1 : -1) * (dir || 1) > 0 ? 'good' : 'bad', surprise,
          spec, misfit: !!e.series && !spec, text: values, observation: link?.description };
      });
    }
    /* The next event of a series, shown in this way or in any way */
    next(id, show) {
      this.clock();
      if (!this.#next) {
        const now = this.now, today = day(now);
        this.#next = this.#s.events.filter(e => this.#links.get(e) && !this.#past(e, now, today));
      }
      return this.#next.find(e => e.series === id && (!show || SHOWN[e.basis] === show));
    }
    /* The series behind an event. The numbers of the event must fit the latest values of the series:
       a link with a wrong series, unit or basis must not become an estimate. */
    #link(e) {
      const s = this.#s.series[e.series], show = SHOWN[e.basis], r = s && show && this.raw(e.series, s.freq), x = r && SHOW[show](r, null, this);
      if (!x) return null;
      const k = e.unit ? size(e.unit) / size(x.unit) : 1, known = x.v.filter(v => v != null).slice(-60), given = e.previous ?? e.actual ?? e.consensus, test = given * k;
      const usual = Math.sqrt(known.slice(1).reduce((sum, v, i) => sum + (v - known[i]) ** 2, 0) / Math.max(1, known.length - 1));
      if (given != null && !known.slice(-3).some(v => Math.abs(v - test) <= Math.max(2.5 * usual, 0.06, Math.abs(test) / 100))) return null;
      const v = x.v[x.p.indexOf(e.period)], unit = e.unit || x.unit;
      return { spec: `${e.series}@${show}`, size: k, observed: v == null ? '' : text(v / k, unit, k === 1 ? x.dp : undefined),
        description: [e.period, x.tag, unit, s.adj, s.source].filter(Boolean).join(' · ') };
    }
  }

  /* Decimals of the published level. undefined: they follow from the size of the number. */
  function decimals({ unit, topic, last: [, v] }, id) {
    if (unit === 'EUR per kWh') return 4;
    if (unit === 'EUR per MWh' && id.includes('.futures.')) return 2;
    if (id.includes('.futures.')) return unit === 'USD per barrel' ? 3 : 4;
    if (unit === '%') return ['Central banks', 'Money markets', 'Bonds', 'Credit'].includes(topic) ? 2 : 1;
    if (/^(grade|score)/.test(unit)) return 0;
    if (/^%|^per 1000|^thousand/.test(unit)) return 1;
    if (unit.startsWith('index')) return unit === 'index EU=100' || Math.abs(v) >= 1000 ? 0 : Math.abs(v) < 5 ? 3 : 1;
    if (topic === 'Currencies' && unit.includes(' per ')) return Math.abs(v) < 20 ? 4 : 2;
  }
  const GRADES = 'D C CC CCC− CCC CCC+ B− B B+ BB− BB BB+ BBB− BBB BBB+ A− A A+ AA− AA AA+ AAA'.split(' ');
  const text = (v, unit, dp) => unit?.startsWith('grade') ? GRADES[Math.round(v)] ?? num(v, 0) : num(v, dp) + (unit?.startsWith('%') ? '%' : unit === 'bp' ? 'bp' : '');
  /* The form for all tables: last known value, then the next estimate in brackets */
  const withEstimate = x => x.missing ? '–' : x.lastText + (x.est[0] ? ` (${x.est[0].text})` : '');

  return { SCALES, checkIndex, open, keep, moment, paint, state, rules, withEstimate, text, inflation, names: () => names };
})();
