// Trip planner: direct trips and trips with one change, on the scheduled timetables.
import { S, tripsOn, transferNeighbours, stopsNear, distM, walkMin, walkDist, serviceRuns, addDays, agencyOf, HOME, wheelOk } from './store.js';

export const ACCESS_RADIUS_M = 800;        // straight line, around a place or your location
export const ACCESS_RADIUS_STOP_M = 350;   // straight line, other stops around a chosen stop
export const FAR_LIMIT_M = 3000;           // further than this from every stop: no plan
export const WALK_ONLY_MAX_M = 2500;       // straight line; offer "walk all the way" below this
export const TIGHT_MIN = 5;                // a change with less spare time than this is "tight"
export const LESS_WALK_M = 400;             // "Less walking": a trip with up to this much walking always stays in the list ...
const LESS_WALK_EXTRA_M = 200, LESS_WALK_WINDOW = 180;   // ... or up to this much more than the least walking found in the next three hours
const LIST_MAX = 8, CONNECT_WINDOW = 120;   // trips listed at a time ("Later trips" shows the next ones)

// Stops you can walk to from a chosen point. point = {kind:'stop', gid} or {kind:'place'|'geo', lat, lon}
export function accessFor(point) {
  const out = new Map();
  if (point.kind === 'stop') {
    const g = S.net.groups[point.gid];
    if (!g) return out;
    for (const id of g.stops) out.set(id, { walk: 0, m: 0 });
    if (g.lat !== undefined) {
      for (const n of stopsNear(g.lat, g.lon, ACCESS_RADIUS_STOP_M)) {
        if (out.has(n.id)) continue;
        // measure from the nearest stop of the group
        let m = Infinity;
        for (const id of g.stops) { const s = S.net.stops[id], o = S.net.stops[n.id]; if (s.lat !== undefined) m = Math.min(m, distM(s.lat, s.lon, o.lat, o.lon)); }
        out.set(n.id, { walk: Math.max(1, walkMin(m)), m });
      }
    }
    return out;
  }
  let near = stopsNear(point.lat, point.lon, ACCESS_RADIUS_M);
  if (near.length < 4) near = stopsNear(point.lat, point.lon, FAR_LIMIT_M).slice(0, 4);
  for (const n of near) out.set(n.id, { walk: n.walk, m: n.m });
  return out;
}

export function pointLatLon(point) {
  if (point.kind === 'stop') { const g = S.net.groups[point.gid]; return g && g.lat !== undefined ? [g.lat, g.lon] : null; }
  return point.lat !== undefined ? [point.lat, point.lon] : null;
}

function lowerBound(arr, t) {
  let lo = 0, hi = arr.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (arr[mid].t < t) lo = mid + 1; else hi = mid; }
  return lo;
}

// opts.direct: no trips with a change. opts.less: only the trips with the least walking (res.lessM: the most any of them asks for).
export function plan(from, to, dateStr, startMin, opts) {
  const direct = !!(opts && opts.direct), less = !!(opts && opts.less);
  const acc = accessFor(from), egr = accessFor(to);
  const res = { list: [], direct: [], transfer: [], walk: null, noAccess: acc.size === 0, noEgress: egr.size === 0 };

  const a = pointLatLon(from), b = pointLatLon(to);
  let walkOnlyMin = Infinity;
  if (a && b) {
    const m = distM(a[0], a[1], b[0], b[1]);
    if (m <= WALK_ONLY_MAX_M) {
      walkOnlyMin = walkMin(m);
      res.walk = { kind: 'walk', dep: startMin, arr: startMin + walkOnlyMin, dur: walkOnlyMin, m: Math.round(walkDist(m)) };
    }
  }
  if (!acc.size || !egr.size) return res;

  // opts.wheel: only the buses confirmed as wheelchair accessible
  const inst = opts && opts.wheel ? tripsOn(dateStr).filter((x) => wheelOk(agencyOf(x.line))) : tripsOn(dateStr);
  // egress table per running trip: best place to get off after each index
  const eg = new Array(inst.length);
  const deps = new Map();
  for (let x = 0; x < inst.length; x++) {
    const it = inst[x], st = it.dir.stops, tm = it.t;
    const e = new Array(st.length).fill(null);
    let cur = null;
    for (let j = st.length - 1; j >= 0; j--) {
      e[j] = cur;
      if (tm[j] === null) continue;
      const w = egr.get(st[j]);
      if (w) { const arr = tm[j] + w.walk; if (!cur || (less && w.m !== cur.m ? w.m < cur.m : arr <= cur.arr)) cur = { arr, j, walk: w.walk, m: w.m }; }
    }
    eg[x] = e;
    for (let i = 0; i < st.length - 1; i++) {
      if (tm[i] === null) continue;
      // a stop where nothing later is served on this trip is not a departure
      let later = false;
      for (let k = i + 1; k < st.length; k++) if (tm[k] !== null) { later = true; break; }
      if (!later) continue;
      let list = deps.get(st[i]);
      if (!list) deps.set(st[i], (list = []));
      list.push({ t: tm[i], x, i });
    }
  }
  for (const list of deps.values()) list.sort((p, q) => p.t - q.t);

  const directs = [], transfers = [];
  const onFoot = (c) => c.w1.m + c.w2.m + (c.nb ? c.nb.m : 0);          // metres walked, straight line
  const better = less ? (c, b) => (!b || Math.abs(onFoot(c) - onFoot(b)) < 1 ? betterTransfer(c, b) : onFoot(c) < onFoot(b)) : betterTransfer;
  for (let x = 0; x < inst.length; x++) {
    const it = inst[x], st = it.dir.stops, tm = it.t;
    let bestD = null, bestT = null;
    for (let i = 0; i < st.length - 1; i++) {
      if (tm[i] === null) continue;
      const w = acc.get(st[i]);
      if (!w) continue;
      const leave = tm[i] - w.walk;
      if (leave < startMin) continue;
      // direct
      const e = eg[x][i];
      if (e && st[e.j] !== st[i]) {
        const c = { x, i, j: e.j, dep: leave, arr: e.arr, w1: w, w2: e };
        // the same bus can be caught at several stops: take the one with the least walking, then the latest start
        if (!bestD || c.w1.walk < bestD.w1.walk || (c.w1.walk === bestD.w1.walk && (c.dep > bestD.dep || (c.dep === bestD.dep && c.arr < bestD.arr)))) bestD = c;
      }
      // one change
      if (direct) continue;
      for (let j = i + 1; j < st.length; j++) {
        if (tm[j] === null) continue;
        for (const nb of transferNeighbours(st[j])) {
          const list = deps.get(nb.id);
          if (!list) continue;
          const ready = tm[j] + nb.walk;
          for (let p = lowerBound(list, ready); p < list.length && list[p].t <= ready + CONNECT_WINDOW; p++) {
            const d2 = list[p];
            if (d2.x === x) continue;
            const y = inst[d2.x];
            if (y.line === it.line && y.dir === it.dir && y.t[i] !== null && y.t[i] >= tm[i]) continue;   // just the next bus of the same line
            const e2 = eg[d2.x][d2.i];
            if (!e2) continue;
            const c = { x, i, j, nb, y: d2.x, m: d2.i, n: e2.j, dep: leave, arr: e2.arr, w1: w, w2: e2, t2: d2.t, margin: d2.t - ready };
            if (better(c, bestT)) bestT = c;
          }
        }
      }
    }
    if (bestD) directs.push(bestD);
    if (bestT) transfers.push(bestT);
  }

  // Every bus is offered, in the order the buses leave: a slower bus, or one that takes longer than walking, is still
  // a choice (rain, luggage, tired legs). Only three things are left out, because they add nothing:
  //  - the same bus listed twice (the timetables print a terminal loop in both tables);
  //  - a trip with a change when a direct bus leaves no earlier and arrives no later;
  //  - of several first buses that all catch the same last bus, every one but the latest.
  const key2 = (c) => [inst[c.x].line, c.dep, c.arr, inst[c.x].dir.stops[c.i], c.y === undefined ? inst[c.x].dir.stops[c.j] : c.y + '/' + c.n].join('|');
  const once = (list) => { const seen = new Set(); return list.filter((c) => { const k = key2(c); if (seen.has(k)) return false; seen.add(k); return true; }); };
  const D = once(uniq(directs));
  let T = once(uniq(transfers)).filter((c) => !D.some((o) => o.dep >= c.dep && o.arr <= c.arr && (!less || onFoot(o) <= onFoot(c))));
  const byLast = new Map();
  for (const c of T) {
    const k = c.y + '|' + c.n, cur = byLast.get(k);
    if (!cur || (less && Math.abs(onFoot(c) - onFoot(cur)) >= 1 ? onFoot(c) < onFoot(cur) : c.dep > cur.dep || (c.dep === cur.dep && betterTransfer(c, cur)))) byLast.set(k, c);
  }
  T = [...byLast.values()];
  let all = [...D, ...T].sort((p, q) => p.dep - q.dep || p.arr - q.arr || (p.y === undefined ? -1 : 1));
  if (less && all.length) {
    const soon = all.filter((c) => c.dep <= startMin + LESS_WALK_WINDOW);
    const least = Math.min(...(soon.length ? soon : all).map((c) => walkDist(onFoot(c))));
    const most = Math.max(LESS_WALK_M, least + LESS_WALK_EXTRA_M);
    all = all.filter((c) => walkDist(onFoot(c)) <= most);
    res.lessM = Math.ceil(most / 50) * 50;
  }
  let n = Math.min(LIST_MAX, all.length);
  while (n < all.length && all[n].dep === all[n - 1].dep) n++;          // never cut between trips that leave together
  res.more = all.length > n;
  res.list = all.slice(0, n).map((c) => (c.y === undefined ? buildDirect(c, inst, from, to) : buildTransfer(c, inst, deps, eg)));
  res.direct = res.list.filter((x) => x.kind === 'direct');
  res.transfer = res.list.filter((x) => x.kind === 'transfer');
  return res;
}

function sameRide(o, c) { return o.x === c.x && o.y === c.y && o.i === c.i && o.j === c.j; }
function uniq(list) {
  const seen = new Set();
  return list.filter((c) => { const k = [c.x, c.i, c.j, c.y, c.m, c.n].join('|'); if (seen.has(k)) return false; seen.add(k); return true; });
}

function betterTransfer(c, b) {
  if (!b) return true;
  if (c.arr !== b.arr) return c.arr < b.arr;
  if (c.w1.walk !== b.w1.walk) return c.w1.walk < b.w1.walk;      // same first bus: board where the walk is shortest
  if (c.dep !== b.dep) return c.dep > b.dep;
  if ((c.nb.walk === 0) !== (b.nb.walk === 0)) return c.nb.walk === 0;
  if (c.margin !== b.margin) return c.margin > b.margin;
  return c.j < b.j;
}

function ride(it, i, j) {
  const st = it.dir.stops, meta = S.lineMeta[it.line];
  const dmeta = meta.dirs.find((d) => d.id === it.dir.id) || {};
  const calls = [];
  for (let k = i; k <= j; k++) if (it.t[k] !== null) calls.push({ k, id: st[k], t: it.t[k], est: !it.dir.timed[k], unc: !!(it.trip.u && it.trip.u.includes(k)) });
  const ag = agencyOf(it.line);
  let headsign = dmeta.headsign || '';
  if (ag !== HOME) {
    // BusWay trips of one direction end in different places: say where this one ends
    let last = st.length - 1;
    while (last > j && it.t[last] === null) last--;
    const end = S.net.stops[st[last]];
    if (end) headsign = (S.net.groups[end.g] || {}).n || end.n;
  }
  // what the live feed needs to recognise this bus: the first stop of its trip and when it leaves there
  const f0 = it.t.findIndex((x) => x !== null);
  return {
    start: it.prevDay ? undefined : it.t[f0], first: st[f0],
    type: 'ride', line: it.line, ag, dir: it.dir, headsign, from: st[i], to: st[j], i, j, t: it.t,
    dep: it.t[i], arr: it.t[j], calls, service: it.trip.s, note: S.net.services[it.trip.s] ? S.net.services[it.trip.s].note : '',
    estDep: !it.dir.timed[i], estArr: !it.dir.timed[j],
  };
}

function buildDirect(c, inst) {
  const it = inst[c.x];
  const legs = [];
  if (c.w1.walk > 0) legs.push({ type: 'walk', min: c.w1.walk, m: Math.round(walkDist(c.w1.m)), toStop: it.dir.stops[c.i], end: 'start' });
  legs.push(ride(it, c.i, c.j));
  if (c.w2.walk > 0) legs.push({ type: 'walk', min: c.w2.walk, m: Math.round(walkDist(c.w2.m)), fromStop: it.dir.stops[c.j], end: 'finish' });
  return { kind: 'direct', dep: c.dep, arr: c.arr, dur: c.arr - c.dep, legs };
}

function buildTransfer(c, inst, deps, eg) {
  const x = inst[c.x], y = inst[c.y];
  const legs = [];
  if (c.w1.walk > 0) legs.push({ type: 'walk', min: c.w1.walk, m: Math.round(walkDist(c.w1.m)), toStop: x.dir.stops[c.i], end: 'start' });
  legs.push(ride(x, c.i, c.j));
  // at: where you get off; to: where you board the next bus (the same stop, the other side of the road, or a walk away);
  // walk: minutes to get there; wait: minutes between the two buses; margin: minutes to spare after the walk
  const tr = { type: 'change', at: x.dir.stops[c.j], to: y.dir.stops[c.m], walk: c.nb.walk, m: Math.round(walkDist(c.nb.m)), wait: c.t2 - x.t[c.j], margin: c.margin, tight: c.margin < TIGHT_MIN,
    line: y.line, arr: x.t[c.j], dep: c.t2 };
  if (tr.tight) {
    // the next way onward from here if this connection is missed
    let best = null;
    for (const nb of transferNeighbours(x.dir.stops[c.j])) {
      const list = deps.get(nb.id);
      if (!list) continue;
      for (let p = lowerBound(list, c.t2 + 1 - (nb.walk ? 0 : 0)); p < list.length; p++) {
        const d2 = list[p];
        if (d2.x === c.x || d2.x === c.y || d2.t < x.t[c.j] + nb.walk + TIGHT_MIN) continue;
        const e2 = eg[d2.x][d2.i];
        if (!e2) continue;
        if (!best || e2.arr < best.arr) best = { line: inst[d2.x].line, t: d2.t, arr: e2.arr, stop: nb.id };
        if (best && d2.t > best.t + 60) break;
      }
    }
    tr.next = best;
  }
  legs.push(tr);
  legs.push(ride(y, c.m, c.n));
  if (c.w2.walk > 0) legs.push({ type: 'walk', min: c.w2.walk, m: Math.round(walkDist(c.w2.m)), fromStop: y.dir.stops[c.n], end: 'finish' });
  return { kind: 'transfer', dep: c.dep, arr: c.arr, dur: c.arr - c.dep, legs };
}

// The timetables print a terminal loop twice: at the end of the outward table and at the start of the return
// table. It is one bus. trip.x = [stop index, [direction index, trip index], ...] says that from that stop on
// this trip is the start of the trip(s) listed. True when that onward trip runs on the same day, so the call
// would otherwise be listed twice.
function sameBusGoesOn(it, i, dateStr) {
  const x = it.trip.x;
  if (!x || i < x[0]) return false;
  const day = it.prevDay ? addDays(dateStr, -1) : dateStr;
  const dirs = S.lines[it.line] ? S.lines[it.line].dirs : [];
  for (let k = 1; k < x.length; k++) {
    const next = dirs[x[k][0]] && dirs[x[k][0]].trips[x[k][1]];
    if (next && serviceRuns(next.s, day)) return true;
  }
  return false;
}

// Next departures from one stop on a date: [{line, dirId, t, est, note, endStop, unc, dup}] sorted by time.
// dup: the same bus is also listed under the direction it carries on in (see above); show it once.
export function departures(stopId, dateStr, fromMin) {
  const out = [];
  for (const it of tripsOn(dateStr)) {
    const st = it.dir.stops;
    for (let i = 0; i < st.length; i++) {
      if (st[i] !== stopId || it.t[i] === null || it.t[i] < fromMin) continue;
      let later = false;
      for (let k = i + 1; k < st.length; k++) if (it.t[k] !== null) { later = true; break; }
      if (!later) continue;
      let last = st.length - 1;
      while (last > i && it.t[last] === null) last--;
      const f0 = it.t.findIndex((x) => x !== null);
      out.push({ line: it.line, dirId: it.dir.id, stop: stopId, start: it.t[f0], first: st[f0], t: it.t[i], est: !it.dir.timed[i], note: (S.net.services[it.trip.s] || {}).note || '', endStop: st[last], unc: !!(it.trip.u && it.trip.u.includes(i)),
        dup: sameBusGoesOn(it, i, dateStr) });
    }
  }
  out.sort((p, q) => p.t - q.t);
  return out;
}
