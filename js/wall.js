'use strict';
/* The wall: places the cards, draws each one at its real pixel size, and handles zoom, pan, touch, dates, tooltip and blink. */
economix.wall = (() => {
  const C = economix.controller, { clamp } = economix.tools, NS = 'http://www.w3.org/2000/svg', PHONE = 700;
  const root = document.getElementById('wall'), stage = document.getElementById('stage'), tip = document.getElementById('tip'), cross = document.getElementById('cross');
  /* date: name of the snapshot on the wall, null = latest. own: the same for single cards. */
  const state = { context: economix.contexts[0], date: null, own: new Map(), selected: null, zoomed: false };
  const cards = economix.cards.map(card => {
    const el = stage.appendChild(document.createElement('section'));
    el.dataset.id = card.id;
    return { card, el, key: '', svg: '', hover: null, changed: new Set() };
  });
  const frames = [...Map.groupBy(cards, c => c.card.domain)].filter(([id]) => id).map(([id, members]) => {
    const el = stage.appendChild(document.createElement('div'));
    el.className = 'frame';
    el.dataset.domain = id;
    return { el, members };
  });
  let W = 0, H = 0, rects = new Map(), now = { z: 1, x: 0, y: 0 }, drawn = { ...now }, latest, onChange = () => {};
  const loaded = new Map();                                             // snapshot name -> view

  /* ---------- draw ---------- */

  /* A context gives each group a share of the wall. The cards of the group divide this share by their size. */
  function weights() {
    const { groups, cards: own } = state.context, size = c => c.size * (own[c.id] ?? 1), sum = {};
    for (const c of economix.cards) sum[c.group] = (sum[c.group] ?? 0) + size(c);
    return economix.cards.map(c => ({ ...c, weight: (groups[c.group] ?? 1) * size(c) / sum[c.group] }));
  }
  function arrange() {
    W = root.clientWidth; H = root.clientHeight;
    rects = economix.layout(weights(), W, H, W < PHONE ? 1.15 : 1.6);
    for (const f of frames) {
      const r = f.members.map(c => rects.get(c.card.id));
      f.left = Math.min(...r.map(q => q.x)); f.right = Math.max(...r.map(q => q.x + q.w));
      f.top = Math.min(...r.map(q => q.y)); f.bottom = Math.max(...r.map(q => q.y + q.h));
    }
  }
  const nameOf = c => state.own.get(c.card.id) ?? state.date ?? latest;

  function draw(blink = false) {
    if (!loaded.size) return;
    const { z, x, y } = drawn = { ...now };
    stage.style.transform = '';
    for (const f of frames) {
      const l = Math.round(f.left * z + x), t = Math.round(f.top * z + y);
      Object.assign(f.el.style, { left: l + 'px', top: t + 'px', width: Math.round(f.right * z + x) - l + 'px', height: Math.round(f.bottom * z + y) - t + 'px' });
    }
    for (const c of cards) {
      const r = rects.get(c.card.id), l = Math.round(r.x * z + x), t = Math.round(r.y * z + y), w = Math.round((r.x + r.w) * z + x) - l, h = Math.round((r.y + r.h) * z + y) - t;
      c.el.hidden = l >= W || t >= H || l + w <= 0 || t + h <= 0;
      if (c.el.hidden) continue;
      Object.assign(c.el.style, { left: l + 'px', top: t + 'px', width: w + 'px', height: h + 'px' });
      const name = nameOf(c), view = loaded.get(name), key = [w, h, name, view.clock()].join();
      c.el.className = [name !== C.names().at(-1) && 'past', state.selected === c && 'chosen'].filter(Boolean).join(' ');
      if (key !== c.key) paint(c, view, w - 1, h - 1, blink && c.key.split(',').slice(0, 2).join() === key.split(',').slice(0, 2).join());
      c.key = key;
    }
    flash();
    onChange();
  }

  function paint(c, view, w, h, blink) {
    let out;
    try { out = economix.forms[c.card.form](c.card, view, w, h); }
    catch (e) { console.error(c.card.id, e); out = { svg: '<text x="4" y="12" font-size="10" class="dim">error</text>', hover: () => ({ title: c.card.title, rows: [{ state: 'bad', value: 'error', label: String(e.message) }] }) }; }
    c.hover = out.hover;
    if (out.svg === c.svg && blink) return;                             // same data: the card stays untouched
    const old = blink ? values(c.el) : null;
    c.svg = out.svg;
    c.el.innerHTML = `<svg xmlns="${NS}" width="${w}" height="${h}">${out.svg}</svg>`;
    if (old) for (const [k, v] of values(c.el)) if (old.has(k) && old.get(k) !== v) c.changed.add(k);
  }

  /* ---------- blink of changed values ---------- */

  const values = el => new Map([...el.querySelectorAll('[data-k]')].map(e => [e.dataset.k, e.dataset.v ?? e.textContent]));
  function flash() {
    if (document.hidden) return;                                        // it waits until the reader returns
    for (const c of cards) {
      if (c.changed.size) for (const e of c.el.querySelectorAll('[data-k]')) if (c.changed.has(e.dataset.k)) {
        if (e.tagName === 'text') {
          if (!e.textContent) continue;
          const b = e.getBBox(), r = document.createElementNS(NS, 'rect');
          for (const [k, v] of Object.entries({ x: b.x - 1, y: b.y, width: b.width + 2, height: b.height, class: 'flash' })) r.setAttribute(k, v);
          e.before(r);
          r.animate([{ opacity: 1 }, { opacity: 1, offset: 0.6 }, { opacity: 0 }], 1100).onfinish = () => r.remove();
          e.animate([{ fill: 'var(--back)' }, { fill: 'var(--back)', offset: 0.6 }, {}], 1100);
        } else e.animate([{ filter: 'brightness(2.4)' }, { filter: 'brightness(2.4)', offset: 0.6 }, { filter: 'none' }], 1100);
      }
      c.changed.clear();
    }
  }
  document.addEventListener('visibilitychange', flash);

  /* ---------- zoom and pan, like a map ---------- */

  let timer;
  function move(z, x, y) {
    now = { z, x: clamp(x, W - W * z, 0), y: clamp(y, H - H * z, 0) };
    state.zoomed = z > 1;
    const k = z / drawn.z;
    stage.style.transform = `translate(${now.x - drawn.x * k}px,${now.y - drawn.y * k}px) scale(${k})`;
    hide();
    clearTimeout(timer);
    timer = setTimeout(draw, 90);
  }
  /* The card at this point can grow until it fills the wall. A map can grow more, because it has its own small parts. */
  function most(px, py) {
    const u = (px - now.x) / now.z, v = (py - now.y) / now.z, c = cards.find(({ card }) => { const r = rects.get(card.id); return u >= r.x && u < r.x + r.w && v >= r.y && v < r.y + r.h; }), r = rects.get(c?.card.id);
    return r ? Math.max(1, Math.min(W / r.w, H / r.h) * (c.card.form === 'map' ? 6 : 1)) : now.z;
  }
  function zoom(px, py, factor) {                                       // the point below the pointer stays in place
    const z = factor > 1 ? Math.max(now.z, Math.min(now.z * factor, most(px, py))) : Math.max(1, now.z * factor), k = z / now.z;
    move(z, px - (px - now.x) * k, py - (py - now.y) * k);
  }
  const at = e => { const b = root.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  root.addEventListener('wheel', e => { e.preventDefault(); zoom(...at(e), Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : e.ctrlKey ? 0.01 : 0.0016))); }, { passive: false });

  const fingers = new Map();
  const mid = a => a.length > 1 ? [(a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2] : a[0];
  let start = null, moved = false;
  root.addEventListener('pointerdown', e => {
    fingers.set(e.pointerId, at(e));
    if (fingers.size === 1) moved = false;
    start = { ...now, points: [...fingers.values()].map(p => [...p]), most: Math.max(now.z, most(...mid([...fingers.values()]))) };
  });
  root.addEventListener('pointermove', e => {
    const p = at(e);
    if (!fingers.has(e.pointerId)) return void hover(e, ...p);
    fingers.set(e.pointerId, p);
    const q = [...fingers.values()], s = start.points;
    const [ax, ay] = mid(s), [bx, by] = mid(q), apart = a => Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]);
    if (!moved && q.length === 1 && Math.hypot(bx - ax, by - ay) < 5) return;
    if (!moved) { moved = true; root.setPointerCapture(e.pointerId); }
    const z = q.length > 1 ? clamp(start.z * apart(q) / Math.max(1, apart(s)), 1, start.most) : start.z, k = z / start.z;
    if (z > 1 || now.z > 1) move(z, bx - (ax - start.x) * k, by - (ay - start.y) * k);
  });
  for (const type of ['pointerup', 'pointercancel']) root.addEventListener(type, e => {
    if (type === 'pointerup' && !moved && fingers.size === 1) { const c = find(e.target); select(c && c !== state.selected ? c : null); hover(e, ...at(e)); }
    fingers.delete(e.pointerId);
    start = { ...now, points: [...fingers.values()].map(p => [...p]), most: now.z };
  });
  root.addEventListener('pointerleave', () => hide());

  /* ---------- tooltip ---------- */

  const find = target => { const el = target.closest?.('section'); return cards.find(c => c.el === el); };
  const hide = () => { tip.hidden = cross.hidden = true; };
  function hover(e, px, py) {
    const c = find(e.target), l = c && parseFloat(c.el.style.left), t = c && parseFloat(c.el.style.top), info = c?.hover?.(px - l, py - t, e.target);
    if (!info) return hide();
    const part = (tag, cls, text) => { const n = document.createElement(tag); n.className = cls; n.textContent = text; return n; };
    const own = nameOf(c);
    tip.replaceChildren(part('b', '', info.title), ...info.rows.slice(0, 32).map(r => { const row = part('div', r.state, ''); row.append(part('span', 'v', r.value), part('span', 'l', r.label)); return row; }),
      ...(!own || own === C.names().at(-1) ? [] : [part('i', '', 'as known on ' + economix.bar.when(own))]));
    tip.hidden = false;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = clamp(px + 14 + w > W ? px - w - 12 : px + 14, 0, Math.max(0, W - w)) + 'px';
    tip.style.top = clamp(py + 14 + h > H ? py - h - 10 : py + 14, 0, Math.max(0, H - h)) + 'px';
    cross.hidden = info.x == null;
    if (info.x != null) Object.assign(cross.style, { left: l + info.x + 'px', top: t + info.y + 'px', height: info.h + 'px' });
  }

  /* ---------- actions ---------- */

  /* Change the date only after its snapshot loads. A later selection for the same card wins. */
  const pending = new Map();
  function show(blink) {
    const need = new Set([latest, state.date ?? latest, ...state.own.values()]);
    for (const name of loaded.keys()) if (!need.has(name)) loaded.delete(name);
    C.keep(need);
    draw(blink);
  }
  function select(c) { state.selected = c; for (const o of cards) o.el.classList.toggle('chosen', o === c); onChange(); }
  function reset() { move(1, 0, 0); clearTimeout(timer); select(null); draw(); }
  function context(c) { state.context = c; arrange(); draw(); }
  /* Date of the selected card, or of the wall. null: as the wall, or the latest update. */
  async function date(name) {
    const id = state.selected?.card.id;
    pending.delete(id);
    if (name && !loaded.has(name)) {
      const request = C.open(name);
      pending.set(id, request);
      try {
        const view = await request;
        if (pending.get(id) !== request) return;
        loaded.set(name, view);
      } catch (e) {
        if (pending.get(id) === request) throw e;
        return;
      } finally {
        if (pending.get(id) === request) pending.delete(id);
      }
    }
    if (id) name ? state.own.set(id, name) : state.own.delete(id);
    else state.date = name;
    return show();
  }
  function newest() { pending.clear(); state.date = null; state.own.clear(); show(); }
  /* A new list of snapshots is known */
  async function update() {
    const last = C.names().at(-1), first = !loaded.size;
    if (last === latest && !first) { if (!document.hidden) draw(true); return; }
    let name = last, view, error;
    try { view = await C.open(name); }
    catch (e) {
      if (!first) { draw(); throw e; }
      error = e;
      name = C.names().at(-2);
      view = await C.open(name);
    }
    if (last !== C.names().at(-1)) return;
    loaded.set(name, view);
    latest = name;
    if (first) arrange();
    show(!first);
    if (error) throw error;
  }
  let resizing;
  new ResizeObserver(() => { clearTimeout(resizing); resizing = setTimeout(() => { if (!loaded.size || root.clientWidth === W && root.clientHeight === H) return; const { z, x, y } = now, k = [root.clientWidth / W, root.clientHeight / H]; arrange(); now = { z, x: x * k[0], y: y * k[1] }; draw(); }, 60); }).observe(root);

  return { state, reset, context, date, newest, update, view: card => loaded.get(nameOf({ card })), dated: () => nameOf(state.selected ?? { card: {} }), latest: () => latest, sources: () => loaded.get(latest)?.sources() ?? [], onChange: f => { onChange = f; } };
})();
