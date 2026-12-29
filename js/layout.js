'use strict';
/* Divides an area completely between cards: no gaps, no overlaps, for any number of cards.
   items: [{id, group, domain, block, weight, across, row}] -> Map id -> {x, y, w, h, parents}. Equal input always gives equal output.
   across: the group is a block with this number of columns, filled row by row in the order of the items.
   aspect: the best width / height of a card. */
economix.layout = (items, W, H, aspect) => {
  const total = list => list.reduce((s, it) => s + it.weight, 0);
  const group = (list, key) => [...Map.groupBy(list, key).values()].map(list => ({ list, weight: total(list) }));
  const domains = group(items, it => it.domain ?? it.group);
  for (const d of domains) d.blocks = group(d.list, it => it.block ?? it.group);
  /* The groups can stand in several ways. The way whose cards come nearest to their best form wins. */
  let best;
  for (const way of [1, 1.6, 0.6, 2.5, 0.8, 1.25, 2]) {
    const out = new Map();
    let off = 0;
    for (const [{ blocks }, box] of divide(domains, { x: 0, y: 0, w: W, h: H }, way)) {
      let fit;
      for (const shape of blocks.length > 1 ? [aspect, 0.4, 1, 3, 6] : [aspect]) {
        const placed = [];
        let cost = 0;
        for (const [{ list }, area] of divide(blocks, box, shape)) {
          const wide = list[0].across ? aspect * 1.3 : aspect;
          const parts = list[0].row ? rows(list, area) : list[0].across ? columns(list, area, wide) : divide(list, area, wide);
          for (const [it, r, row] of parts) {
            placed.push([it.id, { ...r, parents: row ? [box, area, row] : [box, area] }]);
            cost += it.weight * Math.log(r.w / r.h / wide) ** 2;
          }
        }
        if (!fit || cost < fit.cost) fit = { cost, placed };
      }
      for (const [id, r] of fit.placed) out.set(id, r);
      off += fit.cost;
    }
    if (!best || off < best.off) best = { off, out };
  }
  /* An edge that two cards share must be the same number for both, so that it falls on the same pixel. */
  const snap = v => Math.round(v * 1024) / 1024;
  for (const r of new Set([...best.out.values()].flatMap(r => [...r.parents, r]))) {
    r.w = snap(r.x + r.w) - snap(r.x); r.h = snap(r.y + r.h) - snap(r.y);
    r.x = snap(r.x); r.y = snap(r.y);
  }
  return best.out;

  /* A named row never wraps, even on a portrait screen. */
  function rows(list, { x, y, w, h }) {
    return group(list, it => it.row).flatMap(row => {
      const high = h * row.weight / total(list), width = w / row.list.length;
      const parts = row.list.map((it, i) => [it, { x: x + i * width, y, w: width, h: high }]);
      y += high;
      return parts;
    });
  }

  /* Fixed columns: the plots of one subject are exactly above each other. In a wide block, two or more rows of the list stand side by side. */
  function columns(list, { x, y, w, h }, aspect) {
    const across = list[0].across, count = list.length / across, off = n => Math.abs(Math.log(w / (across * n) / (h * n / count) / aspect));
    const side = Array.from({ length: count }, (_, i) => i + 1).filter(n => count % n === 0).reduce((a, b) => off(b) < off(a) ? b : a), n = across * side, res = [];
    let at = y;
    for (let i = 0; i < list.length; i += n) {
      const row = list.slice(i, i + n), high = total(row) / total(list) * h;
      for (let k = 0; k < n; k += across) {
        const group = { x: x + k * w / n, y: at, w: across * w / n, h: high };
        for (let j = k; j < k + across; j++) res.push([row[j], { x: x + j * w / n, y: at, w: w / n, h: high }, group]);
      }
      at += high;
    }
    return res;
  }

  /* Squarified treemap: rows of rectangles whose sides are as near as possible to the wanted aspect. */
  function divide(list, area, aspect) {
    const k = area.w * area.h * aspect / total(list), res = [];
    const todo = list.map((it, i) => ({ it, i, a: it.weight * k })).sort((p, q) => q.a - p.a || p.i - q.i);
    let { x, y, w, h } = area;
    h *= aspect; y *= aspect;                    // in this space the best rectangle is a square
    while (todo.length) {
      const side = Math.min(w, h), row = [];
      let sum = 0, worst = Infinity;
      while (todo.length) {
        const s = sum + todo[0].a, big = (row[0] ?? todo[0]).a, small = todo[0].a;
        const next = Math.max(side * side * big / (s * s), s * s / (side * side * small));
        if (row.length && next > worst) break;
        worst = next; sum = s; row.push(todo.shift());
      }
      const deep = todo.length ? sum / side : (w >= h ? w : h);
      let at = 0;
      for (const { it, a } of row) {
        const long = a / sum * side;
        res.push([it, w >= h ? { x, y: (y + at) / aspect, w: deep, h: long / aspect } : { x: x + at, y: y / aspect, w: long, h: deep / aspect }]);
        at += long;
      }
      if (w >= h) { x += deep; w -= deep; } else { y += deep; h -= deep; }
    }
    return res;
  }
};
