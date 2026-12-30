'use strict';
/* Plot forms. Each form draws one card as SVG text from controller data: (card, view, w, h) -> {svg, hover}.
   The size in pixels alone selects the level of detail. Lines use the numbered series colours in order.
   All other colours come only from states and scores of the controller. */
economix.forms = (() => {
  const { esc, clamp, width, ticks, num, signed } = economix.tools;
  const C = economix.controller;
  const DAY = 864e5, MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
  const ZAGREB = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Zagreb', weekday: 'short', day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  const local = t => Object.fromEntries(ZAGREB.formatToParts(t).map(p => [p.type, p.value]));
  const level = (w, h) => w < 60 || h < 32 ? 0 : w < 156 || h < 86 ? 1 : w < 560 || h < 300 ? 2 : 3;
  const f1 = x => +x.toFixed(1);
  const lineClass = i => 's' + (i + 1);

  /* ---------- small parts ---------- */

  const T = (x, y, s, size, cls = '', anchor = '', key = '') => s === '' && !key ? '' : `<text x="${f1(x)}" y="${f1(y)}" font-size="${f1(size)}"${cls && ` class="${cls}"`}${anchor && ` text-anchor="${anchor}"`}${key && ` data-k="${esc(key)}"`}>${esc(s)}</text>`;
  const R = (x, y, w, h, more) => `<rect x="${f1(x)}" y="${f1(y)}" width="${f1(Math.max(0, w))}" height="${f1(Math.max(0, h))}" ${more}/>`;
  /* The longest of several names that fits, or nothing: a text is never cut in the middle. */
  const fit = (names, w, size, bold) => names.find(n => n && width(n, size, bold) <= w) ?? '';
  /* Long free text, for example a headline, may end with dots. */
  function cut(s, w, size) {
    if (width(s, size) <= w) return s;
    let n = Math.max(1, Math.floor(s.length * w / width(s, size)));
    while (n > 1 && width(s.slice(0, n) + '…', size) > w) n--;
    return n > 3 ? s.slice(0, n).trimEnd() + '…' : '';
  }
  const names = card => [card.title, ...(card.short?.split('|') ?? [])];
  /* A period as text: 2026-11 -> Nov 26 */
  function period(p) {
    const [y, m, d] = p.split('-');
    return d ? `${+d} ${MONTHS[m - 1]}` : m?.[0] === 'Q' ? `${m} ${y.slice(2)}` : m ? `${MONTHS[m - 1]} ${y.slice(2)}` : y;
  }
  const dated = p => p.length === 10 ? `${period(p)} ${p.slice(0, 4)}` : p.length === 7 ? `${period(p).split(' ')[0]} ${p.slice(0, 4)}` : p;
  const unit = l => l.unit === '%' || l.unit === 'bp' || l.unit?.startsWith('grade') ? '' : l.unit;
  const mark = x => (x.conflict ? '≠' : '') + (x.stale || x.failed ? '!' : '');
  const estimate = e => [e.method, e.made, e.author].filter(Boolean).join(' · ');

  /* Title row. Right side: interval and last period, so that old data is easy to see: the longest of several forms that fits. */
  function head(card, w, size, right = '', state = '') {
    const rs = size * 0.86, title = fit(names(card), w - 7, size, true), side = fit([right].flat(), w - width(title, size, true) - 14, rs);
    return T(4, size + 1, title, size, 'b') + (side ? T(w - 4, size + 1, side, rs, state || 'dim', 'end') : '');
  }

  /* A card as one colour: the smallest size */
  function tile(card, w, h, score, stale, lines) {
    const size = clamp(Math.min(h * 0.62, w / 4.2), 6, 10), strength = score == null || stale ? 0.55 : 0.45 + 0.55 * Math.min(1, Math.abs(score));
    let s = `<rect class="tile" width="${w}" height="${h}" fill="${C.paint(stale ? null : score)}" fill-opacity="${strength.toFixed(2)}" data-k="tile" data-v="${esc(lines?.[0])}"/>`;
    const name = fit(names(card).reverse(), w - 3, size, true), text = lines?.find(t => width(t, size, true) <= w - 3) ?? '';
    if (name && h >= size + 1) s += T(w / 2, h >= size * 2.3 && text ? h / 2 - 1 : h / 2 + size * 0.36, name, size, 'ink b', 'middle');
    if (name && text && h >= size * 2.3) s += T(w / 2, h / 2 + size, text, size, 'ink b', 'middle');
    return s;
  }
  const known = l => l.y ?? l.v, firstPoint = l => l.t[known(l).findIndex(Number.isFinite)];
  const medianStart = lines => lines.map(firstPoint).sort((a, b) => a - b)[(lines.length - 1) >> 1];
  /* History windows reserve at most one quarter for estimates. The detail panel keeps the entire forecast. */
  const forecasts = (l, tiny) => tiny ? [] : l.until ? l.est.filter(e => e.t <= l.until + 92 * DAY) : l.est;

  /* Lay out each column once, after all value labels have taken their space.
     The chart and the pointer use the same time axis. */
  function insets() {
    const plots = [];
    return {
      add(l, x, y, w, h, options) {
        if (!l.missing && known(l).some(Number.isFinite)) plots.push({ l, x, y, w, h, ...options });
      },
      finish(svg, fallback, overlay = '') {
        for (const column of Map.groupBy(plots, p => p.x).values()) {
          const lines = column.map(p => p.l), w = Math.min(...column.map(p => p.w));
          /* A slower series must not compress all the others. Keep at least
             the last two observations of each row, even if it ended early. */
          const from = Math.min(medianStart(lines), ...lines.map(l => {
            const prev = known(l).findLastIndex((v, i) => i < l.i && v != null);
            return l.from ?? l.t[prev < 0 ? l.i : prev];
          }));
          const until = Math.max(...column.flatMap(({ l, tiny }) => [l.until ?? l.t[l.i], ...forecasts(l, tiny).map(e => e.t)]));
          const slot = column.some(p => p.bars) ? w / Math.max(12, ...lines.map(l => l.t.length + l.est.length)) : 0;
          for (const p of column) {
            const chart = plot([p.l], p.x, p.y, w, p.h, { ...p, from, until, slot });
            svg += chart.svg;
            if (chart.svg) { p.at = chart.at; p.w = w; }
          }
        }
        const hover = (px, py) => {
          const p = plots.find(a => a.at && px >= a.x && px <= a.x + a.w && py >= a.y && py <= a.y + a.h);
          const base = fallback(px, py);
          if (!p) return base;
          const hit = p.at(px);
          return { ...hit, title: [base?.title, hit.title].filter(Boolean).join(' · '),
            rows: [...hit.rows, { state: 'off', value: p.l.scale, label: [unit(p.l), p.l.source].filter(Boolean).join(' · ') }] };
        };
        return { svg: svg + overlay, hover };
      }
    };
  }

  /* Many values as coloured cells. Tiny black traces show the actual history of each cell. */
  function mosaic(card, cells, w, height, fallback, { columns, top = 0, heading = '', down = false } = {}) {
    const x = top ? 2 : 0, y = top, h = height - top, traces = insets();
    w -= 2 * x;
    const n = cells.length, cols = columns ?? Math.max(1, Math.min(n, Math.round(Math.sqrt(n * w / h)))), rows = Math.ceil(n / cols), cw = w / cols, ch = h / rows, gap = Math.min(cw, ch) > 5 ? 1 : Math.min(cw, ch) > 3 ? 0.5 : 0;
    const svg = cells.map((c, i) => {
      const px = x + (down ? Math.floor(i / rows) : i % cols) * cw, py = y + (down ? i % rows : Math.floor(i / cols)) * ch;
      const opacity = c.stale ? 0.7 : c.score == null ? 0.25 : (0.4 + 0.6 * Math.abs(c.score)).toFixed(2);
      const rect = R(px, py, cw - gap, ch - gap, `fill="${C.paint(c.stale ? null : c.score)}" fill-opacity="${opacity}" ${c.spec ? `data-k="${esc(c.spec)}" data-v="${esc(c.lastText)}"` : ''}`);
      const trend = c.trend ?? c;
      if (trend.v && trend.prev != null) traces.add(trend, px, py, cw - gap, ch - gap, { tiny: true });
      return rect + (c.conflict ? `<path class="conflict" d="M${f1(px)},${f1(py + ch - gap)}l${f1(cw - gap)},${f1(gap - ch)}"/>` : '');
    }).join('');
    return traces.finish(heading + svg, (px, py) => {
      const col = Math.floor((px - x) / cw), row = Math.floor((py - y) / ch), i = down ? col * rows + row : row * cols + col;
      return col < 0 || row < 0 || !cells[i] ? null : fallback(cells[i], i);
    }, top ? '' : over(card, w, h));
  }

  /* ---------- time plot ---------- */

  function timeTicks(t0, t1, scale, w, size) {
    const days = (t1 - t0) / DAY, room = width('28 Dec', size) + 9;
    for (const [unit, n, len] of [['d', 1, 1], ['d', 7, 7], ['d', 14, 14], ['m', 1, 30.4], ['m', 2, 61], ['m', 3, 91], ['m', 6, 183], ['y', 1, 365], ['y', 2, 731], ['y', 5, 1826], ['y', 10, 3652], ['y', 20, 7305], ['y', 50, 18262]]) {
      if (days / len * room > w || scale === '1y' && unit !== 'y') continue;
      const out = [], a = new Date(t0);
      if (unit === 'd') { const d = new Date(Date.UTC(a.getUTCFullYear(), a.getUTCMonth(), a.getUTCDate())); if (n > 1) while (d.getUTCDay() !== 1) d.setUTCDate(d.getUTCDate() + 1); for (; d <= t1; d.setUTCDate(d.getUTCDate() + n)) out.push([+d, `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`]); }
      if (unit === 'm') for (let k = a.getUTCFullYear() * 12 + Math.ceil(a.getUTCMonth() / n) * n; ; k += n) { const t = Date.UTC(Math.floor(k / 12), k % 12); if (t > t1) break; out.push([t, k % 12 ? MONTHS[k % 12] : String(Math.floor(k / 12))]); }
      if (unit === 'y') for (let y = Math.ceil(a.getUTCFullYear() / n) * n; ; y += n) { const t = scale === '1y' ? Date.UTC(y, 11, 31) : Date.UTC(y, 0); if (t > t1) break; out.push([t, String(y)]); }
      return out.filter(([t]) => t >= t0);
    }
    return [];
  }

  /* The ends of the lines: name, last value, next estimate and change of each one, with as much detail as the place permits.
     Each one stands beside the end of its line, and none covers another. at(l): the height of the last point. */
  function tags(lines, size, w, h) {
    const gap = 3, row = size * 1.14, len = (s, b) => s ? width(s, size, b) : 0, most = f => Math.max(0, ...lines.map(f));
    const last = l => l.missing ? '–' : l.lastText, next = l => l.est?.[0] ? `(${l.est[0].text})` : '', step = l => l.up ? l.stepText : '', name = (l, k) => l.label.split('|')[k] ?? l.label.split('|')[0];
    const v = most(l => len(last(l), 1)), e = most(l => len(next(l))), c = most(l => len(step(l))), sizes = Math.max(...lines.map(l => l.label.split('|').length));
    const forms = [], add = (form, k, rows, wide, share) => forms.push({ form, k, rows, total: wide + 6, share });
    for (let k = 0; k < sizes; k++) { const a = most(l => len(name(l, k))); add('two', k, 2, Math.max(a + gap + v, e + c + (e && c && gap)), 0.3); add('full', k, 1, a + gap + v + (e && e + gap) + (c && c + gap), 0.3); }
    for (let k = 0; k < sizes; k++) add('base', k, 1, most(l => len(name(l, k))) + gap + v + 7, 0.44);
    add('bare', 0, 1, v + 7, 0.36);
    const signs = most(l => len(mark(l), 1)), { form, k, rows, total } = forms.find(f => f.total + signs <= w * f.share && lines.length * row * f.rows <= h) ?? { total: 0 }, a = form && most(l => len(name(l, k)));
    return { w: form ? total + signs : 0, draw(x, y, high, at) {
      if (!form) return '';
      const th = row * rows, order = [...lines].sort((p, q) => at(p) - at(q)), pos = [];
      order.forEach((l, i) => { pos[i] = Math.max(at(l) - th / 2, i ? pos[i - 1] + th : y); });
      for (let i = pos.length - 1; i >= 0; i--) pos[i] = Math.min(pos[i], i === pos.length - 1 ? y + high - th : pos[i + 1] - th);
      return order.map((l, i) => {
        const by = pos[i] + size * 0.93, x0 = x + 6, dim = l.missing || l.stale ? ' dim' : '';
        let s = `<g class="${l.cls}">${R(x, pos[i] + 0.7, 2.6, th - 1.4, 'class="flag"')}</g><g class="${l.state}">`;
        if (form !== 'bare') s += T(x0, by, name(l, k), size, 'dim');
        const vx = x + (form === 'bare' ? total - 7 : form === 'two' ? total : 6 + a + gap + v);
        s += `<text x="${f1(vx)}" y="${f1(by)}" font-size="${f1(size)}" class="b${dim}" text-anchor="end" data-k="${esc(l.spec)}">${esc(last(l))}</text>`;
        if (mark(l)) s += `<g class="flat">${T(vx + 1, by, mark(l), size, 'v b')}</g>`;
        else if (form === 'base' || form === 'bare') { const d = l.up; if (d) s += `<path class="dot" d="M${f1(vx + 1.5)},${f1(by - (d > 0 ? 0.5 : size * 0.62))}h4.6l-2.3,${d > 0 ? -4.4 : 4.4}z"/>`; }
        if (form === 'two') s += T(x0, by + row, next(l), size) + T(x + total, by + row, step(l), size, 'v', 'end');
        if (form === 'full') s += T(vx + gap, by, next(l), size) + T(x + total, by, step(l), size, 'v', 'end');
        return s + '</g>';
      }).join('');
    } };
  }

  /* Lines (or bars) in a rectangle -> {svg, at(px)}. Each line brings the class of its colour. axes: with scales. named: with tags at the ends of the lines. */
  function plot(lines, x, y, w, h, { axes = 0, bars = false, named = 0, tiny = false, from, until, slot } = {}) {
    const ok = lines.filter(l => !l.missing && known(l).some(Number.isFinite));
    if (!ok.length || w < (tiny ? 5 : 8) || h < (tiny ? 3 : 5)) return { svg: '', at: () => null };
    const size = clamp(h / 14, 8, 11), bottom = axes ? size + 3 : 0, ph = tiny ? h : Math.max(4, h - bottom), ends = named ? tags(lines, named, w, h - (axes ? 2 : 0)) : { w: 0 }, pw = Math.max(4, w - ends.w - (ends.w ? 3 : 0));
    /* The window starts where at least half of the lines have data. Estimates extend it to the right. */
    const lead = ok.reduce((a, b) => C.SCALES.indexOf(b.scale) < C.SCALES.indexOf(a.scale) ? b : a);
    const t0 = from ?? lead.from ?? Math.max(lead.t[0], medianStart(ok)), last = lead.until ?? Math.max(...ok.map(l => l.t[l.i]));
    const sets = ok.map(l => ({ l, pts: known(l).map((v, i) => [l.t[i], v, i]).filter(([t, v]) => v != null && t >= t0 - 1), est: forecasts(l, tiny).map(e => [e.t, e.y ?? e.v, e]) })).filter(s => s.pts.length);
    if (!sets.length) return { svg: '', at: () => null };
    const t1 = until ?? Math.max(last, ...sets.flatMap(s => s.est.map(e => e[0])));
    const all = sets.flatMap(s => [...s.pts, ...s.est].map(p => p[1]));
    let lo = Math.min(...all), hi = Math.max(...all);
    if (bars) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
    const goal = tiny || ok[0].y ? null : ok[0].rule.target, span = hi - lo || Math.abs(hi) || 1;
    if (goal != null && goal < hi + span * 0.25 && goal > lo - span * 0.25) { lo = Math.min(lo, goal); hi = Math.max(hi, goal); }
    const pad = (hi - lo || Math.abs(hi) * 0.1 || 1) * (tiny ? 0.16 : 0.04);
    if (!(bars && lo === 0)) lo -= pad;
    if (!(bars && hi === 0 && lo < 0)) hi += pad;
    const inset = slot ? slot / 2 : tiny ? 0.7 : 1.5;
    const X = t => x + inset + (t1 > t0 ? (t - t0) / (t1 - t0) : 0.5) * (pw - 2 * inset), Y = v => y + (hi - v) / (hi - lo) * ph;
    let s = '', over = '';
    if (axes) {
      const ty = ticks(lo, hi, clamp(Math.floor(ph / (size * 2.7)), 1, 8)), step = ty.length > 1 ? ty[1] - ty[0] : hi - lo, dp = ty.every(Number.isInteger) ? 0 : clamp(Math.ceil(-Math.log10(step) + 0.01) + (/[2]5$/.test(String(step)) ? 1 : 0), 0, 5);
      for (const v of ty) {
        const py = Y(v);
        s += `<path class="grid" d="M${f1(x)},${f1(py)}h${f1(pw)}"/>`;
        over += T(x + 1, py - size < y - 1 ? py + size * 0.95 : py - 1.5, num(v, dp), size, 'dim halo');
      }
      let free = x;
      for (const [t, name] of timeTicks(t0, t1, lead.scale, pw, size)) {
        const px = X(t), half = width(name, size) / 2;
        s += `<path class="grid" d="M${f1(px)},${f1(y)}v${f1(ph)}"/>`;
        if (px - half >= free && px + half <= x + w) { s += T(px, y + h - 1, name, size, 'dim', 'middle'); free = px + half + 5; }
      }
    }
    if (!tiny && lo < 0 && hi > 0) s += `<path class="ref" d="M${f1(x)},${f1(Y(0))}h${f1(pw)}"/>`;
    if (goal != null && goal > lo && goal < hi) s += `<path class="goal" d="M${f1(x)},${f1(Y(goal))}h${f1(pw)}"/>`;
    const thick = f1(clamp(Math.min(pw / 260, ph / 130) + 0.8, 1.1, 2));
    let g = '';
    for (const { l, pts, est } of [...sets].reverse()) {                  // the first line lies on top
      const xy = pts.map(([t, v]) => `${f1(X(t))},${f1(Y(v))}`), end = pts.at(-1);
      if (tiny) {
        if (pts.length > 1) g += `<path class="trend" d="M${xy.join(' ')}"/>`;
        continue;
      }
      g += `<g class="${l.cls}"${l.stale ? ' opacity=".5"' : ''}>`;
      if (bars) {
        const base = Y(clamp(0, lo, hi)), bw = Math.max(1, slot * 0.72);
        g += [...pts, ...est].map(([t, v, e]) => `<rect x="${f1(X(t) - bw / 2)}" y="${f1(Math.min(base, Y(v)))}" width="${f1(bw)}" height="${f1(Math.max(0.6, Math.abs(Y(v) - base)))}" class="bar${typeof e === 'object' ? ' guess' : ''}"/>`).join('');
      } else {
        if (pts.length > 1) g += `<path class="line${l.implied ? ' guess' : ''}" d="M${xy.join(' ')}" stroke-width="${thick}"/>`;
        if (est.length) g += `<path class="line guess" d="M${xy.at(-1)} ${est.map(([t, v]) => `${f1(X(t))},${f1(Y(v))}`).join(' ')}" stroke-width="${thick}"/>` + (axes && est.length < 7 ? est.map(([t, v]) => `<circle class="ring" cx="${f1(X(t))}" cy="${f1(Y(v))}" r="1.9"/>`).join('') : '');
        g += `<circle class="dot" cx="${f1(X(end[0]))}" cy="${f1(Y(end[1]))}" r="${f1(thick * 1.25)}"/>`;
      }
      g += '</g>';
    }
    s += (bars ? `<svg x="${f1(x)}" y="${f1(y)}" width="${f1(pw)}" height="${f1(ph)}" viewBox="${f1(x)} ${f1(y)} ${f1(pw)} ${f1(ph)}">${g}</svg>` : g) + over;
    if (named) s += ends.draw(x + pw + 3, y, h - (axes ? 2 : 0), l => ok.includes(l) ? Y(known(l)[l.i]) : Infinity);
    /* values at a pointer position, for the tooltip */
    const LEN = { '1d': 4, '1w': 7, '1m': 31, '1q': 92, '1y': 366 };
    const at = px => {
      const t = t0 + (px - x - inset) / Math.max(1, pw - 2 * inset) * (t1 - t0), close = (list, t) => list.reduce((a, b) => Math.abs(b[0] - t) < Math.abs(a[0] - t) ? b : a);
      const hits = sets.map(({ l, pts, est }) => ({ l, p: close([...pts, ...est], t) })), hit = hits.reduce((a, b) => Math.abs(b.p[0] - t) < Math.abs(a.p[0] - t) ? b : a), when = hit.p[0], guess = typeof hit.p[2] === 'object', p = guess ? hit.p[2].p : hit.l.p[hit.p[2]];
      return { x: X(when), y, h: ph, title: dated(p) + (guess ? ' estimate' : ''),
        rows: sets.map(({ l, pts, est }) => {
          const [t, v, e] = close([...pts, ...est], when), g = typeof e === 'object' ? e : null, there = Math.abs(t - when) <= Math.max(LEN[l.scale], LEN[lead.scale]) * 0.6 * DAY;
          const label = [l.label.split('|')[0], named && unit(l)].filter(Boolean).join(' · '), basis = l.tag && !label.includes(l.tag) ? ' ' + l.tag : '';
          return { state: l.cls ?? l.state, value: there ? C.text(g ? g.v : l.v[e], l.unit, l.dp) : '–', label: label + (l.y && there ? ` ${signed(v, 1)}% since ${dated(l.start)}` : basis) + (there && t !== when ? ` · ${dated(g ? g.p : l.p[e])}` : '') + (g && there ? ` (${estimate(g)})` : '') };
        }) };
    };
    return { svg: s, at };
  }

  /* ---------- lines ---------- */

  const resolve = (card, view) => card.lines.map(([label, ...specs]) => view.first(specs, label));
  function stamp(l) { return l.missing ? 'no data' : `${mark(l)}${l.tag ? l.tag + ' · ' : ''}${l.scale} · ${l.scale === '1d' ? period(l.date) : period(l.p[l.i])}`; }
  const when = e => { const p = local(Date.parse(e.time)); return `${p.weekday} ${p.day} ${p.month}` + (e.date_only ? '' : ` ${p.hour}:${p.minute}`); };

  function lineCard(card, view, w, h) {
    const L = view.group(card.lines, card).map((l, i) => ({ ...l, implied: card.implied, cls: lineClass(i), up: /[1-9]/.test(l.stepText) ? Math.sign(l.last - l.prev) : 0 })), live = L.filter(l => !l.missing), n = level(w, h);
    const tip = p => ({ title: card.title, rows: L.map(l => ({ state: l.cls, value: l.missing ? 'no data' : C.withEstimate(l), label: l.label.split('|')[0] + (l.missing ? `: ${l.id}` : `${l.tag ? ' ' + l.tag : ''}  ${l.stepText}  ${period(l.p[l.i])}`) })), ...p, ...(p && { title: `${card.title}, ${p.title}` }) });
    if (n === 0) return mosaic(card, L, w, h, () => tip(), { columns: Math.min(L.length, w > h * 2.4 ? 4 : 2) });
    if (!live.length) return { svg: head(card, w, clamp(h / 9, 8, 13)) + T(w / 2, h / 2 + 4, 'no data', clamp(h / 8, 8, 14), 'dim', 'middle'), hover: () => tip() };
    const size = n === 1 ? clamp(Math.min(h / 5.5, w / 12), 8, 10.5) : clamp(Math.min(w / 24, h / 11), 9, 14), side = n === 3 ? clamp(w * 0.28, 190, 380) : 0, pw = w - side, y = size + 3.5;
    const top = live.reduce((a, b) => b.t[b.i] > a.t[a.i] ? b : a), date = top.scale === '1d' ? period(top.date) : period(top.p[top.i]), basis = top.y && top.start ? live.some(l => l.start !== top.start) ? '% from first' : `% since ${period(top.start)}` : '';
    const ev = n > 1 && h > 128 ? live.map(l => view.next(l.id, l.show)).filter(Boolean).sort((a, b) => a.time < b.time ? -1 : 1)[0] : null, fs = size * 0.8, foot = ev ? fs + 3 : 2;
    const p = plot(L, 3, y, pw - 6, h - y - foot, { axes: n > 1 ? 1 : 0, named: n === 1 ? clamp(Math.min((h - y) / Math.max(4.7, L.length * 1.15), w / 13), 7, 9) : clamp(Math.min(h / 12.5, w / 21), 8, 12.5) });
    const span = card.years && card.years + 'y';
    let s = head(card, pw, size, [[basis, span, top.scale, date], [span, top.scale, date], [span, date], [span || date]].map(a => a.filter(Boolean).join(' · '))) + p.svg;
    if (ev) s += T(4, h - 3, cut(['next ' + when(ev), ev.name, ev.consensus != null && `est. ${C.text(ev.consensus, ev.unit, 1)}`, ev.previous != null && `prev. ${C.text(ev.previous, ev.unit, 1)}`].filter(Boolean).join(' · '), pw - 8, fs), fs, 'dim');
    if (side) s += details(L, view, pw + 6, 4, side - 10, h - 8);
    return { svg: s, hover: px => tip(px < pw ? p.at(px) : null) };
  }

  /* Level 3: exact values, range, sources, age and all known estimates */
  function details(L, view, x, y, w, h) {
    const size = clamp(h / 34, 9, 12), row = size * 1.35, end = y + h;
    let s = `<path class="grid" d="M${f1(x - 4)},${f1(y)}v${f1(h)}"/>`, ly = y + size;
    const rows = Math.floor(h / row / L.length - 0.4);
    for (const l of L) {
      const bottom = ly + (rows - 0.5) * row;
      const put = (a, b, cls = '') => { if (ly > bottom) return; const bw = width(b, size, true); s += T(x, ly, cut(a, w - bw - 6, size), size, 'dim') + T(x + w, ly, b, size, cls || 'b', 'end'); ly += row; };
      if (l.missing) { put(`${l.label.split('|')[0]}: ${l.id}`, 'no data'); continue; }
      const step = width(l.stepText, size);
      s += `<g class="${l.cls}">${R(x, ly - size * 0.8, 5, size * 0.9, 'class="flag"')}</g>` + T(x + 8, ly, cut(l.label.split('|')[0], w - width(l.lastText, size, true) - step - 18, size), size, 'b') + T(x + w - step - 4, ly, l.lastText, size, 'b', 'end') + `<g class="${l.state}">${T(x + w, ly, l.stepText, size, 'v', 'end')}</g>`; ly += row;
      const known = l.v.filter(v => v != null), lo = Math.min(...known), hi = Math.max(...known);
      put([l.unit, l.adj, l.name].filter(Boolean).join(', '), l.tag);
      put(`${l.source}, ${period(l.date)}${l.date.length === 10 ? ' ' + l.date.slice(0, 4) : ''}`, `${l.age} days old`, l.stale ? 'flat v b' : 'b');
      if (l.conflict) put(`check ${l.conflict.source} ${period(l.conflict.period)}`, `${num(l.conflict.ours)} ≠ ${num(l.conflict.theirs)}`, 'flat v b');
      for (const e of l.est.slice(0, 3)) for (const a of e.all.slice(0, 3)) put(`${period(e.p)} · ${estimate(a)}`, `(${C.text(a.v, l.unit, l.dp)})`);
      put(`range of ${known.length} points`, `${num(lo, l.dp)} … ${num(hi, l.dp)}`);
      if (l.check?.agrees) put(`check ${l.check.source} ${period(l.check.period)}`, 'agrees');
      if (l.note) put(l.note, '');
      ly += row * 0.4;
    }
    const live = L.filter(l => !l.missing).slice(0, Math.max(1, Math.floor(w / size / 5) - 1)), main = live[0], cw = w / (live.length + 1);
    if (!main || ly + row * 3 > end) return s;
    s += `<path class="grid" d="M${f1(x)},${f1(ly - size)}h${f1(w)}"/>` + live.map((l, c) => T(x + (c + 2) * cw, ly, cut(l.label.split('|').at(-1), cw - 10, size), size, 'b', 'end') + `<g class="${l.cls}">${R(x + (c + 1) * cw + 5, ly - size * 0.8, 3, size * 0.9, 'class="flag"')}</g>`).join('');
    for (let i = main.i; i >= 0 && (ly += row) <= end; i--) {
      s += T(x, ly, period(main.p[i]) + (main.scale === '1w' ? ' ' + main.p[i].slice(2, 4) : ''), size, 'dim');
      live.forEach((l, c) => { const k = l.p.indexOf(main.p[i]); if (l.v[k] != null) s += T(x + (c + 2) * cw, ly, num(l.v[k], l.dp), size, '', 'end'); });
    }
    return s;
  }

  /* A line beside its value in a list or a table: it has the colour of the value */
  const own = l => ({ ...l, cls: l.state });

  /* ---------- list of quotes ---------- */

  function quotes(card, view, w, h) {
    const L = resolve(card, view), n = level(w, h), size = clamp(Math.min(h / 9, w / 14), 8, 13);
    const main = L.find(l => !l.missing), top = n ? size + 4 : 0;
    const tip = l => l ? { title: l.name ?? l.label, rows: [
      { state: l.state, value: C.withEstimate(l), label: l.unit ?? '' },
      { state: l.state, value: l.stepText, label: l.missing ? l.id : `${stamp(l)} · ${l.source}` },
      ...(l.est[0] ? [{ state: 'off', value: l.est[0].text, label: `${dated(l.est[0].p)} · ${estimate(l.est[0])}` }] : [])
    ] } : null;
    if (n === 0) return mosaic(card, L, w, h, tip);
    const H = h - top - 1, min = 9.5;
    let cols = 1;
    while (H / Math.ceil(L.length / cols) < min && w / (cols + 1) >= 62) cols++;
    const rows = Math.ceil(L.length / cols), rh = H / rows, cw = w / cols;
    if (rh < min) return mosaic(card, L, w, h, tip, { top, heading: head(card, w, size) });
    const traces = insets(), fs = clamp(rh * 0.74, 7.5, 12.5), move = Math.max(...L.map(l => width(l.stepText ?? '', fs)));
    const labels = Math.max(...L.map(l => width(l.label, fs))), valueWidth = f => Math.max(...L.map(l => width(f(l), fs, true)));
    const data = cw - labels - move - 23, next = cols === 1 && data - valueWidth(C.withEstimate) >= 110;
    const value = next ? C.withEstimate : l => l.missing ? '–' : l.lastText, val = valueWidth(value);
    const full = cw - 8 >= Math.min(labels, 60) + val + move + 10, spark = data - val, dual = cols === 1 && spark >= 88;
    const left = labels + 9, half = (spark - 8) / 2, hs = size * 0.8;
    const titleSpace = dual ? left + Math.max(0, half / 2 - width('1 year + estimate', hs) / 2 - 3) : w;
    let s = head(card, titleSpace, size, dual ? '' : main ? stamp(main) : 'no data');
    if (dual) {
      const caption = (x, space, ...names) => T(x, size + 1, fit(names, space, hs), hs, 'dim', 'middle');
      s += caption(left + half / 2, half, '1 year + estimate', '1y + est.') + caption(left + half * 1.5 + 8, half, 'History up to 8y', '≤8y')
        + caption(w - move - 10 - val / 2, val, next ? 'Last (est.)' : 'Last', 'Last') + caption(w - 3 - move / 2, move, 'Change', 'Chg')
        + `<path class="grid" d="M${f1(left + half + 4)},2v${h - 4}"/>`;
    }
    L.forEach((l, i) => {
      const x = Math.floor(i / rows) * cw + 3, y = top + i % rows * rh, by = y + rh * 0.5 + fs * 0.36, r = x + cw - 6;
      s += `<g class="${l.state}">` + R(full ? r - move - 3 : x - 1, y + 0.5, full ? move + 4 : cw - 4, rh - 1, `class="wash" fill="${C.paint(l.stale ? null : l.score)}"`);
      s += T(x + 1, by, cut(l.label, r - x - (full ? move + 6 : 2) - val - 4, fs), fs);
      s += T(full ? r - move - 7 : r - 1, by, value(l), fs, 'b', 'end', l.spec);
      if (full) s += T(r - 1, by, l.stepText ?? '', fs, 'v', 'end');
      s += '</g>';
      if (!l.missing && full && spark > 26) {
        const series = dual ? view.horizons(l) : [l];
        series.forEach((a, j) => { traces.add({ ...a, cls: l.state }, x + left - 3 + j * (half + 8), y + 1.5, dual ? half : spark, rh - 3); });
      }
    });
    const cell = (px, py) => py < top ? null : tip(L[Math.floor(px / cw) * rows + Math.floor((py - top) / rh)]);
    return traces.finish(s, cell);
  }
  /* Name over a mosaic, if there is room */
  function over(card, w, h) {
    if (h <= 12) return '';
    const labels = names(card).slice(1), t = fit(labels, w - 4, 6, true);
    if (!t) return '';
    const size = clamp(Math.min(h * 0.4, (w - 4) / width(t, 1, true)), 6, 9);
    return R(1, 1, width(t, size, true) + 3, size + 2, 'class="cover"') + T(2.5, size + 0.5, t, size, 'b');
  }

  /* ---------- table: categories by indicators ---------- */

  const tableRows = (card, view) => card.rows.map(([label, key]) => ({ label, key, cells: card.cols.map(([name, ...specs]) => view.first(specs.map(s => s.replaceAll('{}', key)), name.split('|')[0])) }));
  const priceLine = (g, view, years) => view.history(view.line(g.cells[0].spec, '1m'), years);
  function table(card, view, w, h) {
    const n = level(w, h), size = clamp(Math.min(h / 12, w / 20), 8, 13);
    const grid = tableRows(card, view);
    const all = grid.flatMap(g => g.cells), traces = insets();
    const cell = (l, i) => ({ title: grid[Math.floor(i / card.cols.length)].label.split('|')[0] + ' · ' + l.label, rows: [{ state: l.state, value: C.withEstimate(l), label: l.name ?? l.id }] });
    const tiles = (top = 0) => {
      const data = card.years ? grid.flatMap(g => g.cells.map((l, i) => ({
        ...l, trend: i ? view.history(l, card.years) : priceLine(g, view, card.years)
      }))) : all;
      return mosaic(card, data, w, h, cell, { columns: card.cols.length, top, heading: top ? head(card, w, size) : '' });
    };
    if (n === 0) return tiles();
    const top = size + 4, hs = clamp(size * 0.8, 7, 10), H = h - top - hs - 4;
    /* A long table continues in a second or third block. If the room is still too small, it shows its first rows, the important ones. Zoom shows the others. */
    let blocks = 1;
    const minWidth = card.years ? 106 : (card.cols.length + 2) * 19;
    while (H / Math.ceil(grid.length / blocks) < (card.years ? 7.4 : 10) && w / (blocks + 1) >= minWidth) blocks++;
    const every = Math.ceil(grid.length / blocks), rows = H / every >= 7.4 ? every : Math.floor(H / 8.6), bw = w / blocks, rh = H / rows;
    /* A narrow price block keeps the price, the history and its full-period change. The row label still gives every change. */
    const compact = card.years && bw < 300, cols = compact ? [0, card.cols.length - 1] : card.cols.map((_, i) => i);
    if (rows < every && (rows < 4 || (bw - 20) / cols.length < 17)) return tiles(top);
    const history = card.years && bw >= minWidth ? bw * (compact ? 0.3 : 0.22) : 0;
    const fs = clamp(Math.min(rh * 0.76, compact ? bw / 18 : (bw - history) / cols.length / 4.2), 6, 14);
    const shown = grid.slice(0, rows * blocks), part = shown.length < grid.length && `${shown.length} of ${grid.length}`;
    const annual = card.annual && rh >= 21, kind = card.annual ? 'latest year (forecast) · years vary' : 'last (next estimate)';
    let s = head(card, w, size, [[kind, part], [part || kind]].map(a => a.filter(Boolean).join(' · ')));
    const wide = shown.some(g => width(g.label.split('|')[0], fs) > bw * 0.3) ? 1 : 0, label = g => cut(g.label.split('|')[wide] ?? g.label, bw * 0.3, fs), lw = Math.max(...shown.map(g => width(label(g), fs))) + 6;
    const first = lw + history, cw = (bw - first - 3) / cols.length;
    for (let b = 0; b < blocks; b++) {
      if (history) s += T(b * bw + lw + history / 2, top + hs - 1, fit([`Price · ${card.years}y · monthly`, `${card.years}y · 1m`, `${card.years}y`], history - 4, hs), hs, 'dim', 'middle');
      cols.forEach((j, c) => { s += T(b * bw + first + (c + 0.5) * cw, top + hs - 1, fit(card.cols[j][0].split('|'), cw - 2, hs), hs, 'dim', 'middle'); });
    }
    shown.forEach((g, i) => {
      const bx = Math.floor(i / rows) * bw, y = top + hs + 2 + i % rows * rh, by = y + rh / 2 + fs * 0.36;
      s += T(bx + 3, by, label(g), fs);
      if (history) traces.add(own(priceLine(g, view, card.years)), bx + lw, y + 1, history - 5, rh - 2);
      cols.forEach((j, c) => {
        const l = g.cells[j];
        const x = bx + first + c * cw, text = l.missing ? '' : fit([C.withEstimate(l), l.lastText, l.lastText.replace('%', '')], cw - 3, fs);
        s += R(x, y + 0.5, cw - 1, rh - 1, `class="cell" fill="${C.paint(l.stale ? null : l.score)}" fill-opacity="${l.score == null ? 0.08 : (0.16 + 0.44 * Math.abs(l.score)).toFixed(2)}"`);
        if (l.missing && cw >= 13 && rh >= 9) s += T(x + cw / 2, by, '–', fs, 'dim', 'middle');
        const years = annual && text ? l.p[l.i] + (text.includes('(') ? ` (${l.est[0].p})` : '') : '';
        const sub = fit([years || (history && !c && rh >= 22 && l.unit)], cw - 3, hs);
        const space = cw - Math.max(width(text, fs), width(sub, hs));
        const spark = !history && !l.missing && rh > 17 && space > 60 && l.scale !== 'date';
        if (spark) traces.add({ ...own(l), label: l.name, est: l.est.slice(0, 1) }, x + 3, y + 2.5, space - 14, rh - 5);
        if (text) {
          const dy = sub ? Math.min(6, rh * 0.23) : 0, tx = spark ? x + cw - 5 : x + cw / 2 - 0.5, anchor = spark ? 'end' : 'middle';
          s += T(tx, by - dy, text, sub ? Math.min(fs, rh * 0.5) : fs, l.stale ? 'dim' : '', anchor, l.spec);
          if (sub) s += T(tx, by + dy, sub, hs, 'dim', anchor);
        }
      });
    });
    const at = (px, py) => {
      if (py < top + hs + 2) return null;
      const g = shown[Math.floor(px / bw) * rows + Math.floor((py - top - hs - 2) / rh)], l = g?.cells[cols[Math.floor((px % bw - first) / cw)]];
      return !g ? null : l ? { title: `${g.label.split('|')[0]}: ${l.label}`, rows: [{ state: l.state, value: C.withEstimate(l), label: l.missing ? 'no data' : [l.name, l.tag].filter(Boolean).join(' ') }, ...(l.missing ? [] : [{ state: l.state, value: l.stepText, label: `${stamp(l)} · ${l.source}` }]), ...(l.est?.[0] ? [{ state: 'off', value: `(${l.est[0].text})`, label: `${period(l.est[0].p)} ${estimate(l.est[0])}` }] : [])] }
        : { title: g.label.split('|')[0], rows: g.cells.map(c => ({ state: c.state, value: C.withEstimate(c), label: c.label })) };
    };
    return traces.finish(s, at);
  }

  /* ---------- curve: value by maturity, for one economy at four dates or for several economies ---------- */

  const DATES = [[0, 'now'], [30, '1m ago|1m'], [91, '3m ago|3m'], [365, '1y ago|1y']];
  const maturity = (card, m) => card.contract ? card.contract + m : m < 1 ? `${Math.round(m * 12)}m` : `${+m.toFixed(1)}y`;
  function curveData(card, view) {
    function read(points, days) {
      const pts = points.map(([m, spec]) => {
        const l = view.line(spec, '1d'), point = days ? past(view, spec, view.time - days * DAY) : [l.last, l.date, l.scale];
        return [m, point?.[0], l, point?.[1], point?.[2]];
      });
      if (card.contract) {
        // A contract rank from an older settlement can refer to a different delivery month.
        const latest = pts.map(p => p[3]).filter(Boolean).sort().at(-1);
        for (const p of pts) if (p[3] !== latest) p[1] = null;
      }
      return pts;
    }
    return card.curves.length === 1 ? DATES.map(([days, label]) => ({ label, pts: read(card.curves[0].points, days) })) : card.curves.map(c => ({ label: c.label, pts: read(c.points, 0) }));
  }
  function curve(card, view, w, h) {
    const n = level(w, h), one = card.curves.length === 1;
    const live = curveData(card, view).map((c, i) => ({ ...c, cls: lineClass(i), pts: c.pts.filter(p => p[1] != null) })).filter(c => c.pts.length > 1);
    if (!live.length) return { svg: n === 0 ? tile(card, w, h, null, true) : head(card, w, clamp(h / 9, 8, 12)) + T(w / 2, h / 2 + 4, 'no data', 10, 'dim', 'middle'), hover: () => ({ title: card.title, rows: [{ state: 'off', value: 'no data', label: '' }] }) };
    const now = live[0].pts, [, high, { unit, dp }] = now.at(-1), at = m => now.find(p => p[0] === m)?.[1], name = m => maturity(card, m);
    const delta = d => card.contract ? signed(d, dp) : signed(d * 100, 0) + 'bp';
    const slope = !card.contract && at(2) != null && at(10) != null ? `10y−2y ${signed((at(10) - at(2)) * 100, 0)}bp` : `${name(now.at(-1)[0])}−${name(now[0][0])} ${delta(high - now[0][1])}`;
    /* The end of each line. A past curve shows the change from that date to now. */
    const ends = live.map((c, i) => { const [, v, l] = c.pts.at(-1), move = one && i ? high - v : l.last - (l.prev ?? l.last); return { ...l, cls: c.cls, label: c.label, spec: `${l.spec}|${i}`, last: v, lastText: C.text(v, unit, dp), est: [], up: card.contract ? move : Math.round(move * 100), stepText: one && !i ? '' : delta(move), state: one && i ? C.state(Math.sign(move) * (l.rule.up || 1)) : l.state }; });
    const tip = p => ({ title: card.title, rows: ends.map(e => ({ state: e.cls, value: e.lastText, label: `${e.label.split('|')[0]} ${name(now.at(-1)[0])} ${e.stepText}` })), ...p });
    if (n === 0) {
      if (!card.contract) return mosaic(card, now.map(p => p[2]), w, h, () => tip(), { columns: w > h ? now.length : 1 });
      /* Even the first settlement has a curve across deliveries. A single
         contract may have no prior settlement to draw as a history. */
      const prices = now.map(p => p[1]), low = Math.min(...prices), span = Math.max(...prices) - low;
      const top = h > 12 ? Math.min(h * 0.4, 9) + 2 : 0, height = h - top;
      const X = i => (i + 0.5) * w / now.length, Y = v => top + 1 + (height - 2) * (span ? 1 - (v - low) / span : 0.5);
      const tiles = mosaic(card, now.map(p => ({ ...p[2], trend: false })), w, h, (l, i) => ({
        title: card.title + ', ' + name(now[i][0]), x: X(i), y: 0, h,
        rows: [{ state: live[0].cls, value: C.text(prices[i], unit, dp), label: dated(now[i][3]) }]
      }), { columns: now.length });
      if (height >= 3) tiles.svg += `<path class="trend" d="M${prices.map((v, i) => f1(X(i)) + ',' + f1(Y(v))).join(' ')}"/>`;
      return tiles;
    }
    const size = n === 1 ? clamp(Math.min(h / 5.5, w / 12), 8, 10.5) : clamp(Math.min(w / 24, h / 11), 9, 14), axes = n > 1;
    let side = '';
    if (n === 3) {                                                          // exact values beside the plot
      const cw = 52, sw = 40 + cw * live.length, x = w - sw, all = [...new Set(live.flatMap(c => c.pts.map(p => p[0])))].sort((a, b) => a - b), rh = Math.min(17, (h - 24) / (all.length + 1));
      side = `<path class="grid" d="M${x - 6},4v${h - 8}"/>` + live.map((c, i) => `<g class="${c.cls}">${R(x + 40 + i * cw + 6, 5, 3, 10, 'class="flag"')}</g>` + T(x + 40 + (i + 1) * cw - 4, 14, cut(c.label.split('|')[0], cw - 14, 11), 11, 'b', 'end')).join('') + all.map((m, r) => T(x, 14 + (r + 1) * rh, name(m), 11, 'dim') + live.map((c, i) => { const p = c.pts.find(p => p[0] === m); return p ? T(x + 40 + (i + 1) * cw - 4, 14 + (r + 1) * rh, num(p[1], dp), 11, '', 'end') : ''; }).join('')).join('');
      w -= sw + 8;
    }
    const y = size + 3.5, as = clamp(h / 14, 8, 11), ph = h - y - (axes ? as + 4 : 2), tag = tags(ends, n === 1 ? clamp(Math.min(ph / 4.7, w / 13), 7, 9) : clamp(Math.min(h / 12.5, w / 21), 8, 12.5), w, ph), pw = w - 6 - tag.w - (tag.w ? 3 : 0);
    const ms = live.flatMap(c => c.pts.map(p => p[0])), vs = live.flatMap(c => c.pts.map(p => p[1])), m0 = Math.min(...ms), m1 = Math.max(...ms), pad = (Math.max(...vs) - Math.min(...vs) || 1) * 0.06, lo = Math.min(...vs) - pad, hi = Math.max(...vs) + pad;
    const pos = m => card.contract ? m : Math.log1p(m * 3), X = m => 5 + (pos(m) - pos(m0)) / (pos(m1) - pos(m0) || 1) * (pw - 5), Y = v => y + (hi - v) / (hi - lo) * ph;
    let s = side + head(card, w, size, [`${period(now.at(-1)[2].date)} · ${slope}`, slope, period(now.at(-1)[2].date)]), over_ = '';
    if (axes) {
      const ty = ticks(lo, hi, clamp(Math.floor(ph / (as * 2.7)), 1, 8)), step = ty[1] - ty[0], d = ty.every(Number.isInteger) ? 0 : step < 0.1 || /[2]5$/.test(String(step)) ? 2 : 1;
      for (const v of ty) { const py = Y(v); s += `<path class="grid" d="M3,${f1(py)}h${f1(pw)}"/>`; over_ += T(4, py - as < y - 1 ? py + as * 0.95 : py - 1.5, num(v, d), as, 'dim halo'); }
      let free = 0;
      for (const m of [...new Set(ms)].sort((a, b) => a - b)) { const t = name(m), half = width(t, as) / 2, px = Math.max(X(m), 3 + half); if (px - half > free) { s += `<path class="grid" d="M${f1(X(m))},${f1(y)}v${f1(ph)}"/>` + T(px, h - 3, t, as, 'dim', 'middle'); free = px + half + 4; } }
    }
    const thick = clamp(Math.min(pw / 260, ph / 130) + 0.8, 1.1, 2);
    for (const c of [...live].reverse()) s += `<g class="${c.cls}"><path class="line" d="M${c.pts.map(([m, v]) => `${f1(X(m))},${f1(Y(v))}`).join(' ')}" stroke-width="${f1(thick)}"/>${axes && (c === live[0] || !one) ? c.pts.map(([m, v]) => `<circle class="dot" cx="${f1(X(m))}" cy="${f1(Y(v))}" r="${f1(thick * 1.2)}"/>`).join('') : ''}</g>`;
    s += over_ + tag.draw(3 + pw + 3, y, ph, l => Y(l.last));
    const hover = (px, py) => {
      if (px > pw + 3 || py < y || py > y + ph) return tip();
      const m = ms.reduce((a, b) => Math.abs(X(b) - px) < Math.abs(X(a) - px) ? b : a);
      return tip({ x: X(m), y, h: ph, title: `${card.title}, ${name(m)}`, rows: live.map(c => {
        const p = c.pts.find(pt => pt[0] === m);
        return { state: c.cls, value: p ? C.text(p[1], unit, dp) : '–', label: c.label.split('|')[0] + (p ? ' · ' + dated(p[3]) : '') };
      }) });
    };
    return { svg: s, hover };
  }
  /* Value of a series at an earlier moment, from the finest scale that reaches it */
  function past(view, spec, t) {
    for (const scale of ['1d', '1w', '1m']) {
      const l = view.line(spec, scale);
      if (l.missing || l.t[l.v.findIndex(v => v != null)] > t) continue;
      let i = l.t.length - 1;
      while (i >= 0 && (l.t[i] > t || l.v[i] == null)) i--;
      if (i >= 0) return [l.v[i], l.p[i], l.scale];
    }
    return null;
  }

  /* ---------- map ---------- */

  const areaValue = (card, view, code) => view.first(card.of.map(s => s.replaceAll('{}', code.toLowerCase())), code);
  function map(card, view, w, h) {
    const m = economix.shapes[card.map], [vx, vy, vw, vh] = m.views[card.view], n = level(w, h), size = n ? clamp(Math.min(h / 14, w / 18), 8, 14) : 0, top = n ? size + 4 : 0;
    const k = Math.min((w - 2) / vw, (h - top - 1) / vh), ox = (w - vw * k) / 2 - vx * k, oy = top + (h - top - vh * k) / 2 - vy * k;
    const value = code => areaValue(card, view, code);
    const all = Object.keys(m.paths).map(c => [c, value(c)]), live = all.filter(([, l]) => !l.missing), when = live.map(([, l]) => l).reduce((a, b) => !a || b.t[b.i] > a.t[a.i] ? b : a, null);
    let s = `<g transform="translate(${f1(ox)},${f1(oy)}) scale(${k.toFixed(4)})">` + all.map(([c, l]) => `<path class="land${l.missing ? ' void' : l.conflict ? ' conflict' : ''}" data-c="${c}" ${l.missing ? '' : `data-k="${esc(l.spec)}" data-v="${esc(l.lastText)}"`} d="${m.paths[c]}" ${l.missing ? '' : `fill="${C.paint(l.stale ? null : l.score)}" fill-opacity="${(0.35 + 0.6 * Math.abs(l.score ?? 0)).toFixed(2)}"`}/>`).join('') + '</g>';
    if (n) {
      s = s + R(0, 0, w, top, 'class="cover"') + head(card, w, size, when ? stamp(when) : 'no data');
      const placed = [];                                                // labels: the large areas first, and never one over another
      if (n > 1) for (const [c, l] of [...live].sort((a, b) => m.mid[b[0]][2] - m.mid[a[0]][2])) {
        const [cx, cy, big] = m.mid[c], x = cx * k + ox, y = cy * k + oy, fs = clamp(big * k / 4.5, 7, 13), t = l.lastText.replace('%', ''), place = view.place(l.geo).replace(' županija', ''), nw = width(place, fs * 0.8) / 2 + 1;
        const named = big * k > nw * 3 && fs > 11 && x > nw && x < w - nw, tw = Math.max(width(t, fs, true) / 2 + 1, named ? nw : 0), th = fs * (named ? 0.95 : 0.45);
        if (big * k < tw * 1.7 || x < tw || x > w - tw || y < top + fs * 1.25 || y > h - fs || placed.some(([px, py, pw, ph]) => Math.abs(px - x) < pw + tw && Math.abs(py - y) < ph + th)) continue;
        placed.push([x, y, tw, th]);
        if (named) s += T(x, y - fs * 0.35, place, fs * 0.8, 'halo', 'middle');
        s += `<text x="${f1(x)}" y="${f1(y + fs * (named ? 0.7 : 0.36))}" font-size="${f1(fs)}" class="halo b" text-anchor="middle" data-k="${esc(l.spec)}" data-v="${esc(l.lastText)}">${esc(t)}</text>`;
      }
    } else s += over(card, w, h);
    const best = [...live].sort((a, b) => b[1].last - a[1].last), list = [...best.slice(0, 4), ...best.slice(-4)].filter((x, i, a) => a.indexOf(x) === i);
    return { svg: s, hover: (px, py, target) => { const c = target?.dataset?.c, l = c && value(c); return l && !l.missing ? { title: view.place(l.geo), rows: [{ state: l.state, value: C.withEstimate(l), label: [l.name, l.tag].filter(Boolean).join(' ') }, { state: l.state, value: l.stepText, label: `${stamp(l)} · ${l.source}` }] } : { title: card.title, rows: list.map(([, l]) => ({ state: l.state, value: l.lastText, label: view.place(l.geo) })) }; } };
  }

  /* ---------- calendar, event plots, headlines ---------- */

  const flag = e => (e.importance >= 3 ? '▮▮▮' : e.importance === 2 ? '▮▮' : '▮');
  /* Put the most recent release and the next release at the top of their columns. */
  function chosen(view, card, per, columns = 1) {
    const list = view.events().filter(e => !card.geo || card.geo.includes(e.geo));
    const past = list.filter(e => e.past).sort((a, b) => b.t - a.t), next = list.filter(e => !e.past).sort((a, b) => a.t - b.t);
    const room = per * columns, target = columns > 1 ? Math.round(columns * 0.35) * per : Math.max(1, Math.floor(room * 0.35));
    const before = Math.min(past.length, Math.max(target, room - next.length));
    return past.slice(0, before).concat(next.slice(0, room - before));
  }
  const result = e => e.text.actual || (e.text.observed && `${e.text.observed}*`);
  function eventRows(e) {
    return [{ state: 'off', value: when(e), label: e.date_only ? 'date only' : 'Zagreb time' },
      ...['actual', 'observed', 'consensus', 'surprise', 'previous', 'revised'].filter(k => e.text[k]).map(k => ({
        state: k === 'actual' || k === 'surprise' ? e.state : 'off', value: e.text[k],
        label: k === 'observed' ? `* as of update · ${e.observation}` : [k, e.unit !== '%' && e.unit, e[k + '_source']].filter(Boolean).join(' · ')
      }))];
  }
  function calendar(card, view, w, h) {
    const n = level(w, h), size = clamp(Math.min(h / 12, w / 26), 8, 13);
    const tip = e => e ? { title: `${view.place(e.geo)}: ${e.name}`, rows: eventRows(e) } : { title: card.title, rows: [] };
    if (n === 0) {
      const E = chosen(view, card, 60);
      return mosaic(card, E.map(e => ({ ...e.spec && view.line(e.spec), spec: e.id + e.time, lastText: result(e), score: e.past ? { good: 1, bad: -1, flat: 0 }[e.state] ?? null : 0, stale: e.past && e.state === 'off' })), w, h, (_, i) => tip(E[i]), { down: true });
    }
    const top = size + 4, rh = clamp(size * 1.2, 9.5, 16), fs = rh * 0.76, per = Math.max(1, Math.floor((h - top) / rh)), most = Math.max(1, Math.floor(w / 400));
    const traces = insets(), E = chosen(view, card, per, most), cols = clamp(Math.ceil(E.length / per), 1, most), cw = w / cols;
    let s = head(card, w, size, w > 170 ? ['actual / *as of update · consensus · previous', 'actual · poll · prior'] : ''), day = '';
    /* Numbers of an event: actual, consensus, previous. A column without values takes no room. */
    const nums = cw > 210 ? 3 : cw > 150 ? 2 : 1, guess = e => [e.text.consensus && `(${e.text.consensus})`, '', 'poll'], real = e => [result(e), e.text.actual ? 'v b' : 'b', 'value'];
    const cells = e => [...(nums === 3 ? [real(e), guess(e)] : [e.past ? real(e) : guess(e)]), [e.text.previous, 'dim', 'previous']].slice(0, nums);
    const wide = Array.from({ length: nums }, (_, c) => Math.max(0, ...E.map(e => width(cells(e)[c][0], fs, true)))).map(x => x && x + 6), all = wide.reduce((a, b) => a + b, 0);
    const place = i => [Math.floor(i / per) * cw, top + i % per * rh];
    E.forEach((e, i) => {
      const [x, y] = place(i), by = y + rh * 0.5 + fs * 0.36, t = local(e.t), d = `${t.weekday} ${t.day} ${t.month}`, dw = width('Wed 28 Dec ', fs), tw = width('00:00 ', fs), gw = width('WW ', fs, true);
      if (!e.past && (i === 0 || E[i - 1].past)) s += `<path class="now" d="M${f1(x + 2)},${f1(y)}h${f1(cw - 6)}"/>`;
      if (e.past && e.state !== 'off') s += R(x + 2, y + 0.5, cw - 5, rh - 1, `class="wash" fill="${C.paint({ good: 1, bad: -1, flat: 0 }[e.state])}"`);
      let cx = x + 3;
      if (cw > 230) { if (d !== day || i % per === 0 || E[i - 1]?.past !== e.past) s += T(cx, by, d, fs, 'b'); day = d; cx += dw; }
      else if (cw > 110) { s += T(cx, by, `${t.day} ${t.month}`, fs, 'b'); cx += width('28 May ', fs, true); }
      if (cw > 130) { s += T(cx, by, e.date_only ? '–' : `${t.hour}:${t.minute}`, fs, 'dim'); cx += tw; }
      s += T(cx, by, e.geo, fs, 'b'); cx += gw;
      const r = x + cw - 5;
      const l = cw >= 320 && e.spec && view.line(e.spec), room = r - all - cx - 70;
      const spark = l && !l.missing && room >= 45 ? Math.min(cw * 0.2, room, 150) : 0;
      s += T(cx, by, cut(e.name, r - all - spark - cx - 4, fs), fs, e.importance >= 3 ? 'b' : e.importance === 1 ? 'dim' : '');
      if (spark) traces.add(lead(l), r - all - spark, y + 1.5, spark - 4, rh - 3);
      cells(e).forEach(([v, cls, field], c) => {
        const x = r - wide.slice(c + 1).reduce((a, b) => a + b, 0);
        s += `<g class="${e.state}">${T(x, by, v, fs, cls, 'end', e.id + e.time + field)}</g>`;
      });
    });
    return traces.finish(s, (px, py) => py < top ? null : tip(E[Math.floor(px / cw) * per + Math.floor((py - top) / rh)]));
  }
  /* The colour of an economy in the plots of events: the same as in the plots of the main economies */
  const lead = l => ({ ...l, cls: { us: 's1', ea: 's2', eu: 's2', gb: 's3', jp: 's4' }[l.geo] ?? 'text' });
  /* Small plots of the coming releases, or of the latest ones (released): each event with the history of its series */
  function releases(card, view) {
    const seen = new Set(), pool = view.events().filter(e => e.spec && view.has(e.series) && e.past === !!card.released);
    return pool.sort((a, b) => card.released ? b.t - a.t : a.t - b.t).filter(e => !seen.has(e.id) && seen.add(e.id));
  }
  function events(card, view, w, h) {
    const n = level(w, h), size = clamp(Math.min(h / 12, w / 26), 8, 13), top = n ? size + 4 : 0;
    const E = releases(card, view);
    const show = e => view.line(e.spec), empty = { title: card.title, rows: [{ state: 'off', value: 'no data', label: '' }] };
    if (!E.length) return { svg: head(card, w, clamp(h / 9, 7, 12), '') + (n ? T(w / 2, h / 2 + 4, 'no data', 10, 'dim', 'middle') : ''), hover: () => empty };
    const tip = e => { const l = show(e); return { title: `${view.place(e.geo)}: ${e.name}`, rows: [...eventRows(e), ...(l.missing ? [] : [{ state: l.state, value: C.withEstimate(l), label: `${l.name} ${stamp(l)}` }])] }; };
    if (n === 0) return mosaic(card, E.slice(0, 40).map(show), w, h, (_, i) => tip(E[i]), { down: true });
    const H = h - top - 1, want = Math.max(1, Math.min(E.length, Math.floor(w * H / 11000) || 1));
    let cols = Math.max(1, Math.min(want, Math.round(Math.sqrt(want * w / H / 1.6)))), rows = Math.max(1, Math.floor(want / cols));
    const cw = w / cols, ch = H / rows, fs = clamp(Math.min(ch / 7.5, cw / 17), 7.5, 12), list = E.slice(0, cols * rows), traces = insets();
    let s = head(card, w, size, w > 190 ? `${list.length} of ${E.length}` : '');
    list.forEach((e, i) => {
      const x = Math.floor(i / rows) * cw, y = top + i % rows * ch, l = show(e), t = local(e.t), iw = cw - 6;
      const right = [result(e), e.text.consensus && `(${e.text.consensus})`].filter(Boolean).join(' ') || (l.missing || e.past ? '' : C.withEstimate(l)), rw = width(right, fs, true);
      s += `<path class="grid" d="M${f1(x)},${f1(y)}h${f1(cw)}M${f1(x)},${f1(y)}v${f1(ch)}"/>` + T(x + 3, y + fs, cut(`${e.geo} ${e.name}`, iw, fs), fs, 'b');
      s += T(x + 3, y + fs * 2.1, fit([when(e), `${t.day} ${t.month}`], iw - rw - 4, fs * 0.9), fs * 0.9, 'dim') + `<g class="${e.past ? e.state : l.state}">${T(x + cw - 4, y + fs * 2.1, right, fs, 'v b', 'end', e.id + e.time)}</g>`;
      if (!l.missing) traces.add(lead(l), x + 3, y + fs * 2.4, iw, ch - fs * 2.4 - 3, { axes: ch > 84 && cw > 130 ? 1 : 0, bars: /chg|diff/.test(l.show) });
    });
    const at = (px, py) => {
      const row = Math.floor((py - top) / ch), e = list[Math.floor(px / cw) * rows + row];
      return row >= 0 && row < rows && e ? tip(e) : null;
    };
    return traces.finish(s, at);
  }
  function news(card, view, w, h) {
    const n = level(w, h), size = clamp(Math.min(h / 12, w / 26), 8, 13), top = size + 4, rh = clamp(size * 1.22, 10, 16), fs = rh * 0.76, N = view.news();
    const tip = x => x ? { title: x.title, rows: [{ state: 'off', value: x.source, label: `${local(Date.parse(x.time)).day} ${local(Date.parse(x.time)).month} ${local(Date.parse(x.time)).hour}:${local(Date.parse(x.time)).minute}` }] } : { title: card.title, rows: [] };
    if (n === 0) return { svg: tile(card, w, h, null, false), hover: () => tip(N[0]) };
    const cols = Math.max(1, Math.floor(w / 420)), cw = w / cols, per = Math.floor((h - top) / rh);
    let s = head(card, w, size, w > 200 ? 'official headlines' : '');
    N.slice(0, per * cols).forEach((x, i) => {
      const cx = Math.floor(i / per) * cw + 3, by = top + i % per * rh + rh / 2 + fs * 0.36, t = local(Date.parse(x.time)), d = cw > 170 ? `${t.day} ${t.month} ` : '';
      const src = cut(x.source, (cw - width(d, fs)) * 0.5 - 4, fs) + ' ';
      s += T(cx, by, d, fs, 'dim') + `<g class="flat">${T(cx + width(d, fs), by, src, fs, 'v b')}</g>` + T(cx + width(d, fs) + width(src, fs, true) + 1, by, cut(x.title, cw - 8 - width(d, fs) - width(src, fs, true), fs), fs);
    });
    return { svg: s, hover: (px, py) => tip(N[Math.floor(px / cw) * per + Math.floor((py - top) / rh)]) };
  }

  /* ---------- place in the own range ---------- */

  function range(card, view, w, h) {
    const L = resolve(card, view), n = level(w, h), size = clamp(Math.min(h / 9, w / 16), 8, 13), top = size + 4, rh = (h - top - 1) / L.length;
    const all = { title: card.title, rows: L.map(l => ({ state: l.state, value: l.missing ? 'no data' : l.lastText, label: l.label })) };
    if (n === 0) return mosaic(card, L, w, h, () => all);
    const main = L.find(l => !l.missing), fs = clamp(rh * 0.72, 7, 12);
    let s = head(card, w, size, main ? stamp(main) : 'no data');
    if (rh < 8) return mosaic(card, L, w, h, () => all, { top, heading: s });
    const lw = Math.min(Math.max(...L.map(l => width(l.label, fs))), w * 0.42) + 6, vw = Math.max(...L.map(l => width(l.missing ? '–' : l.lastText, fs, true))) + 5, bw = w - lw - vw - 4, positions = [];
    L.forEach((l, i) => {
      const y = top + i * rh, by = y + rh / 2 + fs * 0.36, known = l.missing ? [] : l.v.filter(v => v != null), lo = Math.min(...known), hi = Math.max(...known), X = v => lw + (hi > lo ? (v - lo) / (hi - lo) : 0.5) * bw;
      s += T(3, by, cut(l.label, lw - 5, fs), fs) + `<g class="${l.state}"><text x="${f1(w - 3)}" y="${f1(by)}" font-size="${f1(fs)}" class="v b" text-anchor="end" data-k="${esc(l.spec)}">${esc(l.missing ? '–' : l.lastText)}</text>`;
      positions.push(bw > 14 && known.length ? { X, y, lo, hi } : null);
      if (bw > 14 && known.length) s += R(lw, y + rh / 2 - 1, bw, 2, 'class="track"') + known.map(v => `M${f1(X(v))},${f1(y + rh * 0.28)}v${f1(rh * 0.44)}`).join('').replace(/^(.*)$/, '<path class="hair" d="$1"/>') + R(X(l.last) - 1.5, y + rh * 0.14, 3, rh * 0.72, 'class="flag"');
      s += '</g>';
    });
    const hover = (px, py) => {
      const i = Math.floor((py - top) / rh), l = L[i], pos = positions[i];
      if (!pos || px < lw || px > lw + bw) return all;
      const { X, y, lo, hi } = pos;
      const k = l.v.reduce((a, v, j) => v != null && Math.abs(X(v) - px) <= Math.abs(X(l.v[a]) - px) ? j : a, l.i);
      return { title: l.name + ' · ' + dated(l.p[k]), x: X(l.v[k]), y, h: rh, rows: [
        { state: l.state, value: C.text(l.v[k], l.unit, l.dp), label: [l.label, unit(l), l.source].filter(Boolean).join(' · ') },
        { state: 'off', value: `${num(lo, l.dp)} … ${num(hi, l.dp)}`, label: 'range of the plot window' }
      ] };
    };
    return { svg: s, hover };
  }

  /* The source register uses the same rows, series choices and calendar order as the plots, independent of zoom. */
  function references(card, view) {
    const name = l => l.label.split('|')[0];
    const row = (l, label = name(l)) => ({ label, ...view.describe(l) });
    if (card.lines) {
      const lines = card.form === 'line' ? view.group(card.lines, card) : resolve(card, view);
      return lines.flatMap(l => {
        if (card.form !== 'quotes' || l.missing) return [row(l)];
        const [recent, long] = view.horizons(l);
        return [row(l), row(recent, name(l) + ' · 1y'), row(long, name(l) + ' · 8y')];
      });
    }
    if (card.rows) return tableRows(card, view).flatMap(g => {
      const title = g.label.split('|')[0] + ' · ', cells = g.cells.map(l => row(l, title + name(l)));
      if (card.years) cells.unshift(row(priceLine(g, view, card.years), title + card.years + 'y price'));
      return cells;
    });
    if (card.curves) return curveData(card, view).flatMap(c => c.pts.map(([m, v, l, period, scale]) => ({
      ...row(l, name(c) + ' · ' + maturity(card, m)), period, scale, value: v == null ? null : C.text(v, l.unit, l.dp), estimates: []
    })));
    if (card.map) return Object.keys(economix.shapes[card.map].paths).map(code => row(areaValue(card, view, code), view.place(code)));
    if (card.form === 'news') return view.news().map(item => ({ label: item.title, item }));
    const list = card.form === 'events' ? releases(card, view) : chosen(view, card, Infinity);
    return list.map(item => ({ ...item.spec && view.describe(view.line(item.spec)), label: item.geo + ' · ' + item.name, item }));
  }

  return { line: lineCard, quotes, table, curve, map, calendar, events, news, range, references };
})();
