'use strict';
/* The only global name of the page, and small tools that all parts use. */
const economix = {};

economix.tools = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

  /* Width of a text in pixels. Each character is measured once, in the real font of the page. */
  const wide = new Map();
  let probe;
  function measure(c, bold) {
    if (!probe) {
      const svg = document.body.appendChild(document.createElementNS('http://www.w3.org/2000/svg', 'svg'));
      svg.setAttribute('class', 'probe');
      probe = svg.appendChild(document.createElementNS('http://www.w3.org/2000/svg', 'text'));
    }
    probe.setAttribute('class', bold ? 'b' : '');
    probe.textContent = c === ' ' ? '\u00a0' : c;
    return probe.getComputedTextLength() / 100;
  }
  function width(text, size, bold) {
    let w = 0;
    for (const c of String(text)) {
      const k = (bold ? 'b' : 'n') + c;
      if (!wide.has(k)) wide.set(k, measure(c, bold));
      w += wide.get(k);
    }
    return w * size;
  }

  /* Round numbers for an axis, about n of them. */
  function ticks(lo, hi, n) {
    const span = hi - lo || Math.abs(hi) || 1, raw = span / Math.max(1, n), p = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 2, 2.5, 5, 10].map(m => m * p).find(s => s >= raw * 0.999);
    const out = [];
    for (let i = Math.ceil(lo / step - 1e-9); i * step <= hi + step * 1e-9; i++) out.push(+(i * step).toPrecision(12));
    return out;
  }

  /* A number as short text. dp: decimals, or undefined to choose them from the size of the number. */
  function num(v, dp) {
    if (v == null || !isFinite(v)) return '–';
    const a = Math.abs(v);
    for (const [size, letter] of [[1e12, 'T'], [1e9, 'B'], [1e6, 'M'], [1e5, 'K']]) {
      if (a >= (letter === 'K' ? size : size * 0.99995)) { const x = v / (letter === 'K' ? 1e3 : size); return minus(x.toFixed(Math.abs(x) >= 100 ? 0 : Math.abs(x) >= 10 ? 1 : 2)) + letter; }
    }
    return minus(v.toFixed(dp ?? (a >= 1000 ? 0 : a >= 100 ? 1 : a >= 10 ? 2 : a >= 1 ? 3 : 4)));
  }
  const minus = s => /^-[0.]*$/.test(s) ? s.slice(1) : s.replace('-', '\u2212');
  const signed = (v, dp) => (v > 0 && !/^[0.]*$/.test(num(v, dp)) ? '+' : '') + num(v, dp);

  return { esc, clamp, width, ticks, num, signed };
})();
