'use strict';
/* The wall: places the cards, draws each one at its real pixel size, and handles zoom, pan, touch, dates, tooltip and blink. */
economix.wall = (() => {
  const C = economix.controller, { clamp } = economix.tools, NS = 'http://www.w3.org/2000/svg';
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
    return { el, first: members[0].card.id };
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
  const phone = () => getComputedStyle(root).getPropertyValue('--phone') === '1';
  function arrange() {
    cancel();
    W = root.clientWidth; H = root.clientHeight;
    rects = economix.layout(weights(), W, H, phone() ? 1.15 : 1.6);
  }
  const nameOf = c => state.own.get(c.card.id) ?? state.date ?? latest;

  function draw(blink = false) {
    clearTimeout(timer);
    timer = null;
    if (!loaded.size) return;
    const { z, x, y } = drawn = { ...now };
    stage.style.transform = '';
    for (const f of frames) {
      const r = rects.get(f.first).parents[0], l = Math.round(r.x * z + x), t = Math.round(r.y * z + y);
      Object.assign(f.el.style, { left: l + 'px', top: t + 'px', width: Math.round((r.x + r.w) * z + x) - l + 'px', height: Math.round((r.y + r.h) * z + y) - t + 'px' });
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
    timer ??= setTimeout(draw, 90);
  }
  const fit = r => Math.min(W / r.w, H / r.h);
  function anchor(px, py, free = phone()) {
    const u = (px - now.x) / now.z, v = (py - now.y) / now.z;
    for (const { card } of cards) {
      const r = rects.get(card.id);
      if (r && u >= r.x && u < r.x + r.w && v >= r.y && v < r.y + r.h)
        return { px, py, u, v, z: now.z, boxes: [...r.parents, r], max: free ? Infinity : Math.max(now.z, fit(r) * (card.form === 'map' ? 6 : 1)) };
    }
  }
  /* Keep the largest area that fits on each axis. As it grows past the edge,
     let its contents take over. A deliberate drag can still pan freely. */
  function scale(a, target, dx = 0, dy = 0) {
    if (!a) return;
    const z = clamp(target, 1, a.max);
    function keep(offset, length, pos, size) {
      /* After a pan the next area may start partly outside. Bring it back
         only as fast as the view grows or shrinks from this grip. */
      const travel = length * Math.abs(z / a.z - 1), start = offset;
      for (const r of a.boxes) {
        const first = -r[pos] * z, last = length - (r[pos] + r[size]) * z;
        offset = clamp(offset, Math.min(first, last), Math.max(first, last));
        if (first <= last) break;
      }
      return clamp(offset, start - travel, start + travel);
    }
    move(z, keep(a.px - a.u * z, W, 'x', 'w') + dx, keep(a.py - a.v * z, H, 'y', 'h') + dy);
  }
  let focus, drag, pinch, contacts, lastTap;
  function cancel() {
    focus = drag = pinch = lastTap = null;
    contacts?.abort();
    contacts = null;
  }
  function zoom(factor, px = W / 2, py = H / 2) {
    if (focus?.px !== px || focus.py !== py) focus = anchor(px, py);
    if (factor < 1 || now.z < focus?.max) scale(focus, now.z * factor);
    if (!state.zoomed) focus = null;
  }
  function pan(dx, dy) {
    if (!state.zoomed) return;
    focus = null;
    move(now.z, now.x - dx * W, now.y - dy * H);
  }
  function locate(card) {
    const r = rects.get(card.id);
    if (!r) return;
    cancel();
    const z = fit(r);
    move(z, W / 2 - (r.x + r.w / 2) * z, H / 2 - (r.y + r.h / 2) * z);
    select(cards.find(c => c.card === card));
    draw();
  }
  const at = e => { const b = root.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  root.addEventListener('wheel', e => {
    e.preventDefault();
    zoom(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : e.ctrlKey ? 0.01 : 0.0016)), ...at(e));
  }, { passive: false });

  function slide([x, y], finger) {
    const dx = x - drag.p[0], dy = y - drag.p[1];
    if (drag.tap && Math.hypot(dx, dy) < 5) return;
    drag.tap = false;
    if (finger) hover(document.elementFromPoint(finger.clientX, finger.clientY), x, y, true);
    else if (drag.z > 1) move(drag.z, drag.x + dx, drag.y + dy);
  }
  function tap(e, finger = false) {
    const c = find(e.target);
    select(c && c !== state.selected ? c : null);
    hover(e.target, ...at(e), finger);
  }
  root.addEventListener('pointerdown', e => {
    if (e.pointerType === 'touch' || e.button !== 0) return;
    cancel();
    drag = { ...now, p: at(e), tap: true, id: e.pointerId, target: e.target };
    root.setPointerCapture(e.pointerId);
  });
  root.addEventListener('pointermove', e => {
    if (e.pointerType === 'touch') return;
    if (drag?.id === e.pointerId) slide(at(e));
    else hover(e.target, ...at(e));
  });
  root.addEventListener('pointerup', e => {
    if (drag?.id !== e.pointerId) return;
    if (drag.tap) tap({ target: drag.target, clientX: e.clientX, clientY: e.clientY });
    drag = null;
  });
  for (const type of ['pointercancel', 'lostpointercapture']) root.addEventListener(type, e => {
    if (drag?.id === e.pointerId) drag = null;
  });
  root.addEventListener('pointerleave', () => hide());
  root.addEventListener('dblclick', () => { if (phone()) reset(); });

  /* Only live contacts can change scale. A redraw can detach the original
     SVG target, so listen on that target for the lifetime of the gesture. */
  function touch(e) {
    const t = [...e.touches].sort((a, b) => a.identifier - b.identifier);
    if (!t.length || e.type === 'touchcancel' || t.length > 2) {
      if (e.type === 'touchend' && drag?.tap) {
        const finger = e.changedTouches[0], [x, y] = at(finger);
        if (lastTap && e.timeStamp - lastTap.time < 350 && Math.hypot(x - lastTap.x, y - lastTap.y) < 24) return reset();
        cancel();
        lastTap = { x, y, time: e.timeStamp };
        return tap(finger, true);
      }
      hide();
      return cancel();
    }
    const p = at(t[0]);
    if (t.length === 1) {
      if (timer && e.type !== 'touchend') draw();
      if (e.type !== 'touchmove' || drag?.touch !== t[0].identifier) {
        drag = { p, tap: e.type === 'touchstart', touch: t[0].identifier };
        pinch = null;
      } else slide(p, t[0]);
      return;
    }
    drag = lastTap = null;
    const q = at(t[1]), x = (p[0] + q[0]) / 2, y = (p[1] + q[1]) / 2, d = Math.max(16, Math.hypot(p[0] - q[0], p[1] - q[1]));
    if (e.type !== 'touchmove' || pinch?.a !== t[0].identifier || pinch.b !== t[1].identifier) {
      hide();
      pinch = { a: t[0].identifier, b: t[1].identifier, d, center: anchor(x, y, true) };
    } else if (pinch.center) {
      const a = pinch.center;
      scale(a, a.z * d / pinch.d, x - a.px, y - a.py);
    }
  }
  root.addEventListener('touchstart', e => {
    if (e.touches.length === 1 && contacts) cancel();
    contacts ??= new AbortController();
    for (const type of ['touchmove', 'touchend', 'touchcancel'])
      e.target.addEventListener(type, touch, { signal: contacts.signal, passive: true });
    touch(e);
  }, { passive: true });
  window.addEventListener('blur', cancel);
  document.addEventListener('visibilitychange', cancel);

  /* ---------- tooltip ---------- */

  const find = target => { const el = target?.closest?.('section'); return cards.find(c => c.el === el); };
  const hide = () => { tip.hidden = cross.hidden = true; };
  function hover(target, px, py, finger = false) {
    const c = find(target), l = c && parseFloat(c.el.style.left), t = c && parseFloat(c.el.style.top), info = c?.hover?.(px - l, py - t, target);
    if (!info) return hide();
    const part = (tag, cls, text) => { const n = document.createElement(tag); n.className = cls; n.textContent = text; return n; };
    const own = nameOf(c);
    tip.replaceChildren(part('b', '', info.title), ...info.rows.slice(0, 32).map(r => { const row = part('div', r.state, ''); row.append(part('span', 'v', r.value), part('span', 'l', r.label)); return row; }),
      ...(!own || own === C.names().at(-1) ? [] : [part('i', '', 'as known on ' + economix.bar.when(own))]));
    tip.hidden = false;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    const left = finger ? px - w - 18 : px + 14 + w > W ? px - w - 12 : px + 14;
    const above = py - h - 24;
    const top = finger ? (above >= 0 || left >= 0 ? above : py + 24) : py + 14 + h > H ? py - h - 10 : py + 14;
    tip.style.left = clamp(left, 0, Math.max(0, W - w)) + 'px';
    tip.style.top = clamp(top, 0, Math.max(0, H - h)) + 'px';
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
  function reset() { cancel(); move(1, 0, 0); select(null); draw(); }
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

  return { state, reset, zoom, pan, locate, context, date, newest, update, view: card => loaded.get(nameOf({ card })), dated: () => nameOf(state.selected ?? { card: {} }), latest: () => latest, sources: () => loaded.get(latest)?.sources() ?? [], onChange: f => { onChange = f; } };
})();
