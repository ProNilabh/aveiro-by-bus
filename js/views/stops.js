// Stops and places: one list, one search box; and the stop page (next departures by line and direction).
import { t, tr, getLang } from '../i18n.js';
import { S, loadAllLines, lisbonNow, hm, parseHM, addDays, inFeed, feedDates, alertsForGroup, dayAlerts, closedStops, favs, isFav, toggleFav, fold, distM, walkMin, matchScore, placeScore,
  linesByAgency, agencies, agencyName, agencyOf, HOME, dataCaveat, groupNames, groupWhere } from '../store.js';
import { departures } from '../planner.js';
import { h, icon, badge, fmtDate, fmtDateLong, gmapsUrl, alertBox, setTitle, noteText, noteShort, zoneText, fmtMonth, groupName } from '../ui.js';
import { planHash, placeLabel } from './plan.js';
import { placeRow } from './places.js';
import { locate } from './near.js';
import { setting, setSetting } from '../settings.js';
import * as M from '../mapview.js';
import { RT, delayFor, setViewLive, liveOn, clock } from '../realtime.js';

const OWN_MAX = 5, OTHER_MAX = 3;     // line badges shown on one row of the list: Aveirobus first, then BusWay

// One stop (pair) in a list: its name, where it is when only BusWay's data knows it, and the lines of each operator.
function groupRow(g) {
  const parts = linesByAgency(g.stops);
  const badges = [];
  let more = 0;
  for (const part of parts) {
    const max = part.ag === HOME ? OWN_MAX : OTHER_MAX;
    part.lines.slice(0, max).forEach((id) => badges.push(badge(id)));
    more += Math.max(0, part.lines.length - max);
  }
  if (more) badges.push(h('span', { class: 'chip' }, '+' + more));
  const where = groupWhere(g);
  return h('li', null, h('a', { class: 'item item--stop', href: '#/stop/' + g.id },
    h('span', { class: 'item__main' }, h('span', { class: 'item__title', lang: 'pt' }, g.n), where ? h('span', { class: 'item__sub', style: { display: 'block' }, lang: 'pt' }, where) : null,
      h('span', { class: 'item__badges' }, badges)),
    h('span', { class: 'item__end' }, icon('chev'))));
}

const inCity = (g) => g.stops.some((sid) => S.net.stops[sid].l.some((id) => agencyOf(id) === HOME));

let listShow = 'stops';           // which list is open when nothing is typed: 'stops' | 'places'

export function stopsView(root, q) {
  setTitle(t('stops.title'));
  if (q && (q.v === 'places' || q.v === 'stops')) listShow = q.v;
  const input = h('input', { class: 'input', type: 'search', id: 'sq', placeholder: t('stops.search'), autocomplete: 'off', 'aria-label': t('stops.search') });
  const pick = h('div', { class: 'pick', role: 'group', 'aria-label': t('stops.show') });
  root.append(h('div', { class: 'sec stack' }, h('h1', { class: 'h1' }, t('stops.title')), input, pick,
    h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: locate }, icon('near'), t('near.go'))));
  const out = h('div');
  root.append(out);
  const groups = Object.values(S.net.groups).sort((a, b) => a.n.localeCompare(b.n, 'pt'));
  const other = agencies().find((a) => a !== HOME);
  const placeLists = (list) => {
    const key = list.filter((p) => p.kind !== 'campus'), campus = list.filter((p) => p.kind === 'campus');
    if (key.length) out.append(h('h2', { class: 'listhead' }, t('places.key')), h('ul', { class: 'list' }, key.map(placeRow)));
    if (campus.length) out.append(h('h2', { class: 'listhead' }, t('places.campus')), h('ul', { class: 'list' }, campus.map(placeRow)));
  };
  function draw() {
    pick.textContent = '';
    for (const v of ['stops', 'places']) {
      pick.append(h('button', { type: 'button', 'aria-pressed': String(v === listShow), onclick: () => { listShow = v; history.replaceState(null, '', '#/stops' + (v === 'places' ? '?v=places' : '')); draw(); } }, t(v === 'stops' ? 'nav.stops' : 'places.title')));
    }
    out.textContent = '';
    const f = fold(input.value.trim());
    pick.hidden = !!f;                                   // typing searches both lists at once
    if (f) {
      const places = S.places.map((p) => ({ p, s: Math.max(placeScore(input.value, p), fold(p.note_pt || '').includes(f) || fold(p.note_en || '').includes(f) ? 1 : 0) })).filter((x) => x.s > 0)
        .sort((a, b) => b.s - a.s).map((x) => x.p);
      // a stop is found by its name, and also by a place next to it ("train station" finds Estação de Aveiro)
      const byPlace = new Set();
      for (const p of S.places) { if (p.kind !== 'campus' && p.near && p.near.length && placeScore(input.value, p) >= 3) byPlace.add(p.near[0].g); }
      const hit = groups.map((g) => ({ g, s: Math.max(matchScore(input.value, groupNames(g)), byPlace.has(g.id) ? 4 : 0) })).filter((x) => x.s > 0)
        .sort((a, b) => b.s - a.s || (inCity(b.g) ? 1 : 0) - (inCity(a.g) ? 1 : 0) || a.g.n.localeCompare(b.g.n, 'pt')).map((x) => x.g);
      placeLists(places);
      if (hit.length) out.append(h('h2', { class: 'listhead' }, t('nav.stops') + ' (' + t('stops.count', { n: hit.length }) + ')'), h('ul', { class: 'list' }, hit.slice(0, 120).map(groupRow)));
      if (!hit.length && !places.length) out.append(h('p', { class: 'empty' }, t('plan.nomatch', { q: input.value })));
      return;
    }
    if (listShow === 'places') {
      placeLists(S.places);
      if (!S.places.length) out.append(h('p', { class: 'empty' }, t('places.none')));
      return;
    }
    const fv = favs().map((id) => S.net.groups[id]).filter(Boolean);
    if (fv.length) { out.append(h('h2', { class: 'listhead' }, t('stops.favs')), h('ul', { class: 'list' }, fv.map(groupRow))); }
    // the stops of the city network first; the stops only the regional operator uses are folded away until asked for
    const city = groups.filter(inCity), rest = groups.filter((g) => !inCity(g));
    out.append(h('h2', { class: 'listhead' }, t('stops.city', { op: agencyName(HOME) }) + ' (' + t('stops.count', { n: city.length }) + ')'), h('ul', { class: 'list' }, city.map(groupRow)));
    if (rest.length && other) {
      const box = h('details', { class: 'fold' }, h('summary', { class: 'listhead fold__sum' }, t('stops.other', { op: agencyName(other) }) + ' (' + t('stops.count', { n: rest.length }) + ')'));
      box.addEventListener('toggle', () => { if (box.open && box.childElementCount === 1) box.append(h('ul', { class: 'list' }, rest.map(groupRow))); });
      out.append(box);
    }
  }
  input.addEventListener('input', draw);
  draw();
  M.resetView();
  M.showNetwork(true);
}

const when = { date: null, time: null, custom: false };
const ymd = (x) => (x && x.length === 8 ? x.slice(0, 4) + '-' + x.slice(4, 6) + '-' + x.slice(6, 8) : x);

export async function stopView(root, gid) {
  const g = S.net.groups[gid];
  if (!g) {
    // A name that turned out to be two different stops (Patela): an older link or favourite still points at the single one.
    const alike = Object.values(S.net.groups).filter((x) => x.id.startsWith(gid + '-linha'));
    if (alike.length) {
      root.append(h('div', { class: 'sec stack' }, h('a', { class: 'back', href: '#/stops' }, icon('back'), t('stops.title')), h('p', null, t('stop.split'))),
        h('ul', { class: 'list' }, alike.map(groupRow)));
    } else root.append(h('p', { class: 'empty' }, t('stop.notfound')));
    return;
  }
  setTitle(g.n);
  const now = lisbonNow();
  if (!when.custom) { when.date = now.date; when.time = now.minutes; }

  root.append(h('div', { class: 'sec', style: { paddingBottom: '0', borderBottom: '0' } }, h('a', { class: 'back', href: '#/stops' }, icon('back'), t('stops.title'))));
  const favBtn = h('button', { type: 'button', class: 'fav', 'aria-pressed': String(isFav(gid)), 'aria-label': isFav(gid) ? t('stop.fav.remove') : t('stop.fav.add') }, icon('star'));
  favBtn.addEventListener('click', () => { const on = toggleFav(gid); favBtn.setAttribute('aria-pressed', String(on)); favBtn.setAttribute('aria-label', on ? t('stop.fav.remove') : t('stop.fav.add')); });
  const zones = [...new Set(g.stops.filter((s) => S.net.stops[s].z).map((s) => zoneText(S.net.stops[s])))];
  const unclear = g.stops.map((s) => S.net.stops[s]).find((s) => s.zq);
  const mapZone = g.stops.map((s) => S.net.stops[s]).find((s) => s.zt);          // the site follows the network map, not the timetable
  const byOp = linesByAgency(g.stops);
  const others = byOp.filter((p) => p.ag !== HOME);
  const where = groupWhere(g);
  const alias = g.stops.map((sid) => S.net.stops[sid]).filter((x) => x.bn);
  root.append(h('div', { class: 'sec' },
    h('div', { class: 'row row--between', style: { alignItems: 'flex-start' } }, h('div', null, h('h1', { class: 'h1', lang: 'pt' }, g.n), where ? h('p', { class: 'sub', lang: 'pt' }, where) : null), favBtn),
    h('dl', { class: 'kv', style: { marginTop: '8px' } },
      // which lines call here, one row for each operator: Aveirobus first
      byOp.map((part) => [h('dt', null, agencyName(part.ag)), h('dd', null, part.lines.map((id) => [h('a', { class: 'hit', href: '#/line/' + id, style: { textDecoration: 'none' } }, badge(id)), ' ']))]),
      zones.length ? [h('dt', null, t('stop.zone')), h('dd', null, zones.join(', ') + (others.length ? ' (' + agencyName(HOME) + ')' : ''))] : null),
    !zones.length && others.length ? h('p', { class: 'small muted', style: { marginTop: '6px' } }, t('stop.zone.none', { op: agencyName(others[0].ag) })) : null,
    // the official sources disagree on this stop's zone (data/source/zones.json): say so instead of picking one
    unclear ? h('p', { class: 'small', style: { marginTop: '6px' } }, h('span', { class: 'chip chip--warn' }, '?'), ' ',
      t('stop.zone.unclear', { a: unclear.z.slice(1), b: unclear.zq.slice(1), date: fmtMonth(S.net.zones && S.net.zones.map) })) : null,
    mapZone ? h('p', { class: 'small muted', style: { marginTop: '6px' } }, t('stop.zone.map', { a: mapZone.z.slice(1), b: mapZone.zt.slice(1), date: fmtMonth(S.net.zones && S.net.zones.map) })) : null,
    alias.map((x) => h('p', { class: 'small muted', style: { marginTop: '6px' } }, t(g.stops.length > 1 ? 'stop.othername.side' : 'stop.othername', { op: agencyName(others.length ? others[0].ag : HOME), x: x.bn, s: x.n }))),
    others.length && byOp.length > 1 ? h('p', { class: 'small muted', style: { marginTop: '6px' } }, t('stop.twoops', { a: agencyName(HOME), b: agencyName(others[0].ag) })) : null,
    g.stops.length > 1 ? h('p', { class: 'small muted', style: { marginTop: '6px' } }, t('stop.sides')) : null,
    g.stops.some((s) => S.net.stops[s].ap) ? h('p', { class: 'small', style: { marginTop: '6px' } }, h('span', { class: 'chip chip--warn' }, '≈'), ' ',
      t(g.stops.every((s) => S.net.stops[s].ap === 'missing') ? 'stop.nopos'
        : (g.stops.every((s) => !S.net.stops[s].ap || S.net.stops[s].ap === 'alias') ? 'stop.alias'
          : (g.stops.every((s) => !S.net.stops[s].ap || S.net.stops[s].ap === 'order') ? 'stop.unconfirmed' : 'stop.approx')))) : null));
  for (const a of alertsForGroup(gid, when.date)) root.append(alertBox(a));
  for (const a of dayAlerts(when.date, byOp.map((x) => x.ag))) root.append(alertBox(a, 'fold'));      // only the notices of the operators that stop here

  // when
  const dateIn = h('input', { class: 'input', type: 'date', value: when.date, min: feedDates().start, max: feedDates().end, 'aria-label': t('plan.date') });
  const timeIn = h('input', { class: 'input', type: 'time', value: hm(when.time), 'aria-label': t('plan.time') });
  // the same departures in two orders: as they leave, or line by line
  const viewPick = h('div', { class: 'pick stop__view', role: 'group', 'aria-label': t('stop.view') });
  const drawPick = () => { viewPick.textContent = ''; for (const v of ['time', 'line']) viewPick.append(h('button', { type: 'button', 'aria-pressed': String(setting.stopview() === v), onclick: () => { setSetting('stopview', v); drawPick(); if (redraw) redraw(); } }, t('stop.v.' + v))); };
  let redraw = null;
  drawPick();
  const redo = () => { root.textContent = ''; stopView(root, gid); };
  dateIn.addEventListener('change', () => { if (dateIn.value) { when.date = dateIn.value; when.custom = true; redo(); } });
  timeIn.addEventListener('change', () => { const m = parseHM(timeIn.value); if (m !== null) { when.time = m; when.custom = true; redo(); } });
  root.append(h('div', { class: 'sec' }, h('h2', { class: 'h2' }, t('stop.next')),
    h('div', { class: 'plan__when', style: { marginTop: '8px' } }, dateIn, timeIn,
      h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: () => { when.custom = false; redo(); } }, t('plan.now'))),
    viewPick));

  const depBox = h('div', { 'aria-live': 'polite' }, h('p', { class: 'empty' }, t('app.loading')));
  root.append(depBox);

  // actions
  const ll = g.lat !== undefined ? [g.lat, g.lon] : null;
  const actions = h('div', { class: 'sec stack' },
    h('div', { class: 'row', style: { flexWrap: 'wrap' } },
      h('a', { class: 'btn btn--line btn--small', href: planHash({ kind: 'stop', gid }, null) }, t('stop.planfrom')),
      h('a', { class: 'btn btn--line btn--small', href: planHash(null, { kind: 'stop', gid }) }, t('stop.planto'))),
    ll ? h('div', null, h('a', { class: 'btn btn--line', href: gmapsUrl(ll), target: '_blank', rel: 'noopener' }, icon('ext'), t('stop.gmaps')), h('p', { class: 'gmaps-cap' }, t('stop.gmaps.cap'))) : null,
    h('p', { class: 'note' }, t('plan.note')));
  root.append(actions);

  // nearby places
  if (ll) {
    const near = S.places.filter((p) => p.lat !== undefined).map((p) => ({ p, m: distM(ll[0], ll[1], p.lat, p.lon) })).filter((x) => x.m <= 450).sort((a, b) => a.m - b.m).slice(0, 8);
    if (near.length) {
      root.append(h('h2', { class: 'listhead' }, t('stop.places')));
      root.append(h('ul', { class: 'list' }, near.map((x) => h('li', null, h('a', { class: 'item', href: '#/place/' + x.p.id },
        h('span', { class: 'item__main' }, h('span', { class: 'item__title' }, placeLabel(x.p))),
        h('span', { class: 'item__end num' }, t('plan.walk', { n: walkMin(x.m) }), icon('chev')))))));
    }
  }
  M.showGroup(gid);

  if (!inFeed(when.date)) {
    const f = feedDates();
    depBox.textContent = '';
    depBox.append(h('p', { class: 'empty' }, t('plan.nodata', { a: fmtDateLong(f.start), b: fmtDateLong(f.end) })));
    return;
  }
  await loadAllLines();
  const closedAll = closedStops(when.date);
  // Live delays are shown only for "now": the printed time stays, with how late or early the bus is running beside it.
  const live = liveOn() && !when.custom;
  const LOOK_BACK = 30;            // minutes: a bus that should have left already but is running late is still listed
  const delayMin = (d) => { const s = live ? delayFor(d, when.date) : null; return s === null ? null : Math.round(s / 60); };
  let many = 12;                   // rows shown in time order before "Show more"
  const drawDeps = () => {
  depBox.textContent = '';
  let anyLive = false;
  const byTime = setting.stopview() === 'time';
  const rows = [], rest = [];      // time order: the departures, and what there is to say about the other directions
  for (const sid of g.stops) {
    const s = S.net.stops[sid];
    if (!byTime && (g.stops.length > 1 || s.s)) depBox.append(h('h3', { class: 'sidehead' }, s.s ? h('span', { class: 'chip chip--side' }, s.s) : null, s.s ? t('stop.side', { s: s.s }) : s.n));
    // every line direction that departs from this stop
    const pairs = [];
    for (const l of S.net.lines) {
      const data = S.lines[l.id];
      if (!data) continue;
      for (const dir of data.dirs) {
        // every place this stop has in the direction's stop order; then: does any trip call here, and does any carry on from here?
        const at = [];
        dir.stops.forEach((x, k) => { if (x === sid) at.push(k); });
        if (!at.length) continue;
        let calls = false, departs = false;
        for (const trip of dir.trips) {
          for (const k of at) {
            if (trip.t[k] === null) continue;
            calls = true;
            for (let n = k + 1; n < trip.t.length; n++) if (trip.t[n] !== null) { departs = true; break; }
          }
          if (departs) break;
        }
        if (!calls) continue;                     // in the stop order only because another branch of the line passes here
        pairs.push({ line: l.id, dir, departs, last: at.includes(dir.stops.length - 1) });
      }
    }
    if (!pairs.length) continue;
    const today = departures(sid, when.date, live ? when.time - LOOK_BACK : when.time).filter((d) => {
      if (d.t >= when.time) return true;
      const late = delayMin(d);
      return late !== null && d.t + late >= when.time;
    });
    let any = false, lastOp = null;
    const twoOps = new Set(pairs.map((x) => agencyOf(x.line))).size > 1;
    for (const pr of pairs) {
      const meta = S.lineMeta[pr.line];
      const dmeta = meta.dirs.find((d) => d.id === pr.dir.id) || {};
      const box = h('div', { class: 'dep' });
      const op = agencyOf(pr.line);
      const opHead = twoOps && op !== lastOp ? h('h4', { class: 'ophead' }, agencyName(op), S.net.agencies[op] && S.net.agencies[op].live ? null : h('span', null, t('stop.nolive'))) : null;
      box.append(h('div', { class: 'dep__head' }, h('a', { class: 'hit', href: '#/line/' + pr.line + '?dir=' + pr.dir.id, style: { textDecoration: 'none' } }, badge(pr.line)), h('span', { class: 'dep__dir' }, t('stop.towards', { x: dmeta.headsign || '' }))));
      if (closedAll[pr.line] && closedAll[pr.line].has(sid)) {
        box.append(h('p', { class: 'small tight', style: { marginTop: '4px' } }, t('stop.closed')));
        any = true;
        if (byTime) { rest.push({ box, side: s.s }); continue; }
        if (opHead) depBox.append(opHead); lastOp = op;
        depBox.append(box); continue;
      }
      if (!pr.departs) { box.append(h('p', { class: 'small muted', style: { marginTop: '4px' } }, t(pr.last ? 'stop.lastStop' : 'stop.endsHere'))); if (byTime) { rest.push({ box, side: s.s }); any = true; continue; } if (opHead) depBox.append(opHead); lastOp = op; depBox.append(box); any = true; continue; }
      const all = today.filter((d) => d.line === pr.line && d.dirId === pr.dir.id);
      const list = all.filter((d) => !d.dup);          // a bus that carries on is listed once, under the direction it goes on in
      if (list.length && byTime) {
        for (const d of list) {
          const end = S.net.stops[d.endStop];
          const short = end && end.n !== dmeta.headsign && groupName(end.g) !== dmeta.headsign;
          rows.push({ d, op, side: s.s, late: delayMin(d), to: short ? (op === HOME ? end.n : groupName(end.g)) : dmeta.headsign || '' });
        }
        any = true;
        continue;
      }
      if (list.length) {
        const times = h('div', { class: 'dep__times' });
        const shown = list.slice(0, 6);
        const shared = shown.every((d) => d.note === shown[0].note) ? shown[0].note : null;
        shown.forEach((d, k) => {
          const el = h('span', { class: 'dep__t' + (k === 0 ? ' is-first' : '') }, (d.est ? '≈' : '') + hm(d.t) + (d.unc ? '?' : ''));
          const late = delayMin(d);
          if (late !== null) {
            anyLive = true;
            el.append(h('small', { class: 'live' + (late > 0 ? ' live--late' : '') }, late > 0 ? t('rt.late', { n: late }) : late < 0 ? t('rt.early', { n: -late }) : t('rt.ontime')));
          }
          const note = d.note && S.net.notes[d.note];
          if (note && shared === null) el.append(h('small', { title: noteText(d.note) }, noteShort(d.note)));
          // a trip that ends before the usual last stop says so
          const end = S.net.stops[d.endStop];
          if (end && end.n !== dmeta.headsign && groupName(end.g) !== dmeta.headsign) el.append(h('small', null, t('line.to', { x: op === HOME ? end.n : groupName(end.g) })));
          times.append(el);
        });
        box.append(times);
        if (shared && S.net.notes[shared]) box.append(h('p', { class: 'dep__note' }, noteText(shared)));
        if (shown.some((d) => d.est)) box.append(h('p', { class: 'dep__note' }, '≈ ' + t('plan.est')));
      } else {
        // look ahead for the first departure on a later day
        let found = null, loopOnly = all.length > 0;
        for (let k = 1; k <= 7 && !found; k++) {
          const day = addDays(when.date, k);
          if (!inFeed(day)) break;
          const every = departures(sid, day, 0).filter((x) => x.line === pr.line && x.dirId === pr.dir.id);
          const d = every.filter((x) => !x.dup);
          if (every.length) loopOnly = true;
          if (d.length) found = { day, t: d[0].t, est: d[0].est };
        }
        // nothing of its own in this direction: every bus here is already listed under the direction it carries on in
        if (!found && loopOnly) continue;
        box.append(h('p', { class: 'small muted', style: { marginTop: '4px' } }, t('stop.none') + ' ' + (found ? t('stop.first', { date: fmtDate(found.day), t: (found.est ? '≈' : '') + hm(found.t) }) : t('stop.noservice'))));
      }
      any = true;
      if (byTime) { rest.push({ box, side: s.s }); continue; }
      if (opHead) depBox.append(opHead);
      lastOp = op;
      depBox.append(box);
    }
    if (!any && !byTime) depBox.append(h('p', { class: 'empty' }, t('stop.noservice')));
  }
  if (byTime) {
    rows.sort((a, b) => a.d.t + (a.late || 0) - b.d.t - (b.late || 0) || a.d.t - b.d.t);
    const list = h('ul', { class: 'board' });
    for (const r of rows.slice(0, many)) {
      const d = r.d, real = d.t + (r.late || 0), wait = real - when.time;
      if (r.late !== null) anyLive = true;
      const sub = [r.side ? t('stop.side', { s: r.side }) : null, d.note && S.net.notes[d.note] ? noteText(d.note) : null].filter(Boolean).join(' · ');
      list.append(h('li', null, h('a', { class: 'board__row', href: '#/line/' + d.line + '?dir=' + d.dirId + '&t=' + d.start },
        h('span', { class: 'board__t num' }, (d.est ? '≈' : '') + hm(d.t) + (d.unc ? '?' : ''),
          r.late !== null ? h('small', { class: 'live' + (r.late > 0 ? ' live--late' : '') }, r.late > 0 ? t('rt.late', { n: r.late }) : r.late < 0 ? t('rt.early', { n: -r.late }) : t('rt.ontime')) : null),
        badge(d.line), h('span', { class: 'board__to' }, h('span', { lang: 'pt' }, r.to), sub ? h('small', null, sub) : null),
        !when.custom && wait >= 0 && wait < 60 ? h('span', { class: 'board__in num' }, t('stop.in', { n: wait })) : null)));
    }
    if (rows.length) depBox.append(list); else depBox.append(h('p', { class: 'empty' }, t('stop.none')));
    if (rows.length > many) depBox.append(h('p', { class: 'board__more' }, h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: () => { const at = many; many += 12; drawDeps(); const next = depBox.querySelectorAll('.board__row')[at]; if (next) next.focus({ preventScroll: true }); } }, t('stop.more', { n: rows.length - many }))));
    if (rows.some((r) => r.d.est)) depBox.append(h('p', { class: 'dep__note board__note' }, '≈ ' + t('plan.est')));
    for (const op of others.map((x) => x.ag)) if (rows.some((r) => r.op === op) && !(S.net.agencies[op] || {}).live) depBox.append(h('p', { class: 'dep__note board__note' }, agencyName(op) + ': ' + t('stop.nolive')));
    if (rest.length) depBox.append(h('h3', { class: 'listhead' }, t('stop.rest')), ...rest.map((x) => { if (x.side) x.box.querySelector('.dep__head').append(h('span', { class: 'chip' }, x.side)); return x.box; }));
  }
  if (anyLive) depBox.append(h('p', { class: 'dep__note dep__note--live' }, t('rt.stop.note', { t: clock(RT.tripsAt) })));
  for (const part of others) {
    if (dataCaveat(part.ag, when.date) === 'school') depBox.append(h('p', { class: 'dep__note dep__note--live' }, t('data.school', { op: agencyName(part.ag), date: fmtDateLong(ymd(S.net.agencies[part.ag].school_to)) })));
  }
  };
  redraw = drawDeps;
  drawDeps();
  if (live) {
    // redraw only when a delay shown on this page changes by a minute, not at every reading of the feed
    const codes = g.stops.map((sid) => S.net.stops[sid].c).filter(Boolean);
    const sig = () => codes.map((c) => RT.trips.filter((u) => c in u.delays).map((u) => u.line + '/' + u.start + '/' + Math.round(u.delays[c] / 60)).join(',')).join('|');
    let last = sig();
    setViewLive(() => { const now2 = sig(); if (now2 !== last) { last = now2; drawDeps(); } }, true);
  }
}
