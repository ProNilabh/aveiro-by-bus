// Fares: the two operators' fare tables (data/fares.json, copied by hand from their official documents), and the fare
// box shown under a planned trip. Nothing here is worked out beyond adding up printed prices: where a table does not say
// something (does one ticket cover a change of bus?), the page says that it does not say.
// The traveller's age, asked for the reduced fares, is kept in this page's memory only: it is never stored.
import { t } from '../i18n.js';
import { S, HOME, agencyName } from '../store.js';
import { h, badge, eur, fmtDateLong, setTitle } from '../ui.js';
import { buyBody } from './buy.js';
import * as M from '../mapview.js';

const AB = 'AVEIROBUS', BW = 'BUSWAY';
const ext = (href, text, cls) => h('a', { href, target: '_blank', rel: 'noopener', class: cls || null }, text);
const byId = (list, id) => (list || []).find((x) => x.id === id) || null;
const zoneNo = (z) => String(z || '').replace(/^Z/, '');

let age = null;          // 'a' 4-12 | 'b' 13-23 | 'c' 24-64 | 'd' 65 or over; forgotten on reload

// ---------------------------------------------------------------- the Fares page
function priceCell(p) { return p === null || p === undefined ? h('td', { class: 'ft__no' }, h('span', { 'aria-hidden': 'true' }, '–'), h('span', { class: 'vh' }, t('fares.na'))) : h('td', { class: 'num' }, eur(p)); }

// One table: rows are products. cols = ['bus','ferry','both'] for the Aveirobus columns, or null for a single price.
function fareTable(caption, rows, cols, extra) {
  const table = h('table', { class: 'ft' + (cols ? ' ft--3' : '') });
  table.append(h('caption', { class: 'vh' }, caption));
  table.append(h('thead', null, h('tr', null, h('th', { scope: 'col' }, h('span', { class: 'vh' }, t('fares.col.what'))),
    cols ? cols.map((c) => h('th', { scope: 'col' }, t('fares.col.' + c))) : h('th', { scope: 'col' }, t('fares.col.price')))));
  const body = h('tbody');
  for (const r of rows) {
    const tr1 = h('tr', null, h('th', { scope: 'row' }, h('span', { class: 'ft__name' }, t('fare.' + r.id)), h('span', { class: 'ft__pt', lang: 'pt' }, r.pt)));
    if (cols && Array.isArray(r.p)) r.p.forEach((p) => tr1.append(priceCell(p)));
    else if (cols) tr1.append(h('td', { class: 'num', colspan: cols.length }, eur(r.p)));
    else {
      const td = h('td', { class: 'num' }, extra && extra(r) ? extra(r) : eur(r.p));
      if (r.card) td.append(h('span', { class: 'ft__card' }, t('fares.card', { x: eur(r.card) })));
      tr1.append(td);
    }
    body.append(tr1);
  }
  table.append(body);
  return h('div', { class: 'ft-wrap' }, table);
}

function source(ag) {
  const doc = S.fares[ag].doc;
  return h('p', { class: 'small muted' }, t('fares.src', { op: agencyName(ag), date: fmtDateLong(doc.in_force) }) + ' ',
    doc.next ? t('fares.next', { op: agencyName(ag), date: fmtDateLong(doc.next) }) + ' ' : null,
    ext(doc.url, t('fares.official', { site: doc.url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/.*$/, '') })));
}

export function faresView(root, q) {
  setTitle(t('fares.title'));
  const F = S.fares;
  root.append(h('div', { class: 'sec stack' }, h('h1', { class: 'h1' }, t('fares.title')), h('p', { class: 'sub' }, t('fares.sub'))));
  if (!F || !F[AB]) { root.append(h('p', { class: 'empty' }, t('fares.none'))); M.resetView(); M.showNetwork(false); return; }
  let show = q && (q.v === 'passes' || q.v === 'buy') ? q.v : 'tickets';
  const pick = h('div', { class: 'pick', role: 'group', 'aria-label': t('fares.view') });
  const body = h('div');
  root.append(h('div', { class: 'sec' }, pick), body);
  const ab = F[AB], bw = F[BW];
  const here = (lines) => lines.filter((n) => S.net.lines.some((l) => l.ag === BW && l.short === n));

  function draw() {
    pick.textContent = '';
    for (const v of ['tickets', 'passes', 'buy']) {
      pick.append(h('button', { type: 'button', 'aria-pressed': String(v === show), onclick: () => { show = v; history.replaceState(null, '', '#/fares' + (v === 'tickets' ? '' : '?v=' + v)); draw(); } }, t('fares.' + v)));
    }
    body.textContent = '';
    if (show === 'buy') { buyBody(body); return; }
    if (show === 'tickets') {
      body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('fares.ab.h')),
        h('p', null, t('fares.ab.zones')),
        fareTable(t('fares.ab.h'), ab.tickets, ab.columns),
        h('ul', null, h('li', null, t('fares.ab.n.driver')), h('li', null, t('fares.ab.n.card', { x: eur(ab.cards.ten) })), h('li', null, t('fares.ab.n.ferry')), h('li', null, t('fares.ab.n.vehicles')), h('li', null, t('fares.ab.n.access'))),
        source(AB)));
      if (bw) {
        const day = byId(bw.tickets, 'bw.day');
        body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('fares.bw.h')),
          h('p', null, t('fares.bw.zones')),
          fareTable(t('fares.bw.h'), bw.tickets, null, (r) => (r.off ? t('fares.bw.prepaid.v', { n: r.off }) : null)),
          h('ul', null, h('li', null, t('fares.bw.n.driver')),
            h('li', null, t('fares.bw.n.ten', { x: eur((byId(bw.tickets, 'bw.prepaid') || {}).step || 500) })),
            day ? h('li', null, t('fares.bw.n.day', { lines: day.lines.join(', '), here: here(day.lines).join(', ') })) : null),
          bw.combined ? [h('h3', { class: 'h3' }, t('fares.bw.combo.h')), h('p', null, t('fares.bw.n.combo')), fareTable(t('fares.bw.combo.h'), bw.combined.tickets, null)] : null,
          source(BW)));
      }
    } else {
      body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('fares.ab.h')),
        fareTable(t('fares.ab.h'), ab.passes, ab.columns),
        h('ul', null, h('li', null, t('fares.ab.p.month', { x: eur(ab.cards.pass) })), h('li', null, t('fares.ab.p.young')), h('li', null, t('fares.ab.p.student')),
          h('li', null, t('fares.ab.p.senior')), h('li', null, t('fares.ab.p.other'))),
        source(AB)));
      if (bw) {
        body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('fares.bw.h')),
          fareTable(t('fares.bw.h'), bw.passes, null),
          h('ul', null, h('li', null, t('fares.bw.p.month', { x: eur((byId(bw.passes, 'bw.pass.net') || {}).card || 0) })),
            h('li', null, t('fares.bw.p.young', { x: eur((byId(bw.passes, 'bw.pass.sub23') || {}).card || 0) }))),
          source(BW)));
        // one pass for both operators
        if (bw.both) {
          body.append(h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('fares.both.h')), h('p', null, t('fares.both')),
            fareTable(t('fares.both.h'), bw.both, null),
            h('ul', null, h('li', null, t('fares.both.add')), h('li', null, t('fares.both.where') + ' ', h('a', { href: '#/fares?v=buy' }, t('fares.buy'))), h('li', null, t('fares.both.unclear'))),
            source(BW)));
        }
      }
    }
    body.append(h('div', { class: 'sec' }, h('p', { class: 'note' }, t('fares.note'))));
  }
  draw();
  M.resetView();
  M.showNetwork(false);
}

// ---------------------------------------------------------------- the fare of one planned trip
// -> { units: [{kind:'ab'|'ferry'|'bw'|'combo', lines:[ids], price, zone?, from?, to?}], total, sep, manyAb, manyBw }, or null without fares.
export function tripFare(it) {
  const F = S.fares;
  const rides = ((it && it.legs) || []).filter((l) => l.type === 'ride');
  if (!F || !F[AB] || !rides.length) return null;
  const ab = F[AB], bw = F[BW];
  const driver = byId(ab.tickets, 'ab.driver');
  const units = [];
  for (let k = 0; k < rides.length; k++) {
    const r = rides[k], meta = S.lineMeta[r.line] || {};
    const ag = r.ag || meta.ag || HOME;
    if (ag === HOME && meta.mode === 'ferry') units.push({ kind: 'ferry', lines: [r.line], price: driver.p[1] });
    else if (ag === HOME) {
      const a = S.net.stops[r.from] || {}, b = S.net.stops[r.to] || {};
      const known = /^Z[12]$/.test(a.z || '') && /^Z[12]$/.test(b.z || '') && !a.zq && !b.zq;
      units.push({ kind: 'ab', lines: [r.line], price: driver.p[0], from: known ? a.z : null, to: known ? b.z : null, zone: known ? (a.z === 'Z2' || b.z === 'Z2' ? 'Z2' : 'Z1') : null });
    } else if (bw) units.push({ kind: 'bw', lines: [r.line], price: byId(bw.tickets, 'bw.driver').p, short: meta.short });
    else return null;
  }
  // BusWay line 36 followed or preceded by the ferry: the operators sell one combined ticket for the two
  if (bw && bw.combined) {
    for (let k = 0; k + 1 < units.length; k++) {
      const pair = [units[k], units[k + 1]];
      const bus = pair.find((u) => u.kind === 'bw' && u.short === bw.combined.line), boat = pair.find((u) => u.kind === 'ferry');
      if (bus && boat) { units.splice(k, 2, { kind: 'combo', lines: [pair[0].lines[0], pair[1].lines[0]], price: byId(bw.combined.tickets, 'bw.combo').p }); }
    }
  }
  const sellers = new Set(units.map((u) => (u.kind === 'bw' ? BW : u.kind === 'combo' ? 'combo' : AB)));
  return { units, total: units.reduce((n, u) => n + u.price, 0), sep: sellers.size > 1,
    manyAb: units.filter((u) => u.kind === 'ab').length > 1, manyBw: units.filter((u) => u.kind === 'bw').length > 1 };
}

// What the trip costs when every ticket is bought from the driver: "€2.00", for the trip's summary line.
export function tripFareText(it) { const f = tripFare(it); return f ? eur(f.total) : ''; }

export function fareBox(it) {
  const f = tripFare(it);
  if (!f) return null;
  const F = S.fares, ab = F[AB], bw = F[BW];
  const box = h('section', { class: 'fare' });
  box.append(h('h3', { class: 'fare__h' }, h('span', null, t('fare.h')), h('span', { class: 'fare__how' }, t('fare.driver'))));
  const list = h('ul', { class: 'fare__rows' });
  for (const u of f.units) {
    const sub = [];
    let name;
    if (u.kind === 'ab') {
      name = t('fare.ab.ride');
      if (u.zone) {
        sub.push((u.from === u.to ? t('fare.zone.same', { z: zoneNo(u.from) }) : t('fare.zone.cross', { a: zoneNo(u.from), b: zoneNo(u.to) })) + ' ' + t('fare.zone.need', { z: zoneNo(u.zone) }));
        const z = u.zone === 'Z2' ? 'z2' : 'z1';
        sub.push(t('fare.ab.cheaper', { ten: eur(byId(ab.tickets, 'ab.ten.' + z).p[0]), ret: eur(byId(ab.tickets, 'ab.ret.' + z).p[0]) }));
      }
    } else if (u.kind === 'ferry') {
      name = t('fare.ferry.ride');
      sub.push(t('fare.ferry.cheaper', { ret: eur(byId(ab.tickets, 'ab.ret.z1').p[1]), ten: eur(byId(ab.tickets, 'ab.ten.z1').p[1]) }));
    } else if (u.kind === 'bw') {
      name = agencyName(BW);
      const pre = byId(bw.tickets, 'bw.prepaid'), day = byId(bw.tickets, 'bw.day');
      sub.push(t('fare.bw.cheaper', { ten: eur(byId(bw.tickets, 'bw.ten').p), n: pre ? pre.off : '' }));
      if (day && day.lines.includes(u.short)) sub.push(t('fare.bw.dayline', { x: eur(day.p) }));
    } else {
      name = t('fare.combo');
      sub.push(t('fare.combo.sub', { ret: eur(byId(bw.combined.tickets, 'bw.combo.ret').p) }));
    }
    list.append(h('li', { class: 'fare__row' },
      h('span', { class: 'fare__what' }, u.lines.map((id) => [badge(id), ' ']), h('b', null, name), sub.map((x) => h('span', { class: 'fare__sub' }, x))),
      h('span', { class: 'fare__price num' }, eur(u.price))));
  }
  if (f.units.length > 1) list.append(h('li', { class: 'fare__row fare__row--total' }, h('span', { class: 'fare__what' }, h('b', null, t('fare.total'))), h('span', { class: 'fare__price num' }, eur(f.total))));
  box.append(list);
  const notes = h('ul', { class: 'fare__notes' });
  if (f.sep) notes.append(h('li', null, t('fare.sep')));
  if (f.manyAb) notes.append(h('li', null, t('fare.change.ab')));
  if (f.sep && bw && bw.both) notes.append(h('li', null, t('fare.both', { x: eur(bw.both[0].p) }) + ' ', h('a', { href: '#/fares?v=passes' }, t('fares.passes'))));
  if (f.manyBw) notes.append(h('li', null, t('fare.change.bw')));
  if (notes.childElementCount) box.append(notes);

  // reduced fares: asked every time, answered from the tables, never stored
  const uses = { ab: f.units.some((u) => u.kind === 'ab' || u.kind === 'ferry'), bw: f.units.some((u) => u.kind === 'bw'), combo: f.units.some((u) => u.kind === 'combo') };
  const comboRed = uses.combo ? byId(bw.combined.tickets, 'bw.combo.ret.red') : null;
  const ask = h('div', { class: 'fare__age' });
  const answer = h('p', { class: 'fare__ans', 'aria-live': 'polite' });
  const pick = h('div', { class: 'pick', role: 'group', 'aria-label': t('fare.age.q') });
  const red = byId(ab.tickets, 'ab.ret.red'), half = bw && byId(bw.tickets, 'bw.half'), senior = byId(ab.passes, 'ab.pass.senior'), social = bw && byId(bw.passes, 'bw.pass.social');
  const text = () => {
    if (!age) return '';
    const parts = [];
    if (age === 'a') { if (uses.ab) parts.push(t('fare.age.a.ab', { x: eur(red.p[0]) })); if (uses.bw && half) parts.push(t('fare.age.a.bw', { y: eur(half.p) })); if (comboRed) parts.push(t('fare.age.combo', { x: eur(comboRed.p) })); parts.push(t('fare.age.young')); }
    if (age === 'b') parts.push(t('fare.age.none'), t('fare.age.young'));
    if (age === 'c') parts.push(t('fare.age.none'), t('fare.age.student'));
    if (age === 'd') { if (uses.ab) parts.push(t('fare.age.d.ab', { x: eur(red.p[0]), y: eur(senior.p[0]) })); if (uses.bw && social) parts.push(t('fare.age.d.bw', { z: eur(social.p) })); if (comboRed) parts.push(t('fare.age.combo', { x: eur(comboRed.p) })); }
    return parts.join(' ');
  };
  const drawAge = () => {
    pick.textContent = '';
    for (const k of ['a', 'b', 'c', 'd']) pick.append(h('button', { type: 'button', 'aria-pressed': String(age === k), onclick: () => { age = age === k ? null : k; drawAge(); } }, t('fare.age.' + k)));
    answer.textContent = text();
    answer.hidden = !age;
  };
  drawAge();
  ask.append(h('p', { class: 'fare__q' }, t('fare.age.q')), pick, answer, h('p', { class: 'small muted' }, t('fare.age.note')));
  box.append(ask);
  box.append(h('p', { class: 'fare__more small' }, h('span', null, t('fare.more') + ':'), h('a', { class: 'solo', href: '#/fares' }, t('fares.tickets')), h('a', { class: 'solo', href: '#/fares?v=passes' }, t('fares.passes'))));
  box.append(h('p', { class: 'small muted' }, t(bw ? 'fare.src' : 'fare.src.one', { a: fmtDateLong(ab.doc.in_force), b: bw ? fmtDateLong(bw.doc.in_force) : '' })));
  return box;
}
