// Line list and the line page (stop diagram + timetable in one table).
import { t, tr } from '../i18n.js';
import { S, loadLine, lisbonNow, hm, activeGroups, alertsOn, alertsForLine, generalAlerts, closedStops, serviceRuns, agencies, agencyName, agencyOf, HOME, wheelOk } from '../store.js';
import { h, icon, badge, fmtDate, fmtDateLong, alertBox, setTitle, groupText, noteText, zoneText, fmtMonth } from '../ui.js';
import { setting, setSetting } from '../settings.js';
import * as M from '../mapview.js';
import { RT, setViewLive, liveOn, clock } from '../realtime.js';

export function linesView(root) {
  setTitle(t('lines.title'));
  const today = lisbonNow().date;
  root.append(h('div', { class: 'sec' }, h('h1', { class: 'h1' }, t('lines.title')), h('p', { class: 'sub' }, t('lines.sub'))));
  // New interface: every line number at the top, one tap away; the full list follows as in the Classic one
  if (setting.ui() === 'new') root.append(h('nav', { class: 'numgrid', 'aria-label': t('lines.quick') }, S.net.lines.map((l) => h('a', { href: '#/line/' + l.id, title: l.name }, badge(l.id)))));
  const alerts = alertsOn(today);
  // on the list the alert is one line that leads to the affected line's page, where the full text is
  for (const a of alerts) {
    const box = alertBox(a, true);
    const first = (a.lines || [])[0];
    if (first) box.append(h('p', { class: 'alert__meta' }, h('a', { class: 'solo', href: '#/line/' + encodeURIComponent(first) }, t('alert.details'))));
    root.append(box);
  }
  // one list for each operator: Aveirobus first, BusWay below
  for (const ag of agencies()) {
    const lines = S.net.lines.filter((l) => (l.ag || HOME) === ag);
    if (!lines.length) continue;
    root.append(h('h2', { class: 'listhead listhead--op' }, h('span', null, agencyName(ag)), h('span', { class: 'listhead__sub' }, t(ag === HOME ? 'lines.sub.home' : 'lines.sub.other'))));
    const ul = h('ul', { class: 'list' });
    for (const l of lines) {
      const has = alerts.some((a) => (a.lines || []).includes(l.id));
      ul.append(h('li', null, h('a', { class: 'item', href: '#/line/' + l.id },
        badge(l.id),
        h('span', { class: 'item__main' }, h('span', { class: 'item__title', lang: 'pt' }, l.name), l.valid_from ? h('span', { class: 'item__sub', style: { display: 'block' } }, t('lines.valid', { date: fmtDateLong(l.valid_from) })) : null),
        h('span', { class: 'item__end' }, has ? h('span', { class: 'chip chip--warn' }, t('alert.label')) : null, icon('chev')))));
    }
    root.append(ul);
    if (ag !== HOME) root.append(h('p', { class: 'sec small muted' }, t('lines.other.note', { op: agencyName(ag) })));
  }
  M.resetView();
  M.showNetwork(true);
}

export async function lineView(root, id, q) {
  const meta = S.lineMeta[id];
  if (!meta) { root.append(h('p', { class: 'empty' }, t('line.notfound'))); return; }
  const ag = agencyOf(id), own = ag === HOME, op = S.net.agencies[ag] || {};
  setTitle((meta.mode === 'ferry' ? '' : ((own ? '' : agencyName(ag) + ' ') + t('nav.lines') + ' ')) + meta.short);
  const data = await loadLine(id);
  const now = lisbonNow();
  let dirId = q.dir !== undefined && data.dirs.some((d) => String(d.id) === q.dir) ? parseInt(q.dir, 10) : data.dirs[0].id;
  const todays = activeGroups(now.date).filter((g) => meta.groups.includes(g));
  let group = q.g && meta.groups.includes(q.g) ? q.g : (todays[0] || meta.groups[0]);

  root.append(h('div', { class: 'sec', style: { paddingBottom: '0', borderBottom: '0' } }, h('a', { class: 'back', href: '#/lines' }, icon('back'), t('nav.lines'))));
  const head = h('div', { class: 'linehead', style: { '--c': meta.color } },
    h('div', { class: 'linehead__row' }, badge(id, true), h('div', null, h('h1', { class: 'linehead__name', lang: 'pt' }, meta.name),
      own ? null : h('p', { class: 'sub' }, agencyName(ag)),
      meta.valid_from ? h('p', { class: 'sub' }, t('lines.valid', { date: fmtDateLong(meta.valid_from) })) : null)));
  root.append(head);
  root.append(h('p', { class: 'accessline accessline--sec small' + (wheelOk(ag) ? '' : ' accessline--no') }, icon('wheel'), h('span', null, t(!wheelOk(ag) ? 'access.other' : meta.mode === 'ferry' ? 'access.ferry' : 'access.line', { op: agencyName(ag) }) + ' ', h('a', { href: '#/about?s=access' }, t('access.more')))));
  if (!op.live) root.append(h('p', { class: 'livecount' }, t('line.nolive', { op: agencyName(ag) })));
  if (liveOn() && op.live && meta.mode !== 'ferry') {
    const liveP = h('p', { class: 'livecount', hidden: true });
    const showLive = () => {
      const n = RT.vehicles.filter((v) => v.line === id).length;
      liveP.hidden = !RT.vehiclesAt;
      const text = RT.vehiclesAt ? t('rt.line.count', { n, t: clock(RT.vehiclesAt) }) : '';
      if (liveP.textContent !== text) liveP.textContent = text;
    };
    showLive();
    setViewLive(showLive, false);
    root.append(liveP);
  }
  for (const a of alertsForLine(id, now.date).concat(generalAlerts(now.date, [ag]))) root.append(alertBox(a, setting.ui() === 'new' ? 'fold' : undefined));      // only its own operator's notices

  const controls = h('div', { class: 'sec stack' });
  const body = h('div');
  root.append(controls, body);

  let bus = null;                 // route view: which bus of the day (index), null = the next one
  let wanted = q.t !== undefined ? parseInt(q.t, 10) : null;      // or the one that starts at this minute (a link from a stop's departures)

  function setHash() { history.replaceState(null, '', '#/line/' + id + '?dir=' + dirId + '&g=' + group); }

  function draw() {
    controls.textContent = '';
    body.textContent = '';
    // direction
    const dirPick = h('div', { class: 'pick pick--stack', role: 'group', 'aria-label': t('line.direction') });
    for (const d of meta.dirs) {
      dirPick.append(h('button', { type: 'button', 'aria-pressed': String(d.id === dirId), onclick: () => { dirId = d.id; bus = null; setHash(); draw(); } }, t('line.to', { x: d.headsign })));
    }
    if (meta.dirs.length > 1) controls.append(h('div', null, h('p', { class: 'field__label' }, t('line.direction')), dirPick));
    // day type
    const dayPick = h('div', { class: 'pick', role: 'group', 'aria-label': t('line.daytype') });
    for (const g of meta.groups) {
      const isToday = todays.includes(g);
      dayPick.append(h('button', { type: 'button', 'aria-pressed': String(g === group), onclick: () => { group = g; bus = null; setHash(); draw(); } },
        groupText(g), isToday ? h('span', { class: 'small', style: { fontWeight: '500' } }, ' (' + t('line.today') + ')') : null));
    }
    controls.append(h('div', null, h('p', { class: 'field__label' }, t('line.daytype')), dayPick));

    // one bus from stop to stop, or the whole timetable
    const viewPick = h('div', { class: 'pick', role: 'group', 'aria-label': t('line.view') });
    for (const v of ['route', 'table']) viewPick.append(h('button', { type: 'button', 'aria-pressed': String(setting.lineview() === v), onclick: () => { setSetting('lineview', v); draw(); } }, t('line.v.' + v)));
    controls.append(viewPick);

    const dir = data.dirs.find((d) => d.id === dirId);
    body.append(timetable(dir, group));
    M.showLine(data, meta, dirId);
  }

  function timetable(dir, grp) {
    const frag = document.createDocumentFragment();
    // one column per printed timetable column (trips that differ only by footnote are merged back)
    const cols = [];
    const byKey = new Map();
    for (const trip of dir.trips) {
      const svc = S.net.services[trip.s];
      if (!svc || svc.group !== grp || svc.start === svc.end) continue;      // a one-day timetable is shown by the planner and the stop pages, not here
      const key = trip.c || ('#' + cols.length);
      let col = byKey.get(key);
      if (!col) { col = { trips: [], key }; byKey.set(key, col); cols.push(col); }
      col.trips.push(trip);
    }
    if (!cols.length) { frag.append(h('p', { class: 'empty' }, t('line.notrips'))); return frag; }
    const used = new Set();
    for (const col of cols) {
      // the fullest variant gives the cell values; a cell missing from another variant gets that footnote
      col.trips.sort((a, b) => b.t.filter((x) => x !== null).length - a.t.filter((x) => x !== null).length);
      const full = col.trips[0];
      col.t = full.t;
      col.u = full.u || [];
      const fullNote = S.net.services[full.s].note;
      col.note = col.trips.length === 1 ? fullNote : '';
      col.cellNote = col.t.map((x, i) => (x !== null && col.trips.length > 1 && col.trips.slice(1).some((o) => o.t[i] === null) ? fullNote : ''));
      col.cellNote.forEach((n) => n && used.add(n));
      col.first = Math.min(...col.t.filter((x) => x !== null));
      col.k = (col.trips.find((x) => x.k) || {}).k || '';
    }
    // a footnote shared by every column belongs to the whole table: explain it once, without marks
    const tableNote = cols.every((c) => c.note && c.note === cols[0].note) ? cols[0].note : '';
    for (const col of cols) { if (tableNote) col.note = ''; else if (col.note) used.add(col.note); }
    cols.sort((a, b) => colOrder(a.key) - colOrder(b.key));

    // next departure today (only when today's timetable is showing)
    let nextCol = -1;
    if (todays.includes(grp)) {
      const runs = (col) => col.trips.some((tr2) => serviceRuns(tr2.s, now.date));
      let best = Infinity;
      cols.forEach((col, k) => {
        if (!runs(col)) return;
        if (col.first >= now.minutes && col.first < best) { best = col.first; nextCol = k; }
      });
    }
    const anyUnc = cols.some((c) => c.u.length);
    const closed = (closedStops(now.date)[id]) || new Set();
    const noteMark = {};
    [...used].forEach((n, k) => { noteMark[n] = 'abcdefgh'[k]; });

    if (setting.lineview() === 'route') frag.append(routeView(dir, cols, { nextCol, closed, noteMark, tableNote, today: todays.includes(grp) }));
    else {
    const table = h('table', { class: 'tt', style: { '--c': meta.color } });
    const thead = h('thead', null, h('tr', null, h('th', { class: 'tt__stop', scope: 'col' }, t('line.stop')),
      cols.map((col, k) => h('th', { scope: 'col', class: k === nextCol ? 'is-next' : null }, k === nextCol ? t('line.next') : '', col.note ? h('sup', null, noteMark[col.note]) : null,
        col.k ? h('span', { class: 'tt__dot', title: t('line.connects', { line: col.k }) }, '●') : null))));
    const tbody = h('tbody');
    let zone = null;
    dir.stops.forEach((sid, i) => {
      const s = S.net.stops[sid];
      if (!cols.some((c) => c.t[i] !== null)) return;         // never served on this day type
      if (own && s.z && s.z !== zone) {
        zone = s.z;
        tbody.append(h('tr', { class: 'tt__zone' }, h('td', { class: 'tt__stop' }, zoneLabel(s.z)), h('td', { colspan: cols.length })));
      }
      const est = !dir.timed[i];
      const tr1 = h('tr', { class: (est ? 'is-est' : '') + (closed.has(sid) ? ' is-closed' : '') });
      tr1.append(h('th', { class: 'tt__stop', scope: 'row' }, h('a', { href: '#/stop/' + s.g, title: s.n },
        h('span', { class: 'tt__name', lang: 'pt' }, s.n))));
      cols.forEach((col, k) => {
        const v = col.t[i];
        const td = h('td', { class: (k === nextCol ? 'is-next' : '') + (v === null ? ' is-off' : '') });
        if (v === null) td.append('–');
        else {
          td.append((est ? '≈' : '') + hm(v) + (col.u.includes(i) ? '?' : ''));
          if (col.cellNote[i]) td.append(h('sup', null, noteMark[col.cellNote[i]]));
        }
        tr1.append(td);
      });
      tbody.append(tr1);
    });
    table.append(thead, tbody);
    const wrap = h('div', { class: 'tt-wrap', tabindex: '0', role: 'region', 'aria-label': meta.name + ', ' + groupText(grp) }, table);
    frag.append(wrap);
    if (nextCol > 2) requestAnimationFrame(() => { const th = thead.querySelectorAll('th')[nextCol]; if (th) wrap.scrollLeft = Math.max(0, th.offsetLeft - 200); });
    }

    const legend = h('ul', { class: 'legend' });
    if (tableNote && S.net.notes[tableNote]) legend.append(h('li', null, noteText(tableNote)));
    for (const n of used) {
      const note = S.net.notes[n];
      if (note) legend.append(h('li', null, h('b', null, noteMark[n] + ' '), noteText(n)));
    }
    if (dir.timed.includes(0)) legend.append(h('li', null, t('line.legend.est')));
    if (!own) {
      // what the other operator's data is, how far it goes, and the days with a timetable of their own
      const ymd = (x) => (x && x.length === 8 ? x.slice(0, 4) + '-' + x.slice(4, 6) + '-' + x.slice(6, 8) : x);
      legend.append(h('li', null, t('line.legend.other', { op: agencyName(ag), date: fmtDateLong(ymd((op.data || {}).version)) })));
      const seasonal = [...used].concat(tableNote ? [tableNote] : []).some((n) => S.net.notes[n] && ['PE', 'FE'].includes(S.net.notes[n].bw));
      if (seasonal && op.school_to) legend.append(h('li', null, t('line.legend.school', { op: agencyName(ag), date: fmtDateLong(ymd(op.school_to)) })));
      const oneDay = [...new Set(dir.trips.map((x) => S.net.services[x.s]).filter((v) => v && v.start === v.end && ymd(v.start) >= now.date).map((v) => v.start))].sort();
      if (oneDay.length) legend.append(h('li', null, t('line.legend.oneday', { dates: oneDay.map((d) => fmtDate(ymd(d))).join(', ') })));
    }
    const on = cols.map((c) => c.trips.find((x) => x.x)).find(Boolean);
    if (on) {
      const next = data.dirs[on.x[1][0]];
      const nm = next && meta.dirs.find((d) => d.id === next.id);
      if (nm) legend.append(h('li', null, t('line.legend.continues', { x: nm.headsign })));
    }
    if (cols.some((c) => c.t.includes(null))) legend.append(h('li', null, t('line.legend.dash')));
    if (anyUnc) legend.append(h('li', null, t('line.legend.uncertain')));
    if (closed.size) legend.append(h('li', null, t('line.legend.closed')));
    const mapped = own ? [...new Set(dir.stops.filter((sid) => S.net.stops[sid].zt).map((sid) => S.net.groups[S.net.stops[sid].g].n))] : [];
    if (mapped.length) {
      const one = S.net.stops[dir.stops.find((sid) => S.net.stops[sid].zt)];
      legend.append(h('li', null, t('line.legend.zonemap', { x: mapped.join(', '), a: one.z.slice(1), b: one.zt.slice(1), date: fmtMonth(S.net.zones && S.net.zones.map) })));
    }
    const unclear = !own ? [] : [...new Set(dir.stops.filter((sid) => S.net.stops[sid].zq).map((sid) => S.net.groups[S.net.stops[sid].g].n))];
    if (unclear.length) {
      const one = S.net.stops[dir.stops.find((sid) => S.net.stops[sid].zq)];
      legend.append(h('li', null, t('line.legend.zone', { x: unclear.join(', '), a: one.z.slice(1), b: one.zq.slice(1), date: fmtMonth(S.net.zones && S.net.zones.map) })));
    }
    const links2 = [...new Set(cols.map((c) => c.k).filter(Boolean))];
    for (const ln of links2) legend.append(h('li', null, h('b', null, '● '), t('line.connects', { line: ln })));
    for (const info of (meta.info || []).filter((x) => !(links2.length && tr(x).startsWith('●')))) legend.append(h('li', null, tr(info)));
    frag.append(legend);

    const links = h('div', { class: 'sec stack small' });
    if (meta.mode === 'ferry') {
      const bus = S.net.lines.find((l) => l.ag && l.ag !== HOME && l.short === '36');
      links.append(h('p', null, t('line.ferry.note') + ' ', bus ? h('a', { href: '#/line/' + bus.id }, t('line.ferry.link')) : h('a', { href: 'https://busway-cira.pt/', target: '_blank', rel: 'noopener' }, 'busway-cira.pt')));
      links.append(h('p', null, t('line.ferry.weather')));
    }
    if (meta.validity) links.append(h('p', { class: 'muted', lang: 'pt' }, meta.validity));
    links.append(h('p', null, h('a', { class: 'solo', href: '#/fares' }, t('line.fares'))));
    if (own) links.append(h('p', null, h('a', { class: 'solo', href: 'https://www.aveirobus.pt/', target: '_blank', rel: 'noopener' }, t('line.official'))));
    else links.append(h('p', null, h('a', { class: 'solo', href: op.url || 'https://busway-cira.pt/', target: '_blank', rel: 'noopener' }, t('line.official.other', { site: (op.url || '').replace(/^https?:\/\/(www\.)?/, '').replace(/\/.*$/, '') }))));
    frag.append(links);
    return frag;
  }

  // One bus from its first stop to its last, with buttons to the one before and the one after.
  function routeView(dir, cols, o) {
    if (wanted !== null) { const k = cols.findIndex((c) => c.first === wanted); if (k >= 0) bus = k; wanted = null; }
    if (bus === null || bus >= cols.length) bus = o.nextCol >= 0 ? o.nextCol : 0;
    const box = h('div', { class: 'route', style: { '--c': own ? meta.color : 'var(--text)' } });
    const paint = (focus) => {
      box.textContent = '';
      const col = cols[bus];
      const at = dir.stops.map((_, i) => i).filter((i) => col.t[i] !== null);
      const time = (i) => (dir.timed[i] ? '' : '≈') + hm(col.t[i]) + (col.u.includes(i) ? '?' : '');
      const step = (n, label, ic) => h('button', { type: 'button', class: 'fav route__step', disabled: !cols[bus + n], 'aria-label': t(label), title: t(label), onclick: () => { bus += n; paint(n); } }, icon(ic));
      box.append(h('div', { class: 'route__head' }, step(-1, 'line.earlier', 'back'),
        h('p', { class: 'route__bus', 'aria-live': 'polite' }, h('b', { class: 'num' }, time(at[0]) + ' – ' + time(at[at.length - 1])),
          h('span', null, bus === o.nextCol ? h('span', { class: 'tag tag--next' }, t('line.next')) : null, t('line.bus', { k: bus + 1, n: cols.length }))),
        step(1, 'line.later', 'chev')));
      const note = o.tableNote || col.note;
      if (note && S.net.notes[note]) box.append(h('p', { class: 'route__note small' }, noteText(note)));
      const list = h('ol', { class: 'route__stops' });
      let zone = null;
      for (const i of at) {
        const s = S.net.stops[dir.stops[i]];
        const fresh = own && s.z && s.z !== zone;
        if (fresh) zone = s.z;
        const past = o.today && col.trips.some((x) => serviceRuns(x.s, now.date)) && col.t[i] < now.minutes;
        list.append(h('li', { class: (past ? 'is-past' : '') + (o.closed.has(dir.stops[i]) ? ' is-closed' : '') },
          h('span', { class: 'route__t num' }, time(i), col.cellNote[i] ? h('sup', null, o.noteMark[col.cellNote[i]]) : null), h('span', { class: 'route__dot', 'aria-hidden': 'true' }),
          h('a', { class: 'route__n', href: '#/stop/' + s.g, lang: 'pt' }, s.n), fresh ? h('span', { class: 'chip' }, zoneLabel(s.z)) : null));
      }
      box.append(list);
      if (focus) { const b = box.querySelectorAll('.route__step')[focus < 0 ? 0 : 1]; (b.disabled ? box.querySelectorAll('.route__step')[focus < 0 ? 1 : 0] : b).focus({ preventScroll: true }); }
    };
    paint(0);
    return box;
  }

  draw();
}

function colOrder(key) { const m = /:(\d+)$/.exec(key); return m ? parseInt(m[1], 10) : 1e6; }
export function zoneLabel(z) { return zoneText({ z }); }
