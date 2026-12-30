// Live buses: reads the operator's GTFS-Realtime feeds (vehicle positions and trip updates) straight from the browser.
// Nothing here changes the timetable: a live delay is shown beside the printed time, and only when the feed's trip can be
// matched to a timetable trip with certainty. When the feed cannot be reached the site simply shows the timetable.
import { REALTIME } from './config.js';
import { S } from './store.js';

// ---------------------------------------------------------------- a small protobuf reader (only what GTFS-Realtime needs)
function reader(buf) {
  let p = 0;
  const varint = () => {                 // returns [low 32 bits, high bits] of a 64-bit varint
    let lo = 0, hi = 0, shift = 0, b;
    do {
      if (p >= buf.length) throw new Error('truncated');
      b = buf[p++];
      if (shift < 28) lo |= (b & 0x7f) << shift;
      else if (shift === 28) { lo |= (b & 0x0f) << 28; hi |= (b & 0x7f) >> 4; }
      else hi |= (b & 0x7f) << (shift - 32);
      shift += 7;
    } while (b & 0x80);
    return [lo >>> 0, hi >>> 0];
  };
  return {
    more: () => p < buf.length,
    tag() { const [v] = varint(); return [v >>> 3, v & 7]; },
    int32() { return varint()[0] | 0; },
    uint64() { const [lo, hi] = varint(); return hi * 4294967296 + lo; },
    bytes() { const n = varint()[0]; if (p + n > buf.length) throw new Error('truncated'); const out = buf.subarray(p, p + n); p += n; return out; },
    float() { const v = new DataView(buf.buffer, buf.byteOffset + p, 4).getFloat32(0, true); p += 4; return v; },
    skip(wire) {
      if (wire === 0) varint(); else if (wire === 1) p += 8; else if (wire === 2) { const n = varint()[0]; p += n; } else if (wire === 5) p += 4; else throw new Error('wire type ' + wire);
      if (p > buf.length) throw new Error('truncated');
    },
  };
}
const utf8 = new TextDecoder();
// Walks one message: spec maps a field number to a handler (reader, wire type). Unknown fields are skipped.
function walk(buf, spec) {
  const r = reader(buf);
  while (r.more()) {
    const [field, wire] = r.tag();
    const fn = spec[field];
    if (fn) fn(r, wire); else r.skip(wire);
  }
}
const str = (r) => utf8.decode(r.bytes());

function tripDescriptor(buf) {
  const o = { tripId: '', route: '', dir: null, start: '', date: '', rel: 0 };
  walk(buf, { 1: (r) => { o.tripId = str(r); }, 2: (r) => { o.start = str(r); }, 3: (r) => { o.date = str(r); }, 4: (r) => { o.rel = r.int32(); }, 5: (r) => { o.route = str(r); }, 6: (r) => { o.dir = r.int32(); } });
  return o;
}
function vehicleDescriptor(buf) {
  const o = { id: '', label: '' };
  walk(buf, { 1: (r) => { o.id = str(r); }, 2: (r) => { o.label = str(r); } });
  return o;
}
function header(buf) { let ts = 0; walk(buf, { 3: (r) => { ts = r.uint64(); } }); return ts; }

export function decodeVehicles(buf) {
  const out = { at: 0, list: [] };
  walk(buf, {
    1: (r) => { out.at = header(r.bytes()); },
    2: (r) => {
      walk(r.bytes(), { 4: (r2) => {
        const v = { trip: null, veh: null, lat: null, lon: null, bearing: null, stop: '', ts: 0 };
        walk(r2.bytes(), {
          1: (x) => { v.trip = tripDescriptor(x.bytes()); },
          2: (x) => { walk(x.bytes(), { 1: (y) => { v.lat = y.float(); }, 2: (y) => { v.lon = y.float(); }, 3: (y) => { v.bearing = y.float(); } }); },
          5: (x) => { v.ts = x.uint64(); },
          7: (x) => { v.stop = str(x); },
          8: (x) => { v.veh = vehicleDescriptor(x.bytes()); },
        });
        out.list.push(v);
      } });
    },
  });
  return out;
}

export function decodeTrips(buf) {
  const out = { at: 0, list: [] };
  walk(buf, {
    1: (r) => { out.at = header(r.bytes()); },
    2: (r) => {
      walk(r.bytes(), { 3: (r2) => {
        const u = { trip: null, stops: [] };
        walk(r2.bytes(), {
          1: (x) => { u.trip = tripDescriptor(x.bytes()); },
          2: (x) => {
            const s = { seq: null, code: '', arr: null, dep: null, rel: 0 };
            const event = (b) => { let d = null; walk(b, { 1: (y) => { d = y.int32(); } }); return d; };
            walk(x.bytes(), { 1: (y) => { s.seq = y.int32(); }, 2: (y) => { s.arr = event(y.bytes()); }, 3: (y) => { s.dep = event(y.bytes()); }, 4: (y) => { s.code = str(y); }, 5: (y) => { s.rel = y.int32(); } });
            u.stops.push(s);
          },
        });
        out.list.push(u);
      } });
    },
  });
  return out;
}

// ---------------------------------------------------------------- matching the feed to the site
// The feed names lines as the operator does: L01 … L11, and "L15 A" / "L15 B" for the Azul and Verde lines.
export function lineOf(route) {
  const r = (route || '').trim();
  let id = null;
  if (/^L15\s*A$/i.test(r)) id = 'azul';
  else if (/^L15\s*B$/i.test(r)) id = 'verde';
  else { const m = /^L0*(\d+)$/i.exec(r); if (m) id = m[1]; }
  return id && S.lineMeta[id] ? id : null;
}
const minutesOf = (hms) => { const m = /^(\d{1,2}):(\d{2})/.exec(hms || ''); return m ? parseInt(m[1], 10) * 60 + parseInt(m[2], 10) : null; };

const STALE_BUS_S = 180;        // a position older than this, compared with the feed's own clock, is not shown
const STALE_FEED_S = 900;       // a feed older than this, compared with this device's clock, is treated as not available

export const RT = { vehicles: [], vehiclesAt: 0, trips: [], tripsAt: 0 };
const fresh = (at) => at > 0 && Math.abs(Date.now() / 1000 - at) <= STALE_FEED_S;

function takeVehicles(feed) {
  const list = [];
  for (const v of feed.list) {
    if (v.lat === null || v.lon === null || !isFinite(v.lat) || !isFinite(v.lon)) continue;
    if (Math.abs(v.lat) < 1 && Math.abs(v.lon) < 1) continue;                       // a bus with no position yet
    if (v.ts && feed.at && feed.at - v.ts > STALE_BUS_S) continue;
    const line = v.trip ? lineOf(v.trip.route) : null;
    if (!line) continue;
    list.push({ line, trip: v.trip.tripId, late: null, lat: v.lat, lon: v.lon, bearing: v.bearing, label: v.veh ? v.veh.label : '', ts: v.ts || feed.at });
  }
  RT.vehicles = fresh(feed.at) ? list : [];
  RT.vehiclesAt = fresh(feed.at) ? feed.at : 0;
}
function takeTrips(feed) {
  const list = [];
  for (const u of feed.list) {
    if (!u.trip || u.trip.rel === 3) continue;                                       // cancelled trips carry no delays
    const line = lineOf(u.trip.route), start = minutesOf(u.trip.start);
    if (!line || start === null || !u.stops.length) continue;
    const delays = {};
    let next = '';                                                                   // the first stop still to come
    for (const s of u.stops) {
      if (s.rel !== 0 || !s.code) continue;                                          // skipped stop, or no data
      const d = s.dep !== null ? s.dep : s.arr;
      if (d !== null && !(s.code in delays)) { delays[s.code] = d; if (!next) next = s.code; }
    }
    const firstSeq = u.stops[0].seq;
    list.push({ line, start, id: u.trip.tripId, next, date: u.trip.date, first: firstSeq === 1 || firstSeq === 0 ? u.stops[0].code : null, delays });
  }
  RT.trips = fresh(feed.at) ? list : [];
  RT.tripsAt = fresh(feed.at) ? feed.at : 0;
}

// The live delay, in seconds, of one timetable departure; null when the feed has nothing certain for it.
// A feed trip matches when the line, the service date and the trip's first departure time are the same and it calls at
// this stop. When it also says where it starts, that must be the timetable trip's first stop; if two feed trips still
// fit (both directions leaving at the same minute and sharing this stop), nothing is shown.
export function delayFor(dep, dateStr) {
  const code = (S.net.stops[dep.stop] || {}).c;
  if (!code || !RT.trips.length) return null;
  const ymd = dateStr.replace(/-/g, '');
  const firstCode = (S.net.stops[dep.first] || {}).c;
  const hits = RT.trips.filter((u) => u.line === dep.line && u.start === dep.start && u.date === ymd && code in u.delays && (!u.first || !firstCode || u.first === firstCode));
  return hits.length === 1 ? hits[0].delays[code] : null;
}

// The same in whole minutes.
export function lateMin(dep, dateStr) { const s = delayFor(dep, dateStr); return s === null ? null : Math.round(s / 60); }
// One stop (index k) of a planned bus ride.
export function legLate(leg, k, dateStr) {
  return leg.start === undefined || leg.t[k] === null ? null : lateMin({ line: leg.line, stop: leg.dir.stops[k], start: leg.start, first: leg.first }, dateStr);
}
// The feed's trips of one line that are on the road: they have left their first stop. late: at the next stop.
export function running(line, dateStr, minutes) {
  const ymd = dateStr.replace(/-/g, '');
  return RT.trips.filter((u) => u.line === line && u.date === ymd && u.next && u.start + Math.round(u.delays[u.next] / 60) <= minutes)
    .map((u) => ({ ...u, late: Math.round(u.delays[u.next] / 60) })).sort((a, b) => a.start - b.start);
}

// ---------------------------------------------------------------- polling
const listeners = new Set();
let viewListener = null, timer = 0, busy = false, started = false;
export function onLive(fn) { listeners.add(fn); }
// One listener for the page that is open (replaced on every navigation).
export function setViewLive(fn) { viewListener = fn || null; }
export const liveOn = () => !!(REALTIME && REALTIME.vehicles);

function tell() {
  for (const fn of listeners) { try { fn(); } catch (e) { console.error(e); } }
  if (viewListener) { try { viewListener(); } catch (e) { console.error(e); } }
}
async function get(url) {
  const ctl = new AbortController();
  const stop = setTimeout(() => ctl.abort(), 12000);
  try {
    const res = await fetch(url, { cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer', signal: ctl.signal });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return new Uint8Array(await res.arrayBuffer());
  } finally { clearTimeout(stop); }
}
async function poll() {
  if (busy || document.hidden || navigator.onLine === false) return;
  busy = true;
  try {
    await Promise.all([
      (async () => { try { takeVehicles(decodeVehicles(await get(REALTIME.vehicles))); } catch (e) { RT.vehicles = []; RT.vehiclesAt = 0; } })(),
      (async () => { if (!REALTIME.trips) return; try { takeTrips(decodeTrips(await get(REALTIME.trips))); } catch (e) { RT.trips = []; RT.tripsAt = 0; } })(),
    ]);
    // how late the buses on the map are: the two feeds name the trip in the same way
    for (const v of RT.vehicles) { const u = v.trip && RT.trips.find((x) => x.id === v.trip && x.next); v.late = u ? Math.round(u.delays[u.next] / 60) : null; }
  } finally { busy = false; }
  tell();
}
function schedule() {
  clearInterval(timer);
  if (document.hidden) return;                 // nothing is requested while the page is in the background
  poll();
  timer = setInterval(poll, Math.max(15, REALTIME.every || 20) * 1000);
}
export function startLive() {
  if (started || !liveOn()) return;
  started = true;
  document.addEventListener('visibilitychange', schedule);
  window.addEventListener('online', schedule);
  schedule();
}

// "14:40" in Aveiro's time, for "positions from …"
export function clock(at) {
  try { return new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Lisbon', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(at * 1000)); } catch (e) { return ''; }
}
