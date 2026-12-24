// Where to buy and top up: the ticket offices in the bus station with their hours, BusWay's agents, and the shops
// that load Aveirobus passes. data/sales.json, copied from the operators' pages. Loaded only when it is needed.
import { t } from '../i18n.js';
import { lisbonNow, agencyName, HOME, fold } from '../store.js';
import { h, icon, fmtDate, fmtDateLong } from '../ui.js';

let data = null;
export async function loadSales() {
  if (!data) { const r = await fetch('data/sales.json'); if (!r.ok) throw new Error('sales ' + r.status); data = await r.json(); }
  return data;
}
const ext = (href, text) => h('a', { href, target: '_blank', rel: 'noopener' }, text);
const inAveiro = (s) => /^38[01]0-/.test(s[2]);         // postcodes of the municipality of Aveiro

function hoursTable(b) {
  return h('div', { class: 'hours' }, h('h3', { class: 'h3' }, b.id === 'ab' ? t('buy.h.office', { op: agencyName(HOME) }) : b.id === 'bw' ? t('buy.h.office', { op: agencyName('BUSWAY') }) : t('buy.h.' + b.id)),
    h('dl', { class: 'hours__l' }, b.rows.map(([d, x]) => h('div', null, h('dt', null, t('buy.d.' + d)), h('dd', { class: 'num' }, x === null ? t('buy.closed') : x)))));
}

// The bus station: all its opening hours, and the days that differ while they are still ahead.
export function stationHours(D) {
  const today = lisbonNow().date, T = D.terminal;
  const soon = T.special.map((s) => ({ hours: s.hours, dates: s.dates.filter((d) => d >= today) })).filter((s) => s.dates.length);
  return [
    soon.length ? h('p', { class: 'small' }, t('buy.special')) : null,
    soon.length ? h('ul', { class: 'hours__sp' }, soon.map((s) => h('li', null, icon('warn'), h('span', null, h('b', null, s.dates.map(fmtDate).join(', ')), ': ', s.hours === null ? t('buy.closed') : s.hours)))) : null,
    T.hours.map(hoursTable),
    h('p', { class: 'small muted' }, t('buy.holidays')),
    h('p', { class: 'small muted' }, ext(D.sources.terminal, t('buy.src', { date: fmtDateLong(D.checked) }))),
  ];
}

const shopRow = (s) => h('li', { class: 'shop' }, h('span', { class: 'item__main' }, h('span', { class: 'item__title', lang: 'pt' }, s[0]), h('span', { class: 'shop__a', lang: 'pt' }, s[1] + ', ' + s[2])),
  h('a', { class: 'shop__go', href: 'https://www.google.com/maps/dir/?api=1&destination=' + encodeURIComponent(s[0] + ', ' + s[1] + ', ' + s[2]), target: '_blank', rel: 'noopener', 'aria-label': t('buy.directions', { x: s[0] }) }, icon('ext')));

export async function buyBody(body) {
  let D;
  try { D = await loadSales(); } catch (e) { body.append(h('p', { class: 'empty' }, t('buy.fail'))); return; }
  if (!body.isConnected || body.childElementCount) return;
  body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('buy.station')),
    h('p', null, h('a', { href: '#/place/' + D.terminal.place }, D.terminal.address), '. ', t('buy.station.what')), stationHours(D)));
  body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('buy.agents')), h('p', null, t('buy.agents.what')),
    h('ul', { class: 'shops' }, D.agents.map(shopRow)), h('p', { class: 'small' }, ext(D.sources.busway, t('buy.agents.all')))));
  const list = h('div');
  const input = h('input', { class: 'input', type: 'search', placeholder: t('buy.search'), 'aria-label': t('buy.search'), autocomplete: 'off' });
  const near = D.shops.filter(inAveiro), far = D.shops.filter((s) => !inAveiro(s));
  const draw = () => {
    list.textContent = '';
    const q = fold(input.value.trim());
    if (q) {
      const hit = D.shops.filter((s) => fold(s.join(' ')).includes(q));
      list.append(hit.length ? h('ul', { class: 'shops' }, hit.map(shopRow)) : h('p', { class: 'empty' }, t('plan.nomatch', { q: input.value })));
      return;
    }
    for (const [key, part, open] of [['buy.near', near, false], ['buy.far', far, false]]) {
      list.append(h('details', { class: 'fold', open }, h('summary', { class: 'fold__sum h3' }, t(key) + ' (' + part.length + ')'), h('ul', { class: 'shops' }, part.map(shopRow))));
    }
  };
  input.addEventListener('input', draw);
  draw();
  body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('buy.shops', { op: agencyName(HOME) })), h('p', null, t('buy.shops.what')), input, list,
    h('p', { class: 'small muted' }, ext(D.sources.aveirobus, t('buy.src', { date: fmtDateLong(D.checked) })), ' ', ext(D.sources.busway_shops, t('buy.shops.bw')))));
}
