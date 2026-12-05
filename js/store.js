// Data loading, preferences and the calendar logic (which timetable applies on which day).

export const S = {
  net: null,        // data/network.json
  places: [],       // data/places.json
  alerts: [],       // data/alerts.json
  lines: {},        // id -> data/lines/<id>.json (loaded on demand)
  lineMeta: {},     // id -> entry of net.lines
  stopByName: {},   // official name -> stop id
};

// ---------------------------------------------------------------- preferences (localStorage only, never cookies)
export const prefs = {
  get(key, def) {
    try { const v = localStorage.getItem('abb:' + key); return v === null ? def : JSON.parse(v); } catch (e) { return def; }
  },
  set(key, val) {
    try { localStorage.setItem('abb:' + key, JSON.stringify(val)); } catch (e) { /* private mode or storage full: ignore */ }
  },
};

export function favs() { const f = prefs.get('favs', []); return Array.isArray(f) ? f : []; }
export function isFav(gid) { return favs().includes(gid); }
export function toggleFav(gid) {
  const f = favs();
  const i = f.indexOf(gid);
  if (i >= 0) f.splice(i, 1); else f.push(gid);
  prefs.set('favs', f);
  return i < 0;
}

// ---------------------------------------------------------------- loading
async function getJSON(url) {
  const r = await fetch(url, { cache: 'no-cache' });
  if (!r.ok) throw new Error(url + ' ' + r.status);
  return r.json();
}

export async function loadCore() {
  const [net, places, alerts] = await Promise.all([
    getJSON('data/network.json'),
    getJSON('data/places.json').catch(() => ({ places: [] })),
    getJSON('data/alerts.json').catch(() => ({ alerts: [] })),
  ]);
  S.net = net;
  S.places = places.places || [];
  S.alerts = (alerts.alerts || []).filter((a) => a && a.id);
  for (const l of net.lines) S.lineMeta[l.id] = l;
  for (const id in net.stops) S.stopByName[net.stops[id].n] = id;
  for (const gid in net.groups) net.groups[gid].id = gid;
  buildNeighbours();
}

export async function loadLine(id) {
  if (!S.lines[id]) {
    const d = await getJSON('data/lines/' + encodeURIComponent(id) + '.json');
    for (const dir of d.dirs) {
      dir.line = id;
      dir.cum = cumulative(dir.shape);
    }
    S.lines[id] = d;
  }
  return S.lines[id];
}

export async function loadAllLines() {
  await Promise.all(S.net.lines.map((l) => loadLine(l.id)));
}

// ---------------------------------------------------------------- geometry
export function distM(lat1, lon1, lat2, lon2) {
  const r = 6371008.8, rad = Math.PI / 180;
  const p1 = lat1 * rad, p2 = lat2 * rad;
  const dp = p2 - p1, dl = (lon2 - lon1) * rad;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(h));
}

// Walking time = straight-line distance × 1.3 ÷ 80 m per minute, rounded up.
export function walkMin(straightM) {
  const w = S.net ? S.net.walk : { factor: 1.3, speed: 80 };
  return Math.ceil((straightM * w.factor) / w.speed);
}
export function walkDist(straightM) { return straightM * (S.net ? S.net.walk.factor : 1.3); }

function cumulative(shape) {
  const cum = [0];
  for (let i = 1; i < shape.length; i++) cum.push(cum[i - 1] + distM(shape[i - 1][0], shape[i - 1][1], shape[i][0], shape[i][1]));
  return cum;
}

// The part of a direction's path between two of its stops (by index in dir.stops).
export function shapeBetween(dir, i, j) {
  const a = S.net.stops[dir.stops[i]], b = S.net.stops[dir.stops[j]];
  const straight = [a, b].filter((s) => s && s.lat !== undefined).map((s) => [s.lat, s.lon]);
  if (!dir.shape || dir.shape.length < 2 || !a || !b || a.lat === undefined || b.lat === undefined) return straight;
  const pa = nearestOnShape(dir, a.lat, a.lon, 0);
  const pb = nearestOnShape(dir, b.lat, b.lon, pa.d);
  if (pb.d <= pa.d) return straight;
  const out = [pa.pt];
  for (let k = 0; k < dir.shape.length; k++) if (dir.cum[k] > pa.d && dir.cum[k] < pb.d) out.push(dir.shape[k]);
  out.push(pb.pt);
  return out;
}

function nearestOnShape(dir, lat, lon, minD) {
  let best = null;
  const kx = Math.cos((lat * Math.PI) / 180);
  for (let k = 0; k < dir.shape.length - 1; k++) {
    if (dir.cum[k + 1] < minD) continue;
    const [y1, x1] = dir.shape[k], [y2, x2] = dir.shape[k + 1];
    const dx = (x2 - x1) * kx, dy = y2 - y1;
    const l2 = dx * dx + dy * dy;
    let tt = l2 ? (((lon - x1) * kx) * dx + (lat - y1) * dy) / l2 : 0;
    tt = Math.max(0, Math.min(1, tt));
    const py = y1 + tt * (y2 - y1), px = x1 + tt * (x2 - x1);
    const d2 = ((lon - px) * kx) ** 2 + (lat - py) ** 2;
    const along = dir.cum[k] + tt * (dir.cum[k + 1] - dir.cum[k]);
    if (along < minD) continue;
    if (!best || d2 < best.d2) best = { d2, d: along, pt: [py, px] };
  }
  return best || { d: minD, pt: [lat, lon] };
}

// ---------------------------------------------------------------- stops
export const TRANSFER_MAX_WALK_M = 300;      // walking distance (straight line × 1.3)
let neighbours = {};

function buildNeighbours() {
  const ids = Object.keys(S.net.stops).filter((id) => S.net.stops[id].lat !== undefined);
  neighbours = {};
  for (const a of ids) neighbours[a] = [{ id: a, walk: 0, m: 0 }];
  for (let i = 0; i < ids.length; i++) {
    const A = S.net.stops[ids[i]];
    for (let j = i + 1; j < ids.length; j++) {
      const B = S.net.stops[ids[j]];
      if (Math.abs(A.lat - B.lat) > 0.004 || Math.abs(A.lon - B.lon) > 0.006) continue;
      const d = distM(A.lat, A.lon, B.lat, B.lon);
      if (walkDist(d) <= TRANSFER_MAX_WALK_M) {
        const w = walkMin(d);
        neighbours[ids[i]].push({ id: ids[j], walk: w, m: d });
        neighbours[ids[j]].push({ id: ids[i], walk: w, m: d });
      }
    }
  }
}
export function transferNeighbours(stopId) { return neighbours[stopId] || [{ id: stopId, walk: 0, m: 0 }]; }

export function stopsNear(lat, lon, maxStraightM) {
  const out = [];
  for (const id in S.net.stops) {
    const s = S.net.stops[id];
    if (s.lat === undefined) continue;
    const d = distM(lat, lon, s.lat, s.lon);
    if (d <= maxStraightM) out.push({ id, m: d, walk: walkMin(d) });
  }
  out.sort((a, b) => a.m - b.m);
  return out;
}

export function groupsNear(lat, lon, n) {
  const out = [];
  for (const gid in S.net.groups) {
    const g = S.net.groups[gid];
    let best = Infinity;
    for (const sid of g.stops) {
      const s = S.net.stops[sid];
      if (s.lat !== undefined) best = Math.min(best, distM(lat, lon, s.lat, s.lon));
    }
    if (best < Infinity) out.push({ g: gid, m: Math.round(best), min: walkMin(best) });
  }
  out.sort((a, b) => a.m - b.m);
  return out.slice(0, n);
}

export function fold(s) {
  return (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[ªº]/g, '').toLowerCase();
}

// ---------------------------------------------------------------- dates (always Aveiro local time)
export function lisbonNow() {
  const f = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Lisbon', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  const p = {};
  for (const part of f.formatToParts(new Date())) p[part.type] = part.value;
  return { date: `${p.year}-${p.month}-${p.day}`, minutes: (parseInt(p.hour, 10) % 24) * 60 + parseInt(p.minute, 10) };
}
export function addDays(dateStr, n) {
  const d = new Date(dateStr + 'T12:00:00Z');
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
export function weekday(dateStr) { return (new Date(dateStr + 'T12:00:00Z').getUTCDay() + 6) % 7; }   // 0 = Monday
const compact = (dateStr) => dateStr.replace(/-/g, '');
export function hm(minutes) {
  const m = ((minutes % 1440) + 1440) % 1440;
  return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
}
export function parseHM(s) { const m = /^(\d{1,2}):(\d{2})$/.exec(s || ''); return m ? parseInt(m[1], 10) * 60 + parseInt(m[2], 10) : null; }

export function inFeed(dateStr) {
  const c = compact(dateStr);
  return !S.net.feed.start || (c >= S.net.feed.start && c <= S.net.feed.end);
}
export function feedDates() {
  const f = (x) => (x ? `${x.slice(0, 4)}-${x.slice(4, 6)}-${x.slice(6, 8)}` : '');
  return { start: f(S.net.feed.start), end: f(S.net.feed.end) };
}

export function serviceRuns(sid, dateStr) {
  const s = S.net.services[sid];
  if (!s) return false;
  const c = compact(dateStr);
  if (s.add.includes(c)) return true;
  if (s.rem.includes(c)) return false;
  if (c < s.start || c > s.end) return false;
  return !!s.days[weekday(dateStr)];
}
const activeCache = {};
export function activeServices(dateStr) {
  if (!activeCache[dateStr]) {
    const set = new Set();
    for (const sid in S.net.services) if (serviceRuns(sid, dateStr)) set.add(sid);
    activeCache[dateStr] = set;
  }
  return activeCache[dateStr];
}
// Day types (timetable tables) in use on a date, e.g. ['WD_XAUG'].
export function activeGroups(dateStr) {
  const g = new Set();
  for (const sid of activeServices(dateStr)) g.add(S.net.services[sid].group);
  return [...g];
}
export function holidayOn(dateStr) { return S.net.holidays ? S.net.holidays[dateStr] : null; }

// ---------------------------------------------------------------- alerts
export function alertActive(a, dateStr) {
  if (a.from && dateStr < a.from) return false;
  if (a.until && dateStr > a.until) return false;
  return true;
}
export function alertsOn(dateStr) { return S.alerts.filter((a) => alertActive(a, dateStr)); }
export function alertsForLine(lineId, dateStr) { return alertsOn(dateStr).filter((a) => (a.lines || []).includes(lineId)); }
export function alertStopIds(a) {
  const out = new Set();
  const add = (name) => { const id = S.stopByName[name]; if (id) out.add(id); };
  (a.stops || []).forEach(add);
  const ns = a.stops_not_served || {};
  for (const l in ns) ns[l].forEach(add);
  return out;
}
export function alertsForGroup(gid, dateStr) {
  const g = S.net.groups[gid];
  if (!g) return [];
  return alertsOn(dateStr).filter((a) => { const ids = alertStopIds(a); return g.stops.some((s) => ids.has(s)); });
}
// lineId -> Set of stop ids that line does not serve while an alert is in force on that date
export function closedStops(dateStr) {
  const out = {};
  for (const a of alertsOn(dateStr)) {
    const ns = a.stops_not_served || {};
    for (const l in ns) {
      out[l] = out[l] || new Set();
      for (const name of ns[l]) { const id = S.stopByName[name]; if (id) out[l].add(id); }
    }
  }
  return out;
}

// ---------------------------------------------------------------- trips running on a date
// Returns [{line, dir, trip, t}] where t is the trip's times (minutes after midnight of dateStr; null = no call).
// Includes the after-midnight tail of the previous service day. Stops closed by an alert are removed.
const instCache = {};
export function tripsOn(dateStr) {
  if (instCache[dateStr]) return instCache[dateStr];
  const out = [];
  const today = activeServices(dateStr);
  const prev = addDays(dateStr, -1);
  const yesterday = activeServices(prev);
  const closedToday = closedStops(dateStr), closedPrev = closedStops(prev);
  for (const id in S.lines) {
    for (const dir of S.lines[id].dirs) {
      for (const trip of dir.trips) {
        if (today.has(trip.s)) out.push({ line: id, dir, trip, t: applyClosed(trip.t, dir, closedToday[id], 0) });
        if (yesterday.has(trip.s) && trip.t.some((x) => x !== null && x >= 1440)) {
          out.push({ line: id, dir, trip, t: applyClosed(trip.t, dir, closedPrev[id], -1440), prevDay: true });
        }
      }
    }
  }
  instCache[dateStr] = out;
  return out;
}
function applyClosed(times, dir, closed, off) {
  if (!closed && !off) return times;
  return times.map((x, i) => (x === null || (closed && closed.has(dir.stops[i])) ? null : x + off));
}
export function clearCaches() { for (const k in instCache) delete instCache[k]; }
