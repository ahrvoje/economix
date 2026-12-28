'use strict';
/* Read only the card's bound view. Opening the register never changes the wall or contacts a publisher. */
(() => {
  const { esc } = economix.tools, book = document.getElementById('sourcebook'), pick = book.querySelector('select');
  const join = (...parts) => parts.filter(Boolean).map(esc).join(' · ');
  const link = (url, name) => /^https?:/i.test(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(name)}</a>` : esc(name);
  const note = (...text) => `<small>${join(...text)}</small>`;
  const local = t => t && new Date(t).toLocaleString('sv-SE', { timeZone: 'Europe/Zagreb' });

  function input(s) {
    if (s.missing) return note(s.id, 'no series in this update');
    const check = s.check;
    return `<div>${link(s.page, s.publisher || s.source)} <code>${esc(s.source)}</code>`
      + note(s.spec, s.name, s.unit, s.adj, s.freq, s.agg) + note(s.status, local(s.retrieved))
      + (check ? note(check.source, check.period, check.agrees ? 'agrees' : `conflict ${check.ours} / ${check.theirs}`) : '') + '</div>';
  }

  function record(r) {
    const { item, event } = r;
    const choices = r.choices?.filter(s => s !== r.spec) ?? [];
    const measure = r.spec ? `<code>${esc(r.spec)}</code>` + note(r.basis, r.unit, r.scale, r.start && '% since ' + r.start)
      + note(r.period, r.value ?? 'no data', r.stale && 'stale') + (choices.length ? note('alternatives', ...choices) : '') : '';
    const release = item ? note(item.id, item.period, item.basis, item.unit) : '';
    const values = item?.text ? ['actual', 'consensus', 'previous', 'revised', 'observed'].filter(k => item.text[k])
      .map(k => note(k, item.text[k], k === 'observed' ? item.observation : item[k + '_source'] ?? 'field source unavailable')).join('') : '';
    const next = !item && event ? note(event.name, local(event.time), event.source) : '';
    const forecasts = [...Map.groupBy(r.estimates ?? [], e => [e.method, e.author, e.made, e.ref].join('|')).values()].map(group => {
      const e = group[0], span = e.p + (group.length > 1 ? ' – ' + group.at(-1).p : '');
      return `<div>${join(span, e.method, e.author)}${note(e.made, e.source, e.ref)}</div>`;
    }).join('');
    const source = item ? link(item.url, item.source) + (item.adapter ? note(item.adapter) : '') : '';
    return `<tr><td>${esc(r.label)}${item ? note(item.date_only ? item.time.slice(0, 10) : local(item.time)) : ''}</td>`
      + `<td>${measure}${release}</td><td>${source}${(r.inputs ?? []).map(input).join('')}</td><td>${values}${next}${forecasts}</td></tr>`;
  }

  function render() {
    const card = economix.cards.find(c => c.id === pick.value), view = economix.wall.view(card);
    const rows = view ? economix.forms.references(card, view) : [];
    book.querySelector('#source-date').textContent = [card.id, card.years && card.years + 'y history', view && local(view.time), 'Zagreb time'].filter(Boolean).join(' · ');
    book.querySelector('tbody').innerHTML = rows.map(record).join('') || '<tr><td colspan="4">No records in this update</td></tr>';
    book.querySelector('.records').scrollTop = 0;
  }
  document.getElementById('sources').onclick = () => {
    if (!pick.length) for (const [id, [title]] of Object.entries(economix.domains)) {
      const group = pick.appendChild(document.createElement('optgroup'));
      group.label = title;
      for (const c of economix.cards.filter(c => c.domain === id)) group.append(new Option(c.title, c.id));
    }
    const selected = economix.wall.state.selected?.card;
    if (selected && economix.domains[selected.domain]) pick.value = selected.id;
    render();
    book.showModal();
  };
  pick.onchange = render;
  book.querySelector('button').onclick = () => book.close();
  book.onclose = () => book.querySelector('tbody').replaceChildren();
})();
