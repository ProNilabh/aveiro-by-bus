// Plan a trip: the main screen.
import { t, tr, getLang } from '../i18n.js';
import { S, loadAllLines, lisbonNow, hm, parseHM, addDays, inFeed, feedDates, activeGroups, holidayOn, alertsForLine, dayAlerts, favs, fold, matchScore, placeScore, placeName,
  agencies, agencyName, agencyOf, HOME, dataCaveat, groupNames, groupWhere, wheelOk } from '../store.js';
import { plan, pointLatLon, FAR_LIMIT_M } from '../planner.js';
import { h, icon, badge, dur, fmtDate, fmtDateLong, timeEl, stopName, groupName, gmapsUrl, alertBox, setTitle, lineLabel, groupText, noteText, noteShort, holidayText, liveSlots, liveTag } from '../ui.js';
import { RT, legLate, setViewLive, liveOn, clock } from '../realtime.js';
import { follow } from '../position.js';
import { fareBox, tripFare } from './fares.js';
import { setting, setSetting } from '../settings.js';
import { startRide } from './ride.js';
import * as M from '../mapview.js';

// What the user picked. {kind:'stop', gid} | {kind:'place', id} | {kind:'geo', lat, lon}
// asked: "Find trips" was pressed, so an empty From or To gets a word of explanation (the first screen itself shows only the form).
const st = { from: null, to: null, date: null, time: null, custom: false, geo: null, focus: null, asked: false, open: null };      // open: which part of the New interface's search is unfolded

// A position read by the map's "where am I" button (views/near.js) can be used as "My location" here. Memory only.
export function setGeo(lat, lon) { st.geo = { lat, lon }; }

export function pointLabel(p) {
  if (!p) return '';
  if (p.kind === 'stop') return groupName(p.gid);
  if (p.kind === 'place') { const pl = S.places.find((x) => x.id === p.id); return pl ? placeLabel(pl) : p.id; }
  return t('plan.mylocation');
}
// the same, for use inside a sentence ("Leave your location")
function pointPhrase(p) { return p && p.kind === 'geo' ? t('plan.yourlocation') : pointLabel(p); }
export function placeLabel(pl) {
  const name = placeName(pl, getLang());
  return (pl.ref ? pl.ref + ' ' : '') + name;
}
function toPlannerPoint(p) {
  if (!p) return null;
  if (p.kind === 'stop') return { kind: 'stop', gid: p.gid };
  if (p.kind === 'place') { const pl = S.places.find((x) => x.id === p.id); return pl && pl.lat !== undefined ? { kind: 'place', lat: pl.lat, lon: pl.lon } : null; }
  if (p.kind === 'geo') return { kind: 'geo', lat: p.lat, lon: p.lon };
  return null;
}
const enc = (p) => (!p ? '' : p.kind === 'stop' ? 's:' + p.gid : p.kind === 'place' ? 'p:' + p.id : 'me');
function dec(s) {
  if (!s) return null;
  if (s.startsWith('s:') && S.net.groups[s.slice(2)]) return { kind: 'stop', gid: s.slice(2) };
  if (s.startsWith('p:') && S.places.some((x) => x.id === s.slice(2))) return { kind: 'place', id: s.slice(2) };
  if (s === 'me' && st.geo) return { kind: 'geo', lat: st.geo.lat, lon: st.geo.lon };
  return null;
}
export function planHash(from, to, date, time) {
  const q = [];
  if (from) q.push('f=' + encodeURIComponent(enc(from)));
  if (to) q.push('t=' + encodeURIComponent(enc(to)));
  if (date) q.push('d=' + date);
  if (time !== null && time !== undefined) q.push('h=' + hm(time).replace(':', ''));
  return '#/plan' + (q.length ? '?' + q.join('&') : '');
}

// ------------------------------------------------------------------ searchable list (combobox)
let comboSeq = 0;
function combo(label, value, withMe, onPick) {
  const id = 'cb' + (++comboSeq);
  const input = h('input', { class: 'input', id, type: 'text', role: 'combobox', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false',
    'aria-expanded': 'false', 'aria-controls': id + '-list', 'aria-autocomplete': 'list', placeholder: t('plan.ph'), value: pointLabel(value) });
  const list = h('ul', { class: 'combo__list', id: id + '-list', role: 'listbox', 'aria-label': label, hidden: true });
  const clear = h('button', { type: 'button', class: 'combo__clear', 'aria-label': t('plan.clear') + ': ' + label, hidden: !value }, icon('x'));
  const wrap = h('div', { class: 'combo' }, input, clear, list);
  const field = h('div', { class: 'field' }, h('label', { class: 'field__label', for: id }, label), wrap);
  let opts = [], active = -1;

  function options(q) {
    const f = fold(q.trim());
    const out = [];
    if (withMe && (!f || fold(t('plan.mylocation')).includes(f))) out.push({ group: '', point: { kind: 'me' }, label: t('plan.mylocation'), sub: t('plan.mylocation.sub'), ic: 'locate' });
    const groups = Object.values(S.net.groups);
    if (!f) {
      for (const gid of favs()) { const g = S.net.groups[gid]; if (g) out.push({ group: t('plan.g.favs'), point: { kind: 'stop', gid }, label: g.n, ic: 'star' }); }
    }
    const pl = S.places.map((p) => ({ p, s: f ? placeScore(q, p) : 1 })).filter((x) => x.s > 0 && x.p.lat !== undefined);
    pl.sort((a, b) => b.s - a.s);
    const city = (g) => (g.stops.some((sid) => S.net.stops[sid].z) ? 1 : 0);
    const stops = groups.map((g) => ({ g, s: f ? matchScore(q, groupNames(g)) : 1 })).filter((x) => x.s > 0);
    stops.sort((a, b) => b.s - a.s || city(b.g) - city(a.g) || a.g.n.localeCompare(b.g.n, 'pt'));
    // under the name: the two sides, or for a stop outside the city network the street or town BusWay's data gives
    const under = (g) => groupWhere(g) || (g.stops.length > 1 ? 'A / B' : '');
    const addStops = () => { for (const x of stops.slice(0, f ? 40 : 400)) out.push({ group: t('plan.g.stops'), point: { kind: 'stop', gid: x.g.id }, label: x.g.n, sub: under(x.g), ic: 'stop' }); };
    // under the name in the page's language, the Portuguese name as it is written on signs and timetables
    const ptName = (p) => (getLang() === 'pt' || placeName(p, getLang()) === p.name_pt ? '' : p.name_pt);
    const addPlaces = (list) => {
      for (const x of list.filter((x) => x.p.kind === 'campus').slice(0, f ? 25 : 80)) out.push({ group: t('plan.g.campus'), point: { kind: 'place', id: x.p.id }, label: placeLabel(x.p), sub: ptName(x.p), ic: 'building' });
      for (const x of list.filter((x) => x.p.kind !== 'campus').slice(0, 20)) out.push({ group: t('plan.g.places'), point: { kind: 'place', id: x.p.id }, label: placeLabel(x.p), sub: ptName(x.p), ic: 'pin' });
    };
    // a place typed by its full name or short form ("DETI", "train station") comes before the stops
    const exact = f ? pl.filter((x) => x.s === 5) : [];
    if (f) { addPlaces(exact); addStops(); addPlaces(pl.filter((x) => x.s < 5)); } else { addPlaces(pl); addStops(); }
    return out;
  }
  function render() {
    opts = options(input.value === pointLabel(value) ? '' : input.value);
    list.textContent = '';
    let lastGroup = null;
    if (!opts.length) list.append(h('li', { class: 'combo__opt', role: 'option', 'aria-disabled': 'true' }, t('plan.nomatch', { q: input.value })));
    opts.forEach((o, i) => {
      if (o.group && o.group !== lastGroup) { list.append(h('li', { class: 'combo__group', role: 'presentation' }, o.group)); lastGroup = o.group; }
      const li = h('li', { class: 'combo__opt', role: 'option', id: id + '-o' + i, 'aria-selected': i === active ? 'true' : 'false' },
        icon(o.ic), h('span', null, o.label, o.sub ? h('small', null, o.sub) : null));
      li.addEventListener('mousedown', (e) => { e.preventDefault(); choose(i); });
      list.append(li);
    });
  }
  function open() {
    if (!list.hidden) return;
    active = -1; render(); list.hidden = false; input.setAttribute('aria-expanded', 'true');
    document.dispatchEvent(new CustomEvent('abb:expand'));
  }
  function close() { list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
  function setActive(i) {
    active = i;
    list.querySelectorAll('[role=option]').forEach((li) => li.setAttribute('aria-selected', li.id === id + '-o' + i ? 'true' : 'false'));
    const el = document.getElementById(id + '-o' + i);
    if (el) { input.setAttribute('aria-activedescendant', el.id); el.scrollIntoView({ block: 'nearest' }); }
  }
  function choose(i) {
    const o = opts[i];
    if (!o) return;
    close();
    input.value = o.label;
    onPick(o.point);
  }
  input.addEventListener('focus', () => { input.select(); open(); });
  input.addEventListener('input', () => { active = -1; list.hidden = false; input.setAttribute('aria-expanded', 'true'); render(); if (opts.length && input.value.trim()) setActive(0); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) open(); setActive(Math.min(opts.length - 1, active + 1)); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(Math.max(0, active - 1)); }
    else if (e.key === 'Enter') { if (!list.hidden && active >= 0) { e.preventDefault(); choose(active); } }
    else if (e.key === 'Escape') { if (!list.hidden) { e.preventDefault(); close(); input.value = pointLabel(value); } }
  });
  input.addEventListener('blur', () => { setTimeout(() => { if (document.activeElement !== input) { close(); input.value = pointLabel(value); } }, 120); });
  clear.addEventListener('click', () => { onPick(null); });
  return field;
}

// ------------------------------------------------------------------ the view
export async function planView(root, q) {
  setTitle(t('plan.title'));
  // state from the address bar (so a search can be bookmarked or shared)
  if (q.f !== undefined || q.t !== undefined) { st.from = dec(q.f) || (q.f ? st.from : null); st.to = dec(q.t) || (q.t ? st.to : null); }
  const now = lisbonNow();
  if (q.d && /^\d{4}-\d{2}-\d{2}$/.test(q.d)) { st.date = q.d; st.custom = true; }
  if (q.h && /^\d{4}$/.test(q.h)) { st.time = parseInt(q.h.slice(0, 2), 10) * 60 + parseInt(q.h.slice(2), 10); st.custom = true; }
  if (!q.d && !q.h) st.custom = false;
  if (!st.custom) { st.date = now.date; st.time = now.minutes; }
  if (st.date === null) st.date = now.date;
  if (st.time === null) st.time = now.minutes;

  const update = () => { location.hash = planHash(st.from, st.to, st.custom ? st.date : null, st.custom ? st.time : null); };

  const form = h('form', { class: 'plan', 'aria-label': t('plan.title'), onsubmit: (e) => {
    e.preventDefault();
    st.asked = true;
    const before = location.hash;
    update();
    if (location.hash === before) run();
  } });
  const od = h('div', { class: 'plan__od' });
  od.append(
    combo(t('plan.from'), st.from, true, (p) => pick('from', p)),
    h('button', { type: 'button', class: 'plan__swap', 'aria-label': t('plan.swap'), onclick: () => { const a = st.from; st.from = st.to; st.to = a; update(); } }, icon('swap')),
    combo(t('plan.to'), st.to, false, (p) => pick('to', p)),
  );
  const dateIn = h('input', { class: 'input', type: 'date', id: 'pd', value: st.date, min: feedDates().start, max: feedDates().end });
  const timeIn = h('input', { class: 'input', type: 'time', id: 'pt', value: hm(st.time) });
  dateIn.addEventListener('change', () => { if (dateIn.value) { st.date = dateIn.value; st.custom = true; update(); } });
  timeIn.addEventListener('change', () => { const m = parseHM(timeIn.value); if (m !== null) { st.time = m; st.custom = true; update(); } });
  const nowBtn = h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: () => { st.custom = false; update(); if (location.hash === planHash(st.from, st.to, null, null)) rerender(); } }, t('plan.now'));
  const when = h('div', { class: 'plan__when' },
    h('div', { class: 'field' }, h('label', { class: 'field__label', for: 'pd' }, t('plan.date')), dateIn),
    h('div', { class: 'field' }, h('label', { class: 'field__label', for: 'pt' }, t('plan.time')), timeIn),
    nowBtn);
  // switches that narrow the search down; remembered in this browser
  const option = (key, label) => {
    const b = h('button', { type: 'button', class: 'opt', 'aria-pressed': String(setting[key]()), onclick: () => {
      setSetting(key, !setting[key]()); b.setAttribute('aria-pressed', String(setting[key]()));
      if (st.from && st.to) run();
    } }, h('span', { class: 'opt__box', 'aria-hidden': 'true' }), label);
    return b;
  };
  const opts = h('div', { class: 'plan__opts', role: 'group', 'aria-label': t('plan.opt') }, option('direct', t('plan.opt.direct')), option('less', t('plan.opt.less')), option('wheel', t('plan.opt.wheel')));
  const go = h('button', { type: 'submit', class: 'btn plan__go' }, t('plan.search'));
  const isNew = setting.ui() === 'new';
  if (!isNew) form.append(od, when, opts, go);
  else {
    // New interface: the time and the options are folded into two buttons that say what is set
    const pills = h('div', { class: 'npills' });
    const count = h('span', { class: 'npill__n' });
    const showCount = () => { const n = ['direct', 'less', 'wheel'].filter((k) => setting[k]()).length; count.textContent = n; count.hidden = !n; };
    const pill = (key, part, ic, ...label) => {
      part.id = 'np-' + key;
      const b = h('button', { type: 'button', class: 'npill', 'aria-controls': part.id, onclick: () => { st.open = st.open === key ? null : key; draw(); } }, icon(ic), ...label, icon('chev'));
      const drawOne = () => { b.setAttribute('aria-expanded', String(st.open === key)); part.hidden = st.open !== key; };
      pills.append(b);
      return drawOne;
    };
    const parts = [pill('when', when, 'clock', h('span', null, st.custom ? fmtDate(st.date) + ', ' + hm(st.time) : t('plan.now'))), pill('opts', opts, 'gear', h('span', null, t('plan.opt')), count)];
    const draw = () => parts.forEach((f) => f());
    opts.addEventListener('click', showCount);
    draw(); showCount();
    form.append(od, pills, when, opts);
    if (!(st.from && st.to)) form.append(go);            // with both ends chosen the trips are already below
  }
  const out = h('div', { id: 'results', 'aria-live': 'polite' });
  root.append(form, out);
  if (isNew && !st.to) form.after(quickList());

  // New interface, first screen: favourite stops and the places most people go to, one tap away
  function quickList() {
    const rows = favs().filter((g) => S.net.groups[g]).slice(0, 4).map((gid) => [{ kind: 'stop', gid }, 'star']);
    const add = (p, ic) => { if (!rows.some((r) => enc(r[0]) === enc(p))) rows.push([p, ic]); };
    if (S.net.groups['universidade-reitoria']) add({ kind: 'stop', gid: 'universidade-reitoria' }, 'stop');
    for (const id of ['estacao-de-aveiro', 'terminal-rodoviario', 'forum-aveiro', 'glicinias-plaza']) if (S.places.some((x) => x.id === id && x.lat !== undefined)) add({ kind: 'place', id }, 'pin');
    return h('div', { class: 'quick' }, h('h2', { class: 'quick__h' }, t('plan.quick')),
      h('ul', null, rows.filter((r) => enc(r[0]) !== enc(st.from)).map(([p, ic]) => h('li', null, h('button', { type: 'button', class: 'quick__row', onclick: () => pick('to', p) }, icon(ic), h('span', null, pointLabel(p)), icon('chev'))))));
  }

  function rerender() { root.textContent = ''; planView(root, q); }

  function pick(which, p) {
    if (p && p.kind === 'me') {
      out.textContent = '';
      out.append(h('p', { class: 'empty' }, t('plan.locating')));
      follow((pos) => {
        st.geo = { lat: pos.lat, lon: pos.lon };
        st[which] = { kind: 'geo', lat: pos.lat, lon: pos.lon };
        const before = location.hash;
        update();
        if (location.hash === before) rerender();
      }, () => { out.textContent = ''; out.append(h('p', { class: 'empty' }, t('plan.loc.denied'))); });
      return;
    }
    st[which] = p;
    // keep the keyboard focus somewhere sensible after the form is redrawn
    st.focus = p && which === 'from' && !st.to ? 'to' : p && which === 'to' && !st.from ? 'from' : (p ? 'results' : which);
    update();
  }

  // Live delays: beside the timetable times of today's buses, in the list and in the steps. The times themselves never change.
  const slots = liveSlots();
  const late = (leg, k) => (st.date === lisbonNow().date && liveOn() ? legLate(leg, k, st.date) : null);
  const lateAt = (leg, k) => slots.add(() => late(leg, k));
  // a change that is no longer possible with the delays of this moment: how many minutes are missing (null: it works, or is not known)
  function missing(it) {
    const k = (it.legs || []).findIndex((l) => l.type === 'change');
    if (k < 0) return null;
    const a = it.legs[k - 1], b = it.legs[k + 1], da = late(a, a.j), db = late(b, b.i);
    if (da === null && db === null) return null;
    const spare = it.legs[k].margin - (da || 0) + (db || 0);
    return spare < 0 ? -spare : null;
  }
  const LOOK_BACK = 30;           // minutes: a bus that should have left already but is running late can still be caught

  async function run(fromMin) {
    slots.clear();
    out.textContent = '';
    const asked = st.asked;
    st.asked = false;
    const A = toPlannerPoint(st.from), B = toPlannerPoint(st.to);
    const aLL = A ? pointLatLon(A) : null, bLL = B ? pointLatLon(B) : null;
    if (!A || !B) {
      // The first screen is the form and the map, nothing else. The credit, the feedback form and the notes are on the About page.
      if (asked) out.append(h('p', { class: 'empty' }, t('plan.pick')));
      if (aLL || bLL) M.showEnds(aLL, bLL, pointLabel(st.from), pointLabel(st.to)); else { M.resetView(); }
      return;
    }
    if (enc(st.from) === enc(st.to) && st.from.kind !== 'geo') { out.append(h('p', { class: 'empty' }, t('plan.same'))); return; }
    if (!inFeed(st.date)) {
      const f = feedDates();
      out.append(h('p', { class: 'empty' }, t('plan.nodata', { a: fmtDateLong(f.start), b: fmtDateLong(f.end) })));
      return;
    }
    out.append(h('p', { class: 'empty' }, t('app.loading')));
    await loadAllLines();
    const start = fromMin !== undefined ? fromMin : st.time;
    const res = plan(A, B, st.date, start, { direct: setting.direct(), less: setting.less(), wheel: setting.wheel() });
    out.textContent = '';

    // which timetable applies
    const active = activeGroups(st.date);
    const ops = agencies();
    const types = ops.map((ag) => {
      const mine = active.filter((g) => ((S.net.day_groups[g] || {}).ag || HOME) === ag).map((g) => groupText(g));
      return mine.length ? (ops.length > 1 ? agencyName(ag) + ': ' : '') + mine.join(', ') : '';
    }).filter(Boolean);
    const hol = holidayOn(st.date);
    const dayLine = types.length ? t('plan.daytype', { date: fmtDate(st.date), types: types.join('. ') }) : t('plan.daytype.none', { date: fmtDate(st.date) });
    const dayP = h('p', { class: 'sec small muted' }, dayLine + (hol ? ' (' + t('plan.holiday', { x: holidayText(hol) }) + ')' : ''));
    for (const ag of ops) {
      if (dataCaveat(ag, st.date) === 'school') dayP.append(h('span', { style: { display: 'block', marginTop: '4px' } }, t('data.school', { op: agencyName(ag), date: fmtDateLong(S.net.agencies[ag].school_to.replace(/^(\d{4})(\d{2})(\d{2})$/, '$1-$2-$3')) })));
    }
    if (setting.ui() !== 'new') out.append(dayP);
    for (const a of dayAlerts(st.date)) out.append(h('div', { class: 'sec' }, alertBox(a, 'fold')));

    if (st.from.kind === 'geo' && res.noAccess) { out.append(h('p', { class: 'empty' }, t('plan.loc.far', { km: FAR_LIMIT_M / 1000 }))); }

    const all = res.list;
    let first = null;
    // One list, in the order the buses leave. The trip that gets there first carries a small tag, wherever it is in the list.
    let firstIn = null;
    if (all.length > 1) for (const it of all) { if (!firstIn || it.arr < firstIn.arr || (it.arr === firstIn.arr && (it.kind !== firstIn.kind ? it.kind === 'direct' : it.dep > firstIn.dep))) firstIn = it; }   // a tie: the direct bus, then the one that leaves later
    const section = (title, items, cls) => {
      if (!items.length) return;
      out.append(h('h2', { class: 'res__head' }, h('span', null, title)));
      const ul = h('ul', { class: 'list' + (cls ? ' ' + cls : '') });
      for (const it of items) { const li = tripItem(it, aLL, bLL, it === firstIn); ul.append(li); if (!first) first = { it, li }; }
      out.append(ul);
    };
    // Buses that should have left by now but are late enough to be caught: a list of their own, above the others.
    if (liveOn() && !st.custom && fromMin === undefined && st.date === now.date) {
      const lateBox = h('div');
      out.append(lateBox);
      let was = '';
      slots.on(() => {
        const m = lisbonNow().minutes;
        const from = st.time - LOOK_BACK;
        const list = !RT.trips.length || from < 0 ? [] : plan(A, B, st.date, from, { direct: setting.direct(), less: setting.less(), wheel: setting.wheel() }).list.filter((it) => {
          if (it.dep >= st.time) return false;
          const r = it.legs.find((l) => l.type === 'ride'), d = late(r, r.i);
          return d !== null && d > 0 && it.dep + d >= m && missing(it) === null;
        });
        const key = list.map((it) => it.dep + '/' + it.arr + '/' + it.legs.filter((l) => l.type === 'ride').map((l) => l.line).join('+')).join('|');
        if (key === was) return;
        was = key;
        lateBox.textContent = '';
        if (!list.length) return;
        const ul = h('ul', { class: 'list' });
        for (const it of list) { const li = tripItem(it, aLL, bLL, false); ul.append(li); if (!first) first = { it, li }; }
        lateBox.append(h('h2', { class: 'res__head' }, h('span', null, t('plan.late'))), ul);
      });
    }
    if (setting.wheel()) out.append(h('p', { class: 'sec small' }, t('plan.wheel.note') + ' ', h('a', { href: '#/about?s=access' }, t('access.more'))));
    if (res.lessM && all.length) out.append(h('p', { class: 'sec small muted' }, t('plan.less.note', { m: res.lessM })));
    section(t('plan.bytime'), all);
    // Walking all the way: a small line under the buses, or the only answer when no bus fits.
    if (res.walk && !(setting.less() && all.length)) section(t(all.length ? 'plan.orwalk' : 'plan.onfoot'), [res.walk], all.length ? 'list--walk' : '');
    if (!all.length) {
      out.append(h('div', { class: 'empty' }, h('p', null, t('plan.none', { date: fmtDate(st.date), time: hm(start) })), h('p', { class: 'small', style: { marginTop: '6px' } }, t('plan.none.hint')),
        setting.direct() ? h('p', { style: { marginTop: '6px' } }, t('plan.none.direct')) : null,
        setting.wheel() ? h('p', { style: { marginTop: '6px' } }, t('plan.none.wheel')) : null));
    }
    if (setting.ui() === 'new') out.append(dayP);              // New interface: the buses first, which timetable applies after them
    const foot = h('div', { class: 'res__foot stack' });
    const btns = h('div', { class: 'row', style: { flexWrap: 'wrap' } });
    if (all.length) {
      const last = Math.max(...all.map((x) => x.dep));
      btns.append(h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: () => run(last + 1) }, t('plan.later')));
    }
    btns.append(h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: () => { st.date = addDays(st.date, 1); st.time = 300; st.custom = true; update(); } }, t('plan.nextday')));
    foot.append(btns, liveNote(), noteBlock());
    setViewLive(() => slots.update());
    // Google Maps (live times). Origin is left out for "My location": Google then starts from the phone's own position.
    if (bLL) {
      const origin = st.from.kind === 'geo' ? null : aLL;
      foot.append(h('div', null,
        h('a', { class: 'btn btn--line', href: gmapsUrl(bLL, origin), target: '_blank', rel: 'noopener' }, icon('ext'), t('plan.gmaps')),
        h('p', { class: 'gmaps-cap' }, t(st.to.kind === 'stop' ? 'plan.gmaps.cap' : 'plan.gmaps.cap.place'))));
    }
    out.append(foot);
    // the list of trips stays even if the map cannot draw one of them
    try {
      if (first) M.showTrip(first.it, aLL, bLL, pointLabel(st.from), pointLabel(st.to));
      else M.showEnds(aLL, bLL, pointLabel(st.from), pointLabel(st.to));
    } catch (e) { console.error(e); }
    // on a phone the form fills the sheet: bring the results into view
    if (window.matchMedia('(max-width: 859px)').matches) {
      document.dispatchEvent(new CustomEvent('abb:results'));
      setTimeout(() => {
        const sc = document.getElementById('scroll');
        if (sc && out.isConnected) sc.scrollTop = Math.max(0, out.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop);
      }, 40);
    }
  }

  // what "+3 min" means, shown as soon as one delay is on the page
  function liveNote() {
    const p = h('p', { class: 'note', hidden: true });
    slots.on(() => { p.hidden = !out.querySelector('.live'); if (!p.hidden) { const text = t('rt.stop.note', { t: clock(RT.tripsAt) }); if (p.textContent !== text) p.textContent = text; } });
    return p;
  }
  function noteBlock() { return h('p', { class: 'note' }, t('plan.note')); }

  function tripItem(it, aLL, bLL, firstIn) {
    const li = h('li', { class: 'trip', dataset: { open: 'false' } });
    const sum = h('button', { type: 'button', class: 'trip__sum', 'aria-expanded': 'false' });
    const rides = (it.legs || []).filter((l) => l.type === 'ride');
    const estDep = rides.length && rides[0].estDep, estArr = rides.length && rides[rides.length - 1].estArr;
    if (setting.ui() === 'new') sum.append(tripLine(it, rides, estDep, estArr, firstIn));
    else sum.append(
      h('span', { class: 'trip__times' }, timeEl(it.dep, estDep), h('span', { class: 'dash', 'aria-hidden': 'true' }), h('span', { class: 'vh' }, ' – '), timeEl(it.arr, estArr)),
      h('span', { class: 'trip__dur num' }, dur(it.dur)));
    // when to set off (only for "now"), and the tag for the trip that arrives first
    const flags = h('span', { class: 'trip__flags' });
    if (firstIn) flags.append(h('span', { class: 'tag tag--first' }, t('plan.tag.first')));
    if (!st.custom && it.kind !== 'walk') {
      const wait = it.dep - lisbonNow().minutes;
      if (wait <= 0) flags.append(h('span', { class: 'num' }, t('plan.leavenow')));
      else if (wait <= 180) flags.append(h('span', { class: 'num' }, t('plan.leavein', { n: wait })));
    }
    if (setting.ui() !== 'new' && flags.childElementCount) sum.append(flags);
    const legs = h('span', { class: 'trip__legs' });
    // walking, the buses, and between two buses the walk to the next stop (when there is one), in the order you do them
    const walkChip = (n) => h('span', { class: 'leg-walk' }, icon('walk'), h('span', { class: 'num', 'aria-hidden': 'true' }, '~' + n + ' min'), h('span', { class: 'vh' }, t('plan.walk', { n })));
    let parts = 0;
    const add = (el) => { if (parts++) legs.append(h('span', { class: 'sep', 'aria-hidden': 'true' })); legs.append(el); };
    if (it.kind === 'walk') legs.append(h('span', { class: 'leg-walk' }, icon('walk'), t('plan.walkm', { n: it.dur, m: it.m })));
    for (const leg of it.legs || []) {
      if (leg.type === 'walk') add(walkChip(leg.min));
      else if (leg.type === 'ride') add(badge(leg.line));
      else if (leg.type === 'change' && leg.at !== leg.to) add(walkChip(leg.walk));
    }
    const change = (it.legs || []).find((l) => l.type === 'change');
    if (change && change.tight) legs.append(h('span', { class: 'tight' }, t('plan.tight')));
    if (setting.ui() !== 'new') sum.append(legs);
    const alerted = [...new Set(rides.map((r) => r.line))].filter((l) => alertsForLine(l, st.date).length);
    if (alerted.length) legs.append(h('span', { class: 'chip chip--alert' }, icon('warn'), t('alert.label')));
    const fare = tripFare(it);
    if (fare && fare.sep) legs.append(h('span', { class: 'chip' }, t('plan.tickets', { n: fare.units.length })));
    if (rides.some((r) => r.note && S.net.notes[r.note] && r.note !== 'a')) legs.append(h('span', { class: 'chip chip--warn' }, rides.map((r) => r.note && S.net.notes[r.note] ? noteShort(r.note) : '').filter(Boolean).join(', ')));
    // how late each bus of this trip is running where you get on, and a warning when the change no longer works out
    const liveBits = h('span', { class: 'trip__live' });
    for (const r of rides) liveBits.append(slots.add(() => late(r, r.i), (n) => h('span', { class: 'livebus' }, rides.length > 1 ? badge(r.line) : null, liveTag(n))));
    if (rides.length > 1) liveBits.append(slots.add(() => missing(it), () => h('span', { class: 'tight' }, t('rt.risk'))));
    if (setting.ui() === 'new') sum.querySelector('.nt__chips').before(liveBits); else sum.append(liveBits);
    if (setting.ui() === 'new') {
      // the same notes as in the Classic interface: tight change, notices, tickets, school days, and when to leave
      sum.querySelector('.nt__chips').append(...[flags.querySelector('.num'), ...legs.querySelectorAll('.tight, .chip')].filter(Boolean));
    } else if (rides.length) {
      const where = [t('plan.board', { x: stopName(rides[0].from) })];
      if (change) where.push(changeAt(change));
      sum.append(h('span', { class: 'trip__meta' }, where.join('. ')));
    }
    const body = h('div', { class: 'trip__body', hidden: true });
    sum.addEventListener('click', () => {
      const open = li.dataset.open !== 'true';
      li.parentElement.querySelectorAll('.trip').forEach((x) => { x.dataset.open = 'false'; x.querySelector('.trip__sum').setAttribute('aria-expanded', 'false'); x.querySelector('.trip__body').hidden = true; });
      li.dataset.open = String(open);
      sum.setAttribute('aria-expanded', String(open));
      body.hidden = !open;
      if (open && !body.childElementCount) { body.append(steps(it), accessLine(rides)); if (canAlert(it)) body.append(alertButton(it, aLL, bLL)); const fb = fareBox(it); if (fb) body.append(fb); }
      M.showTrip(it, aLL, bLL, pointLabel(st.from), pointLabel(st.to));
    });
    li.append(sum, body);
    return li;
  }

  // New interface: the buses, then the whole trip as one line. The length of each part follows its minutes.
  function tripLine(it, rides, estDep, estArr, firstIn) {
    const top = h('span', { class: 'nt__top' });
    if (it.kind === 'walk') top.append(icon('walk'), h('span', { class: 'nt__dir' }, t('plan.walkm', { n: it.dur, m: it.m })));
    rides.forEach((r, k) => { if (k) top.append(icon('chev', 'nt__then')); top.append(badge(r.line)); });
    if (rides.length > 1) top.append(h('span', { class: 'nt__dir' }));                 // each bus has its own direction: see the steps
    else if (rides.length) top.append(h('span', { class: 'nt__dir' }, t('plan.towards', { x: rides[0].headsign })));
    if (firstIn) top.append(h('span', { class: 'tag tag--first' }, t('plan.tag.first')));
    const bar = h('span', { class: 'nt__bar', 'aria-hidden': 'true' });
    const dot = () => bar.append(h('span', { class: 'nt__dot' }));
    const seg = (min, walk, color) => bar.append(h('span', { class: 'nt__seg' + (walk ? ' nt__seg--walk' : ''), style: Object.assign({ flex: Math.max(1, min) + ' 1 0' }, color ? { '--c': color } : {}) }));
    if (it.kind === 'walk') seg(it.dur, true);
    for (const leg of it.legs || []) {
      if (leg.type === 'walk') { if (leg.min > 0) seg(leg.min, true); }
      else if (leg.type === 'ride') { dot(); seg(leg.arr - leg.dep, false, agencyOf(leg.line) === HOME ? S.lineMeta[leg.line].color : null); dot(); }
      else if (leg.type === 'change') seg((leg.walk || 0) + (leg.margin || 0), true);
    }
    const change = (it.legs || []).find((l) => l.type === 'change');
    const walked = (it.legs || []).reduce((n, l) => n + (l.type === 'walk' ? l.min : l.type === 'change' && l.at !== l.to ? l.walk : 0), 0);
    const where = rides.length ? [timeEl(rides[0].dep, estDep), ' ', t('plan.board', { x: stopName(rides[0].from) }), change ? '. ' + changeAt(change) : ''] : [];
    return h('span', { class: 'nt' }, top,
      h('span', { class: 'nt__line' }, h('span', { class: 'nt__time' }, timeEl(it.dep, estDep)), bar, h('span', { class: 'vh' }, ' – '), h('span', { class: 'nt__time' }, timeEl(it.arr, estArr))),
      h('span', { class: 'nt__meta' }, h('span', null, ...where), h('b', { class: 'num' }, dur(it.dur))),
      h('span', { class: 'nt__chips' }, rides.length && walked ? h('span', { class: 'leg-walk' }, icon('walk'), t('plan.walk', { n: walked })) : null));
  }

  // one line under the steps: can every bus of this trip be used with a wheelchair?
  function accessLine(rides) {
    const other = rides.map((r) => r.ag || HOME).find((ag) => !wheelOk(ag));
    return h('p', { class: 'accessline small' + (other ? ' accessline--no' : '') }, icon('wheel'), h('span', null, t(other ? 'access.other' : 'access.ok', { op: agencyName(other || HOME) }) + ' ', h('a', { href: '#/about?s=access' }, t('access.more'))));
  }

  // the get-off alert is offered for a bus of today that has not arrived yet (half an hour of grace for a late one)
  function canAlert(it) {
    const now = lisbonNow();
    return it.kind !== 'walk' && st.date === now.date && it.arr > now.minutes - 30 && !!navigator.geolocation;
  }
  function alertButton(it, aLL, bLL) {
    return h('div', { class: 'alertbtn' },
      h('button', { type: 'button', class: 'btn btn--line', onclick: () => startRide(it, st.date, { from: aLL, to: bLL, fromLabel: pointLabel(st.from), toLabel: pointLabel(st.to) }) }, icon('bell'), t('ride.btn')),
      h('p', { class: 'small muted' }, t('ride.btn.sub')));
  }

  function steps(it) {
    const box = h('div', { class: 'steps' });
    const row = (cls, color, time, title, sub, extra) => {
      const el = h('div', { class: 'step ' + cls, style: color ? { '--c': color } : null },
        h('div', { class: 'step__time num' }, time || ''),
        h('div', { class: 'step__rail' }, h('span', { class: 'step__dot' })),
        h('div', { class: 'step__main' }, title ? h('div', { class: 'step__title' }, title) : null, sub ? h('div', { class: 'step__sub' }, sub) : null, extra || null));
      box.append(el);
    };
    if (it.kind === 'walk') {
      row('step--walk', null, timeEl(it.dep), t('plan.depart', { x: pointPhrase(st.from) }), t('plan.walkm', { n: it.dur, m: it.m }));
      row('step--end', null, timeEl(it.arr), t('plan.arrive', { x: pointPhrase(st.to) }));
      return box;
    }
    const legs = it.legs;
    const fare = tripFare(it);
    legs.forEach((leg, k) => {
      if (leg.type === 'walk' && leg.end === 'start') {
        row('step--walk', null, timeEl(it.dep), t('plan.depart', { x: pointPhrase(st.from) }), t('plan.walkto', { x: stopName(leg.toStop) }) + ': ' + t('plan.walkm', { n: leg.min, m: leg.m }));
      } else if (leg.type === 'ride') {
        const meta = S.lineMeta[leg.line];
        const n = leg.calls.length - 1;
        const sub = h('span', null, badge(leg.line), ' ', t('plan.towards', { x: leg.headsign }), ', ', n === 1 ? t('plan.stop1') : t('plan.stopsn', { n }));
        const extra = h('div', null);
        const mid = leg.calls.slice(1, -1);
        if (mid.length) {
          const ul = h('ul', { class: 'step__stops' });
          for (const c of mid) ul.append(h('li', null, timeEl(c.t, c.est, c.unc), h('span', null, S.net.stops[c.id].n, ' ', lateAt(leg, c.k))));
          extra.append(ul);
        }
        const note = leg.note && S.net.notes[leg.note];
        if (note) extra.append(h('p', { class: 'small', style: { marginTop: '6px' } }, h('span', { class: 'chip chip--warn' }, noteShort(leg.note)), ' ', noteText(leg.note)));
        for (const a of alertsForLine(leg.line, st.date)) {
          const ab = alertBox(a, true);
          ab.append(h('a', { class: 'solo', href: '#/line/' + leg.line, style: { display: 'inline-block', marginTop: '4px' } }, t('plan.alert', { x: meta.short })));
          extra.append(ab);
        }
        row('step--ride', meta.color, timeEl(leg.dep, leg.estDep), h('span', null, t('plan.board', { x: stopName(leg.from) }), ' ', lateAt(leg, leg.i)), sub, extra);
        const next = legs[k + 1];
        // getting off: the end of the trip, the start of the last walk, or the start of a change
        const cls = !next ? 'step--end' : next.type === 'walk' ? 'step--walk' : 'step--off' + (next.at === next.to ? ' is-stay' : '');
        row(cls, meta.color, timeEl(leg.arr, leg.estArr), h('span', null, t('plan.alight', { x: stopName(leg.to) }), ' ', lateAt(leg, leg.j)),
          next && next.type === 'walk' ? t('plan.walkm', { n: next.min, m: next.m }) : null);
      } else if (leg.type === 'change') {
        const before = legs[k - 1], after = legs[k + 1];
        const combo = !!(fare && before && after && fare.units.some((u) => u.kind === 'combo' && u.lines.includes(before.line) && u.lines.includes(after.line)));
        row('step--chg' + (leg.at === leg.to ? ' is-stay' : ''), null, null, null, null, h('div', null, changeBox(leg, before, after, combo), slots.add(() => missing(it), (n) => h('p', { class: 'chg__line is-tight chg__risk' }, icon('warn'), h('span', null, t('rt.risk.long', { n }))), 'div')));
      } else if (leg.type === 'walk' && leg.end === 'finish') {
        row('step--end', null, timeEl(it.arr), t('plan.arrive', { x: pointPhrase(st.to) }));
      }
    });
    return box;
  }

  // Where to get off, how to reach the next stop, how long the wait is, and what to do if the bus is missed.
  function changeKind(c) {
    if (c.at === c.to) return 'stay';
    const a = S.net.stops[c.at], b = S.net.stops[c.to];
    return a && b && a.g === b.g && b.s ? 'cross' : 'walk';      // A and B are the two sides of the road at one stop
  }
  function changeAt(c) {
    const kind = changeKind(c);
    if (kind === 'stay') return t('plan.changeat', { x: stopName(c.at) });
    if (kind === 'cross') return t('plan.changeat.cross', { x: groupName(S.net.stops[c.at].g), s: S.net.stops[c.to].s });
    return t('plan.changeat.walk', { a: stopName(c.at), b: stopName(c.to) });
  }
  function changeBox(c, before, after, combo) {
    const kind = changeKind(c);
    const line = (ic, text, cls) => h('p', { class: 'chg__line' + (cls ? ' ' + cls : '') }, icon(ic), h('span', null, ...[].concat(text)));
    const box = h('div', { class: 'chg' + (c.tight ? ' chg--tight' : '') },
      h('p', { class: 'chg__title' }, h('span', null, t('plan.chg.to')), badge(c.line)));
    if (kind === 'stay') box.append(line('stop', t('plan.chg.stay')));
    else if (kind === 'cross') box.append(line('swap', t('plan.chg.cross', { x: stopName(c.to), n: c.walk })));
    else box.append(line('walk', t('plan.chg.walk', { x: stopName(c.to), n: c.walk, m: c.m })));
    box.append(line('clock', c.margin > 0 ? t('plan.chg.wait', { n: c.margin }) : t('plan.chg.nowait')));
    // from one operator's bus to the other's: say so, because the ticket does not carry over
    if (combo) box.append(line('ticket', t('plan.chg.combo')));
    else if (before && after && before.ag && after.ag && before.ag !== after.ag) box.append(line('ticket', t('plan.chg.op', { a: agencyName(before.ag), b: agencyName(after.ag) })));
    if (c.tight) {
      const n = c.next;
      const what = !n ? t('plan.tight.none')
        : n.stop && n.stop !== c.to ? t('plan.tight.next.from', { line: lineLabel(n.line), stop: stopName(n.stop), t: hm(n.t), a: hm(n.arr) })
          : t('plan.tight.next', { line: lineLabel(n.line), t: hm(n.t), a: hm(n.arr) });
      box.append(line('warn', [h('b', null, t('plan.tight') + '.'), ' ' + what], 'is-tight'));
    }
    return box;
  }

  await run();
  if (st.focus) {
    const want = st.focus;
    st.focus = null;
    setTimeout(() => {
      const inputs = root.isConnected ? [] : document.querySelectorAll('#view .plan input[role=combobox]');
      if (want === 'results') { const r = document.getElementById('results'); if (r) { r.setAttribute('tabindex', '-1'); r.focus({ preventScroll: true }); } }
      else if (inputs.length === 2) inputs[want === 'from' ? 0 : 1].focus();
    }, 60);
  }
}
