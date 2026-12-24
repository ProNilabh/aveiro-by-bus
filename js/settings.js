// Display and trip settings (the Settings page, and the two switches under the trip search).
// They say what the site should do, never anything about the person. Stored in this browser only (localStorage), like the theme.
import { prefs, setWalkSpeed } from './store.js';

// Walking speeds in metres per minute: normal, slower, slowest (4.8, 3.3 and 2.4 km/h).
export const SPEEDS = [80, 55, 40];
const moreContrast = window.matchMedia('(prefers-contrast: more)');
const pickInt = (key, max) => { const v = prefs.get(key, 0); return Number.isInteger(v) && v >= 0 && v <= max ? v : 0; };

export const setting = {
  ui: () => (prefs.get('ui', 'classic') === 'new' ? 'new' : 'classic'),   // the interface: Classic, or New (css/new.css)
  map: () => { const v = prefs.get('map', 'street'); return ['street', 'sat', 'bike'].includes(v) ? v : 'street'; },      // the map behind everything (js/mapview.js, MAPS)
  // how a stop lists its departures and how a line shows its timetable: chosen on those pages; each interface starts with its own
  stopview: () => { const v = prefs.get('stopview', null); return v === 'time' || v === 'line' ? v : (setting.ui() === 'new' ? 'time' : 'line'); },
  lineview: () => { const v = prefs.get('lineview', null); return v === 'route' || v === 'table' ? v : (setting.ui() === 'new' ? 'route' : 'table'); },
  // colours a colour-blind person can tell apart, and a shape for each fare zone
  cb: () => prefs.get('cb', false) === true,
  // high contrast: follows the device until it is chosen here
  hc: () => { const v = prefs.get('hc', null); return typeof v === 'boolean' ? v : moreContrast.matches; },
  fs: () => pickInt('fs', 2),                       // text size: 0 normal, 1 large, 2 largest
  speed: () => pickInt('speed', 2),                 // index into SPEEDS
  direct: () => prefs.get('direct', false) === true,   // trips without a change only
  less: () => prefs.get('less', false) === true,       // trips with the least walking only
  wheel: () => prefs.get('wheel', false) === true,     // only buses confirmed as wheelchair accessible
  signal: () => { const v = prefs.get('signal', 'both'); return ['both', 'vib', 'screen'].includes(v) ? v : 'both'; },
  ahead: () => (prefs.get('ahead', 1) === 2 ? 2 : 1),  // get-off alert: how many stops before
};
export function setSetting(key, val) { prefs.set(key, val); }

// Puts the display settings on the page. The map reads them again through M.setTheme (main.js).
export function applySettings() {
  const d = document.documentElement.dataset;
  const put = (k, v) => { if (v) d[k] = v; else delete d[k]; };
  put('ui', setting.ui() === 'new' ? 'new' : '');
  put('cb', setting.cb() ? '1' : '');
  put('hc', setting.hc() ? '1' : '');
  put('fs', setting.fs() ? String(setting.fs()) : '');
}
export function applySpeed() { setWalkSpeed(SPEEDS[setting.speed()]); }
export function onContrastChange(fn) { if (moreContrast.addEventListener) moreContrast.addEventListener('change', fn); }
