// Data loading, preferences and the calendar logic (which timetable applies on which day).

export const S = {
  net: null,        // data/network.json
  places: [],       // data/places.json
  alerts: [],       // data/alerts.json
  fares: null,      // data/fares.json: the two operators' fare tables (null when the file is missing)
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
  const [net, places, alerts, fares] = await Promise.all([
    getJSON('data/network.json'),
    getJSON('data/places.json').catch(() => ({ places: [] })),
    getJSON('data/alerts.json').catch(() => ({ alerts: [] })),
    getJSON('data/fares.json').catch(() => null),
  ]);
  S.net = net;
  S.fares = fares;
  if (!net.agencies) net.agencies = { AVEIROBUS: { name: (net.agency || {}).name || 'Aveirobus', url: (net.agency || {}).url || '', live: 1 } };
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
      dir.segs = dir.segs || {};
    }
    S.lines[id] = d;
  }
  return S.lines[id];
}

export async function loadAllLines() {
  await Promise.all(S.net.lines.map((l) => loadLine(l.id)));
}

// ---------------------------------------------------------------- operators
// The site carries two operators. Aveirobus (city buses and the ferry) always comes first; BusWay (regional buses) second.
// Each has its own tickets, and only Aveirobus has live bus positions.
export const HOME = 'AVEIROBUS';
export function agencyOf(lineId) { const m = S.lineMeta[lineId]; return (m && m.ag) || HOME; }
export function agencies() { return Object.keys(S.net.agencies); }
export function agencyName(id) { const a = S.net.agencies[id]; return a ? a.name : id; }
// Is every vehicle of this operator confirmed as wheelchair accessible (data/source/accessibility.json)?
export function wheelOk(ag) { const a = S.net.agencies[ag]; return !!(a && a.wheel); }
// A stop's lines, grouped by operator in the site's order: [{ag, lines: [ids]}]. Takes one stop id or a list of them.
export function linesByAgency(stopIds) {
  const ids = [].concat(stopIds);
  const out = [];
  for (const ag of agencies()) {
    const lines = S.net.lines.filter((l) => (l.ag || HOME) === ag && ids.some((sid) => S.net.stops[sid] && S.net.stops[sid].l.includes(l.id))).map((l) => l.id);
    if (lines.length) out.push({ ag, lines });
  }
  return out;
}
// Is this a stop that only the second operator uses (no Aveirobus line, so no Aveirobus fare zone)?
export function otherOnly(stop) { return !stop.z && !stop.l.some((id) => agencyOf(id) === HOME); }
// What the planner and the stop pages should say about another operator's data on a date, or null:
//  'school'  the data no longer says which school-period trips run on that date (some buses may be missing)
export function dataCaveat(ag, dateStr) {
  const a = S.net.agencies[ag];
  if (!a || !a.school_to) return null;
  return dateStr.replace(/-/g, '') > a.school_to ? 'school' : null;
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

// The route is stored as stretches between two consecutive calls: dir.segs['i-j'] is the road from stop i to
// stop j (indices in dir.stops). A stretch the data does not have is drawn as a straight line between the stops.
function stretch(dir, a, b) {
  const seg = dir.segs[a + '-' + b];
  if (seg && seg.length > 1) return seg;
  return [a, b].map((k) => S.net.stops[dir.stops[k]]).filter((s) => s && s.lat !== undefined).map((s) => [s.lat, s.lon]);
}

// The route between two stops of a direction (by index in dir.stops), for a trip whose times are `times`
// (null = the trip does not call there, so it may take another road).
export function shapeBetween(dir, i, j, times) {
  const calls = [];
  for (let k = i; k <= j; k++) if (k === i || k === j || !times || times[k] !== null) calls.push(k);
  const out = [];
  for (let n = 0; n < calls.length - 1; n++) {
    for (const p of stretch(dir, calls[n], calls[n + 1])) {
      const last = out[out.length - 1];
      if (!last || last[0] !== p[0] || last[1] !== p[1]) out.push(p);
    }
  }
  return out;
}

// Everything a direction drives on, as a list of stretches (each road once, whichever trips use it).
export function dirParts(dir) {
  if (dir.parts) return dir.parts;
  const seen = new Set(), parts = [];
  for (const trip of dir.trips) {
    let prev = -1;
    trip.t.forEach((x, k) => {
      if (x === null) return;
      if (prev >= 0 && !seen.has(prev + '-' + k)) {
        seen.add(prev + '-' + k);
        const p = stretch(dir, prev, k);
        if (p.length > 1) parts.push(p);
      }
      prev = k;
    });
  }
  dir.parts = parts;
  return parts;
}

// ---------------------------------------------------------------- stops
export const TRANSFER_MAX_WALK_M = 300;      // walking distance (straight line × 1.3)
let neighbours = {};

// The walking speed chosen in Settings (metres per minute). Every walking time and every change between two buses follows it.
export function setWalkSpeed(speed) {
  if (!S.net || S.net.walk.speed === speed) return;
  S.net.walk.speed = speed;
  buildNeighbours();
}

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

// How well typed text fits a name: 0 = not at all. Used by every search box, so they all behave the same.
// 5 the whole text is the name (or one of its other names), 3 the name starts with it, 2 every typed word starts a word
// of the name, 1 every typed word (3 letters or more) is somewhere in it. Small words and the city's name are left out
// when something else was typed, so "Aveiro train station" finds what "train station" finds.
const SMALL = new Set(['aveiro', 'de', 'da', 'do', 'das', 'dos', 'the', 'of', 'in', 'a', 'o', 'la', 'le', 'el', 'di', 'del', 'des', 'du', 'der', 'die', 'am', 'im', 'em', 'to', 'at']);
const words = (s) => s.split(/[^a-z0-9]+/).filter(Boolean);
// Words that stop names shorten. Typing the whole word still finds the stop: "São Jacinto" finds "S. Jacinto".
const SHORT = { s: ['sao', 'santo', 'santa'], r: ['rua'], av: ['avenida'], dr: ['doutor'], qt: ['quinta'], sr: ['senhora', 'senhor'], n: ['nossa'], d: ['dom', 'dona'],
  gen: ['general'], eng: ['engenheiro'], esc: ['escola'], cruz: ['cruzamento'], trav: ['travessa'], urb: ['urbanizacao'], rot: ['rotunda'] };
const wordFits = (n, w) => n.startsWith(w) || (SHORT[n] !== undefined && SHORT[n].includes(w));
function fit(query, qWords, name) {
  if (name === query) return 5;
  if (name.startsWith(query)) return 3;
  const nWords = words(name);
  if (qWords.every((w) => nWords.some((n) => wordFits(n, w)))) return 2;
  if (qWords.every((w) => w.length >= 3 && name.includes(w))) return 1;
  return 0;
}
export function matchScore(typed, names) {
  const q = words(fold(typed)).join(' ');
  if (!q) return 1;
  const all = q.split(' '), kept = all.filter((w) => !SMALL.has(w));
  const tries = [[q, all]];
  if (kept.length && kept.length < all.length) tries.push([kept.join(' '), kept]);
  let best = 0;
  for (const raw of names) {
    if (!raw) continue;
    const name = words(fold(raw)).join(' ');
    for (const [qq, qw] of tries) best = Math.max(best, fit(qq, qw, name));
    if (best === 5) break;
  }
  return best;
}
// Everything a stop pair can be found by: its name, the other name BusWay gives one of its stops, and the names and
// search words filed for it in data/source/busway_stops.json ("Costa Nova" for Largo Arrais Ançã).
export function groupNames(g) {
  const out = [g.n];
  for (const sid of g.stops) { const x = S.net.stops[sid]; if (x.bn) out.push(x.bn); if (x.ak) out.push(...x.ak); if (x.af) out.push(...x.af); }
  return out;
}
// What a list shows under a stop outside the city network: the name it is better known by, then the street BusWay's data gives.
export function groupWhere(g) {
  const out = [];
  for (const sid of g.stops) { const x = S.net.stops[sid]; for (const a of x.ak || []) if (!out.includes(a)) out.push(a); }
  const d = g.stops.map((sid) => S.net.stops[sid].d).find(Boolean);
  if (d) out.push(d);
  return out.join(', ');
}
// Everything a place can be found by: its names in every language, its other names and short forms, its number or letter.
export function placeScore(typed, p) {
  const s = matchScore(typed, [p.name_pt, p.name_en, ...Object.values(p.names || {}), ...(p.aka || [])]);
  return p.ref && fold(typed.trim()) === fold(String(p.ref)) ? 5 : s;
}
// A place's name in the language of the page; campus buildings have Portuguese and English names only.
export function placeName(p, lang) {
  if (lang === 'pt') return p.name_pt;
  return (p.names && p.names[lang]) || p.name_en || p.name_pt;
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
// Alerts about the whole network ("general": true). On a line page they show while they are active; on a trip plan
// or a stop page only when the day looked at is one of the days they are about ("dates").
// One operator's notice is never shown as the other's: "operator" names it (Aveirobus when it is left out).
export function generalAlerts(dateStr, ags) { return alertsOn(dateStr).filter((a) => a.general && (!ags || ags.includes(a.operator || HOME))); }
export function dayAlerts(dateStr, ags) { return generalAlerts(dateStr, ags).filter((a) => !a.dates || a.dates.includes(dateStr)); }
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
