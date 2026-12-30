// The get-off alert. For a planned trip of today it follows the phone's position along the route of the bus, counts the
// stops that are left, and tells the traveller when to get ready and when to get off (screen, vibration, sound).
// It works only while the page is open. The position stays in this page's memory: it is never stored and never sent anywhere.
import { t } from '../i18n.js';
import { S, shapeBetween, distM, lisbonNow, hm } from '../store.js';
import { h, icon, badge, setTitle, stopName, lineLabel, liveTag } from '../ui.js';
import { legLate, setViewLive } from '../realtime.js';
import { setting } from '../settings.js';
import * as M from '../mapview.js';

const NOW_M = 250;            // this close to the stop (along the route): "get off here"
const STARTED_M = 80;         // moved this far along the route: on the bus
const PASSED_M = 25;          // a stop counts as reached from this far before it
const OFF_ROUTE_M = 150;      // further than this from the route: not on it
const LOST_S = 45;            // no position for this long: say so
const BAD_FIX_M = 500;        // a position less certain than this is not used
const GIVE_UP_MIN = 60;       // the alert ends by itself this long after the planned arrival

let ride = null;              // the alert that is on, or null
let state = '';               // '' | 'denied' | 'done'
let panel = null, bar = null, dialog = null;

// ---------------------------------------------------------------- the route of one bus, measured in metres
export function measure(leg) {
  const path = shapeBetween(leg.dir, leg.i, leg.j, leg.t);
  const length = (p) => { let m = 0; for (let k = 1; k < p.length; k++) m += distM(p[k - 1][0], p[k - 1][1], p[k][0], p[k][1]); return m; };
  const calls = [];
  for (let k = leg.i; k <= leg.j; k++) if (leg.t[k] !== null) calls.push({ id: leg.dir.stops[k], t: leg.t[k], at: k === leg.i ? 0 : length(shapeBetween(leg.dir, leg.i, k, leg.t)) });
  const cum = [0];
  for (let k = 1; k < path.length; k++) cum.push(cum[k - 1] + distM(path[k - 1][0], path[k - 1][1], path[k][0], path[k][1]));
  return { leg, path, cum, calls, total: cum[cum.length - 1] || 0 };
}
// Where a position is along the route. A road that is driven twice is settled by `ref`, the last known place on the route.
export function project(r, lat, lon, ref) {
  const kx = 111320 * Math.cos(lat * Math.PI / 180), ky = 110574;
  let best = null;
  for (let k = 1; k < r.path.length; k++) {
    const ax = (r.path[k - 1][1] - lon) * kx, ay = (r.path[k - 1][0] - lat) * ky, bx = (r.path[k][1] - lon) * kx, by = (r.path[k][0] - lat) * ky;
    const dx = bx - ax, dy = by - ay, len2 = dx * dx + dy * dy;
    const u = len2 ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / len2)) : 0;
    const off = Math.hypot(ax + u * dx, ay + u * dy), at = r.cum[k - 1] + u * (r.cum[k] - r.cum[k - 1]);
    const score = off + 0.05 * Math.abs(at - ref);
    if (!best || score < best.score) best = { off, at, score };
  }
  return best;
}
// Where the timetable says the bus is, for the first position only.
function byTimetable(r, min) {
  const c = r.calls;
  if (min <= c[0].t) return 0;
  for (let k = 1; k < c.length; k++) if (min <= c[k].t) return c[k - 1].at + (c[k].at - c[k - 1].at) * (min - c[k - 1].t) / Math.max(1, c[k].t - c[k - 1].t);
  return r.total;
}
function nowMin() {
  const n = lisbonNow();
  return n.minutes + Math.round((Date.parse(n.date) - Date.parse(ride.date)) / 86400000) * 1440;      // after midnight the trip's own day goes on
}

// ---------------------------------------------------------------- screen, vibration, sound
export const canVibrate = () => typeof navigator.vibrate === 'function';
let audio = null, repeat = 0;
function wakeAudio() {
  const A = window.AudioContext || window.webkitAudioContext;
  if (!A) return;
  try { if (!audio) audio = new A(); if (audio.state !== 'running') audio.resume(); } catch (e) { audio = null; }
}
function buzz() {
  const how = setting.signal();
  if (how !== 'screen' && canVibrate()) navigator.vibrate([500, 200, 500, 200, 500]);
  if (how === 'both' && audio) {
    try {
      for (let k = 0; k < 3; k++) {
        const o = audio.createOscillator(), g = audio.createGain(), at = audio.currentTime + k * 0.4;
        o.frequency.value = 880; g.gain.setValueAtTime(0.35, at); g.gain.exponentialRampToValueAtTime(0.001, at + 0.3);
        o.connect(g); g.connect(audio.destination); o.start(at); o.stop(at + 0.32);
      }
    } catch (e) { /* no sound: the screen still says it */ }
  }
}
export function signal() { stopSignal(); wakeAudio(); buzz(); repeat = setInterval(buzz, 4000); setTimeout(((id) => () => clearInterval(id))(repeat), 40000); }
export function stopSignal() { clearInterval(repeat); if (canVibrate()) navigator.vibrate(0); }

function showDialog(kind) {
  closeDialog();
  const r = ride.rides[ride.n], next = ride.rides[ride.n + 1];
  const title = kind === 'now' ? t('ride.now') : kind === 'time' ? t('ride.time') : ride.left <= 1 ? t('ride.left1') : t('ride.soon');
  const ok = h('button', { type: 'button', class: 'rideup__ok', onclick: () => { stopSignal(); closeDialog(); if (kind === 'now') advance(); else { draw(); const b = document.querySelector('#panel h1'); if (b) b.focus({ preventScroll: true }); } } }, t('ride.ok'));
  dialog = h('div', { class: 'rideup' + (kind === 'now' ? ' rideup--now' : ''), role: 'alertdialog', 'aria-modal': 'true', 'aria-labelledby': 'rideupT', 'aria-describedby': 'rideupS',
    onkeydown: (e) => { if (e.key === 'Tab') { e.preventDefault(); ok.focus(); } } },
    icon('bell'), h('p', { class: 'rideup__t', id: 'rideupT' }, title),
    h('div', { id: 'rideupS' }, h('p', { class: 'rideup__s', lang: 'pt' }, stopName(r.leg.to)),
      kind === 'soon' && ride.left > 1 ? h('p', { class: 'rideup__m' }, t('ride.leftn', { n: ride.left })) : null,
      next ? h('p', { class: 'rideup__m' }, t('ride.change', { x: lineLabel(next.leg.line) })) : null),
    ok);
  document.body.append(dialog);
  ok.focus();
  signal();
}
function closeDialog() { if (dialog) { dialog.remove(); dialog = null; } }

// ---------------------------------------------------------------- following the trip
let watch = null, tick = 0, lock = null;
async function keepAwake() {
  if (!ride || document.hidden || !navigator.wakeLock || (lock && !lock.released)) return;
  try { const l = await navigator.wakeLock.request('screen'); if (ride) lock = l; else l.release(); } catch (e) { lock = null; }
  draw();
}
document.addEventListener('visibilitychange', () => { if (ride && !document.hidden) { keepAwake(); check(); } });

// it: a trip from the planner; date: its day; ends: what the map needs to draw it (from, to, labels)
export function startRide(it, date, ends) {
  stopRide();
  if (!navigator.geolocation) { state = 'denied'; location.hash = '#/ride'; return; }
  state = '';
  ride = { it, date, ends, rides: it.legs.filter((l) => l.type === 'ride').map(measure), n: 0, at: null, off: false, started: false, phase: '', left: 0, last: 0, since: Date.now() };
  ride.left = ride.rides[0].calls.length - 1;
  wakeAudio();
  keepAwake();
  watch = navigator.geolocation.watchPosition(onFix, (e) => { if (e.code === 1) { stopRide(); state = 'denied'; draw(); } }, { enableHighAccuracy: true, maximumAge: 5000, timeout: 30000 });
  tick = setInterval(check, 5000);
  if (location.hash === '#/ride') draw(); else location.hash = '#/ride';
  drawBar();
}
export function stopRide() {
  if (watch !== null) navigator.geolocation.clearWatch(watch);
  watch = null; clearInterval(tick); stopSignal(); closeDialog();
  if (lock) { try { lock.release(); } catch (e) { /* already released */ } lock = null; }
  ride = null; state = '';
  drawBar();
}
function advance() {
  if (!ride) return;
  if (ride.n + 1 >= ride.rides.length) { stopRide(); state = 'done'; draw(); return; }
  ride.n++;
  Object.assign(ride, { at: 0, off: false, started: false, phase: '', left: ride.rides[ride.n].calls.length - 1 });
  draw();
}
function fire(kind) {
  if (!ride || ride.phase === 'now' || (kind !== 'now' && ride.phase)) return;
  ride.phase = kind === 'now' ? 'now' : 'soon';
  showDialog(kind);
}
function onFix(pos) {
  if (!ride) return;
  const { latitude: lat, longitude: lon, accuracy } = pos.coords;
  if (accuracy > BAD_FIX_M) return;
  const r = ride.rides[ride.n], end = S.net.stops[r.leg.to];
  ride.last = Date.now();
  M.showMe(lat, lon, accuracy);
  const p = project(r, lat, lon, ride.at === null ? byTimetable(r, nowMin()) : ride.at);
  ride.off = !p || p.off > Math.max(OFF_ROUTE_M, accuracy);
  if (ride.off) {
    // away from the drawn route (a detour, or a bad position): the distance to the stop itself still counts
    if (ride.started && end && end.lat !== undefined && distM(lat, lon, end.lat, end.lon) <= NOW_M) fire('now');
  } else {
    ride.at = p.at;
    if (p.at >= STARTED_M) ride.started = true;
    ride.left = Math.max(1, r.calls.filter((c) => c.at > p.at + PASSED_M).length);
    if (ride.started) { if (r.total - p.at <= NOW_M) fire('now'); else if (ride.left <= setting.ahead()) fire('soon'); }
  }
  draw();
}
const lost = () => Date.now() - (ride.last || ride.since) > LOST_S * 1000;
function check() {
  if (!ride) return;
  const r = ride.rides[ride.n], m = nowMin();
  if (m > ride.rides[ride.rides.length - 1].leg.arr + GIVE_UP_MIN) { stopRide(); state = 'done'; draw(); return; }
  // no usable position near the end of the ride: fall back on the timetable, and say that it is only the timetable
  if ((lost() || ride.off) && m >= r.leg.arr - 2) fire('time');
  draw();
}

// ---------------------------------------------------------------- on the page
function drawBar() {
  const on = ride && location.hash !== '#/ride';
  if (!on) { if (bar) { bar.remove(); bar = null; } return; }
  const text = t('ride.bar', { x: stopName(ride.rides[ride.n].leg.to) });
  if (!bar) { bar = h('a', { class: 'ridebar', href: '#/ride' }, icon('bell'), h('span', null, text)); document.getElementById('scroll').before(bar); } else bar.lastChild.textContent = text;
}
window.addEventListener('hashchange', drawBar);

// Only the texts that changed are replaced, so that a screen reader is not told the same thing at every new position.
let shown = '';
function draw() {
  drawBar();
  if (!panel || !panel.isConnected) return;
  const r = ride ? ride.rides[ride.n] : null;
  const next = r && ride.rides[ride.n + 1];
  const nextCall = r && ride.at !== null ? r.calls.find((c) => c.at > ride.at + PASSED_M) || r.calls[r.calls.length - 1] : null;
  const status = !ride ? '' : lost() ? t('ride.lost', { t: hm(r.leg.arr) }) : !ride.last ? t('plan.locating') : !ride.started ? t('ride.wait', { x: lineLabel(r.leg.line) }) : ride.off ? t('ride.off')
    : ride.left <= 1 ? t('ride.left1') : t('ride.leftn', { n: ride.left });
  const late = r ? legLate(r.leg, r.leg.j, ride.date) : null;            // how late the bus is running at the stop where you get off
  const key = [state, !!ride, ride && ride.n, late, status, nextCall && nextCall.id, ride && !!(lock && !lock.released)].join('|');
  if (key === shown && panel.childElementCount) return;
  const fresh = !panel.childElementCount || panel.dataset.k !== [state, !!ride, ride && ride.n].join('|');
  shown = key;
  if (fresh) {
    panel.dataset.k = [state, !!ride, ride && ride.n].join('|');
    panel.textContent = '';
    if (!ride) {
      panel.append(h('p', { role: 'status' }, t(state === 'denied' ? 'ride.denied' : state === 'done' ? 'ride.done' : 'ride.none')), h('a', { class: 'btn', href: '#/plan' }, t('plan.title')));
      return;
    }
    panel.append(...[
      h('div', { class: 'ride__to' }, h('p', { class: 'ride__k' }, t('ride.getoff')), h('p', { class: 'ride__stop', lang: 'pt' }, stopName(r.leg.to)),
        h('p', { class: 'row' }, badge(r.leg.line), h('span', { class: 'num' }, t('ride.planned', { t: hm(r.leg.arr) })), h('span', { id: 'rideLate' }))),
      h('p', { class: 'ride__left', role: 'status', id: 'rideLeft' }), h('p', { class: 'muted', id: 'rideNext' }),
      next ? h('p', { class: 'row' }, h('span', null, t('ride.change', { x: lineLabel(next.leg.line) })), badge(next.leg.line)) : null,
      h('p', { class: 'note', id: 'rideKeep' }),
      h('div', { class: 'row', style: { flexWrap: 'wrap' } },
        h('button', { type: 'button', class: 'btn', onclick: () => advance() }, t('ride.got')),
        h('button', { type: 'button', class: 'btn btn--line', onclick: () => { stopRide(); state = 'done'; draw(); } }, t('ride.stop'))),
      h('p', { class: 'small muted' }, t('ride.help')), h('p', { class: 'small' }, h('a', { class: 'solo', href: '#/settings' }, t('set.title'))),
    ].filter(Boolean));
  }
  const put = (id, text) => { const el = panel.querySelector('#' + id); if (el && el.textContent !== text) el.textContent = text; };
  const lateEl = panel.querySelector('#rideLate');
  if (lateEl) { lateEl.textContent = ''; if (late !== null) lateEl.append(liveTag(late)); }
  put('rideLeft', status);
  put('rideNext', ride.started && !ride.off && !lost() && nextCall && ride.left > 1 ? t('ride.next', { x: stopName(nextCall.id) }) : '');
  put('rideKeep', t('ride.keep') + (lock && !lock.released ? '' : ' ' + t('ride.keep.lock')));
}

export function rideView(root) {
  setTitle(t('ride.title'));
  panel = h('div', { class: 'sec stack ride' });
  shown = '';
  root.append(h('div', { class: 'sec' }, h('h1', { class: 'h1' }, t('ride.title'))), panel);
  if (ride) M.showTrip(ride.it, ride.ends.from, ride.ends.to, ride.ends.fromLabel, ride.ends.toLabel); else M.resetView();
  setViewLive(draw);
  setTimeout(draw, 0);          // the page is put in place right after this function
}
