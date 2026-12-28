'use strict';
/* The status bar, and the only table of shortcuts. Keys and clickable elements both come from this table. */
economix.bar = (() => {
  const W = economix.wall, C = economix.controller, bar = document.getElementById('bar');
  const SHORTCUTS = [
    ...economix.contexts.map(c => ({ key: c.key, label: c.name, on: () => W.state.context === c, run: c.groups && (() => W.context(c)) })),
    { key: 'Esc', label: 'reset zoom', on: () => W.state.zoomed, run: () => W.reset() },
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
    s.el = make('button', { type: 'button', tabIndex: -1, onclick: () => s.run?.(), disabled: !s.run, title: s.label }, make('kbd', {}, s.key), make('span', {}, s.label));
  }
  document.addEventListener('keydown', e => {
    if (e.ctrlKey || e.altKey || e.metaKey || e.target.closest?.('dialog')) return;
    if (e.target.closest?.('input,select')) { if (e.key !== 'Escape') return; e.target.blur(); }
    const s = SHORTCUTS.find(s => s.key === (e.key === 'Escape' ? 'Esc' : e.key.toLowerCase()));
    if (s?.run) { e.preventDefault(); s.run(); }
  });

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
    for (const s of SHORTCUTS) s.el.classList.toggle('on', s.on());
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
