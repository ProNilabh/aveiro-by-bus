// Where the phone is, followed while the page is open. Started only by the visitor (the location button, "My location",
// "Find the stops near me"); it pauses while the page is in the background and ends with the page or with "Stop following me".
// The position stays in this page's memory: it is never stored and never sent anywhere.
let watch = null, on = false, pos = null, waiting = [];
const listeners = new Set();
export function onPosition(fn) { listeners.add(fn); }
export const following = () => on && !!pos;

function start() {
  if (watch !== null || !on || document.hidden) return;
  watch = navigator.geolocation.watchPosition((p) => {
    if (!on) return;
    pos = { lat: p.coords.latitude, lon: p.coords.longitude, acc: p.coords.accuracy };
    const first = waiting; waiting = [];
    for (const fn of listeners) { try { fn(pos); } catch (e) { console.error(e); } }
    for (const w of first) w.ok(pos);
  }, (e) => {
    // refused, or no first position: give up. A gap later on is only a gap: the next position comes when there is one.
    if (e.code !== 1 && pos) return;
    const first = waiting;
    unfollow();
    for (const w of first) w.no();
  }, { enableHighAccuracy: true, maximumAge: 5000, timeout: 20000 });
}
function pause() { if (watch !== null) navigator.geolocation.clearWatch(watch); watch = null; }

// ok is called once with the position as soon as there is one, no when there is none.
export function follow(ok, no) {
  if (!navigator.geolocation) { no(); return; }
  if (on && pos) { ok(pos); return; }
  on = true;
  waiting.push({ ok, no });
  start();
}
export function unfollow() { on = false; pos = null; waiting = []; pause(); }
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); else start(); });
