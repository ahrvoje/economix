'use strict';
/* The status bar, and the only table of shortcuts. Keys and clickable elements both come from this table. */
economix.bar = (() => {
  const W = economix.wall, C = economix.controller, bar = document.getElementById('bar');
  const search = document.getElementById('search'), results = document.getElementById('results');
  const SHORTCUTS = [
    ...economix.contexts.map(c => ({ key: c.key, label: c.name, on: () => W.state.context === c, run: c.groups && (() => W.context(c)) })),
    { key: 'Esc', code: 'Escape', label: 'reset zoom', editing: true, on: () => W.state.zoomed, run: () => {
      if (document.activeElement !== search) return W.reset();
      search.value = ''; search.blur();
    } },
    { key: 'Ctrl+F', code: 'f', ctrl: true, label: 'search', editing: true, run: () => { search.focus(); search.select(); } },
    { key: 'PgUp', code: 'PageUp', label: 'zoom in', run: () => W.zoom(1.5) },
    { key: 'PgDn', code: 'PageDown', label: 'zoom out', run: () => W.zoom(1 / 1.5) },
    ...[false, true].flatMap(ctrl => [['←', 'Left', -1, 0], ['↑', 'Up', 0, -1], ['↓', 'Down', 0, 1], ['→', 'Right', 1, 0]].map(([arrow, dir, x, y]) => {
      const step = ctrl ? 0.75 : 0.15;
      return { key: (ctrl ? 'Ctrl+' : '') + arrow, code: 'Arrow' + dir, ctrl, label: (ctrl ? 'jump ' : 'pan ') + dir.toLowerCase(), run: () => W.pan(x * step, y * step) };
    })),
  ];
  const make = (tag, props = {}, ...parts) => { const el = Object.assign(document.createElement(tag), props); el.append(...parts); return el; };

  const style = getComputedStyle(document.documentElement);
  const icon = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="${style.getPropertyValue('--back')}"/><text x="1" y="25" font-family="Arial,sans-serif" font-weight="900" font-size="25" textLength="30" lengthAdjust="spacingAndGlyphs" fill="${style.getPropertyValue('--flat')}">2%</text></svg>`;
  document.querySelector('link[rel=icon]').href = 'data:image/svg+xml,' + encodeURIComponent(icon);
  for (const [id, [title, short]] of Object.entries(economix.domains)) {
    const key = make('span', { title }, make('span', {}, title), make('abbr', {}, short));
    key.dataset.domain = id;
    document.getElementById('legend').append(key);
  }

  for (const s of SHORTCUTS) {
    s.el = make('button', { type: 'button', tabIndex: -1, onclick: () => s.run?.(), disabled: !s.run, title: s.label }, make('kbd', {}, s.key));
    if (s.editing) s.el.onmousedown = e => e.preventDefault();
    if (s.on) s.el.append(make('span', {}, s.label));
  }
  document.addEventListener('keydown', e => {
    if (e.altKey || e.metaKey || e.isComposing || e.target.closest?.('dialog')) return;
    const key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    const s = SHORTCUTS.find(s => !!s.ctrl === e.ctrlKey && (s.code ?? s.key) === key);
    if (!s?.run || !s.editing && e.target.closest?.('input,select')) return;
    e.preventDefault();
    if (key === 'Escape' && e.target !== search) e.target.blur?.();
    s.run();
  });

  /* Match titles first, then names inside charts and tables. Allow one typo in a long word. */
  const clean = s => s.normalize('NFD').toLowerCase().replace(/\p{M}/gu, '').replace(/[^\p{L}\d]+/gu, ' ').trim();
  const index = economix.cards.map(card => {
    const title = clean(card.title + ' ' + card.short);
    const entries = [card.lines, card.rows, card.cols].flatMap(a => a?.map(row => row[0]) ?? []);
    if (card.curves) entries.push(...card.curves.map(c => c.label));
    return { card, title, words: (title + ' ' + clean(entries.join(' '))).split(' ') };
  });
  function near(a, b) {
    if (a.length < 4 || Math.abs(a.length - b.length) > 1) return false;
    let i = 0;
    while (i < a.length && a[i] === b[i]) i++;
    if (a.length !== b.length) return a.slice(i + (a.length > b.length)) === b.slice(i + (b.length > a.length));
    return a.slice(i + 1) === b.slice(i + 1) || a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2);
  }
  let active;
  function mark(i) {
    active?.setAttribute('aria-selected', 'false');
    active = results.children[i];
    if (!active) return search.removeAttribute('aria-activedescendant');
    active.setAttribute('aria-selected', 'true');
    search.setAttribute('aria-activedescendant', active.id);
    active.scrollIntoView({ block: 'nearest' });
  }
  function display(show) {
    results.hidden = !show;
    search.setAttribute('aria-expanded', String(show));
    mark(show ? 0 : -1);
  }
  search.oninput = search.onfocus = () => {
    const q = clean(search.value), terms = q.split(' ');
    results.replaceChildren();
    if (!q) return display(false);
    const matches = index.map(({ card, title, words }) => {
      const score = title.includes(q) ? 0 : terms.reduce((n, t) => n + (title.includes(t) ? 1 :
        words.some(w => w.includes(t)) ? 2 : words.some(w => near(t, w)) ? 3 : Infinity), 0);
      return { card, score };
    }).filter(m => isFinite(m.score)).sort((a, b) => a.score - b.score);
    for (const { card } of matches) {
      const item = make('div', { id: 'hit-' + card.id, role: 'option', onclick: () => { search.blur(); W.locate(card); } }, card.title);
      results.append(item);
    }
    if (!matches.length) results.textContent = 'No matches';
    display(true);
  };
  results.onmousedown = e => e.preventDefault();
  search.onblur = () => display(false);
  search.onkeydown = e => {
    if (!active || e.isComposing) return;
    if (e.key === 'Enter') active.click();
    else if (['ArrowDown', 'ArrowUp'].includes(e.key)) {
      const n = results.children.length;
      mark(([...results.children].indexOf(active) + (e.key === 'ArrowDown' ? 1 : -1) + n) % n);
    } else return;
    e.preventDefault();
  };

  /* ---------- dates: one control for the wall and for the selected card ---------- */

  const F = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Zagreb', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
  const time = name => Date.parse(name.replace(/T(\d\d)(\d\d)(\d\d)Z/, 'T$1:$2:$3Z'));
  const when = name => F.format(time(name));                             // 2026-12-28 07:05 in Zagreb
  const day = name => when(name).slice(0, 10);
  const label = make('span', { className: 'what' }), pick = make('input', { type: 'date' }), part = make('select'), back = make('button', { type: 'button', className: 'back' }), fresh = make('button', { type: 'button', className: 'fresh' }, 'latest'), feeds = make('span', { className: 'feeds' });
  let problem = '';
  const go = name => W.date(name === W.latest() && !W.state.selected ? null : name).then(() => say(''), e => say(e.message));
  pick.onchange = () => { const all = C.names(), d = pick.value; if (d) go(all.findLast(n => day(n) <= d) ?? all[0]); };
  pick.onblur = () => refresh();
  part.onchange = () => go(part.value);
  back.onclick = () => W.date(null);
  fresh.onclick = () => W.newest();
  bar.append(make('span', { className: 'copy' }, 'Copyright Hrvoje Abraham, ahrvoje@gmail.com'), make('nav', {}, ...SHORTCUTS.map(s => s.el)), feeds, make('span', { className: 'dates' }, label, pick, part, back, fresh));

  function say(text) { problem = text; refresh(); }
  function refresh() {
    for (const s of SHORTCUTS) s.el.classList.toggle('on', !!s.on?.());
    const all = C.names(), name = W.dated(), chosen = W.state.selected, old = W.state.date || W.state.own.size;
    label.title = label.textContent = chosen ? chosen.card.title : 'wall';
    pick.disabled = part.disabled = !name;
    if (name) {
      pick.min = day(all[0]); pick.max = day(all.at(-1));
      if (document.activeElement !== pick) pick.value = day(name);              // never while the reader types
      const updates = all.filter(n => day(n) === day(name)), times = updates.map(when);
      part.replaceChildren(...updates.map((n, i) => {
        const repeated = times.indexOf(times[i]) !== times.lastIndexOf(times[i]);
        const seconds = repeated ? ':' + n.slice(-3, -1) : '';
        return make('option', { value: n, selected: n === name }, times[i].slice(day(n) === pick.value ? 11 : 5) + seconds);
      }));
    }
    back.hidden = !(chosen && W.state.own.has(chosen.card.id));
    back.textContent = 'as wall';
    fresh.disabled = !old;
    fresh.classList.toggle('new', [W.state.date, ...W.state.own.values()].some(n => n && n !== all.at(-1)));
    const S = W.sources(), bad = S.filter(s => s.failed || s.error), age = W.latest() && (Date.now() - time(W.latest())) / 36e5;
    feeds.className = 'feeds ' + (problem || !S.length ? 'bad' : age > 80 ? 'bad' : age > 30 || bad.length ? 'flat' : 'good');
    feeds.textContent = problem || (S.length ? `${S.length - bad.length}/${S.length} sources · ${when(W.latest())}${age > 30 ? ` · ${Math.floor(age / 24)} days old` : ''}` : 'no data');
    feeds.title = bad.map(s => `${s.name ?? s.id}: ${s.ok} ok, ${s.failed} failed. ${s.error ?? ''}`).join('\n');
  }
  W.onChange(refresh);
  return { when, say, SHORTCUTS };
})();
