// Start-up, routing, language, theme and the phone bottom sheet.
import { t, setLang, getLang, pickLang, LANGS } from './i18n.js';
import { S, prefs, loadCore } from './store.js';
import { setting, setSetting, applySettings, applySpeed, onContrastChange } from './settings.js';
import { h, icon, lineLabel, lateText } from './ui.js';
import * as M from './mapview.js';
import { RT, startLive, onLive, setViewLive, clock } from './realtime.js';
import { planView } from './views/plan.js';
import { linesView, lineView } from './views/lines.js';
import { stopsView, stopView } from './views/stops.js';
import { placeView } from './views/places.js';
import { faresView } from './views/fares.js';
import { nearView, locate } from './views/near.js';
import { aboutView } from './views/about.js';
import { settingsView } from './views/settings.js';
import { rideView } from './views/ride.js';
import { askLook } from './views/look.js';

const $ = (id) => document.getElementById(id);
const view = $('view'), panel = $('panel'), scroll = $('scroll');
const phone = window.matchMedia('(max-width: 859px)');

// ---------------------------------------------------------------- language
function initLang() {
  let l = prefs.get('lang', null);
  if (!LANGS.some((x) => x.id === l)) {
    // the first of the browser's preferred languages that the site has; English otherwise
    l = pickLang(navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || 'en']);
  }
  setLang(l);
  const sel = $('langSel');
  for (const x of LANGS) sel.append(h('option', { value: x.id, lang: x.id }, x.name));
}
function applyLang() {
  document.documentElement.lang = getLang();
  $('skip').textContent = t('app.skip');
  $('brandTag').textContent = t('app.unofficial');
  $('langSel').setAttribute('aria-label', t('app.lang'));
  $('langSel').value = getLang();
  $('langCode').textContent = getLang().toUpperCase();
  $('setBtn').setAttribute('aria-label', t('set.title'));
  $('grip').setAttribute('aria-label', t('app.resize'));
  $('map').setAttribute('aria-label', t('app.map'));
  M.relabel();
  drawTabs();
  applyTheme();
}

// ---------------------------------------------------------------- theme (follows the device until the user chooses)
const darkQuery = window.matchMedia('(prefers-color-scheme: dark)');
function currentTheme() { const p = prefs.get('theme', null); return p === 'dark' || p === 'light' ? p : (darkQuery.matches ? 'dark' : 'light'); }
function applyTheme() {
  const th = currentTheme();
  document.documentElement.dataset.theme = th;
  applySettings();
  const btn = $('themeBtn');
  btn.textContent = '';
  btn.append(icon(th === 'dark' ? 'sun' : 'moon'));
  btn.setAttribute('aria-label', t(th === 'dark' ? 'app.theme.light' : 'app.theme.dark'));
  M.setTheme(th, setting.cb());
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', setting.ui() === 'new' ? (th === 'dark' ? '#000000' : '#17181a') : th === 'dark' ? '#0a2242' : '#0f2d52');
  M.refit();                  // the two interfaces give the map a different size
}

// ---------------------------------------------------------------- tabs
const TABS = [['plan', 'plan'], ['lines', 'lines'], ['stops', 'stop'], ['fares', 'ticket'], ['about', 'info']];
let currentTab = 'plan';
function drawTabs() {
  const nav = $('tabs');
  nav.setAttribute('aria-label', t('app.sections'));
  nav.textContent = '';
  for (const [id, ic] of TABS) {
    nav.append(h('a', { href: '#/' + id, 'aria-current': id === currentTab ? 'page' : null }, icon(ic), h('span', null, t('nav.' + id))));
  }
}

// ---------------------------------------------------------------- bottom sheet (phones)
const SHEET = { peek: 118, half: 0.52, full: 1 };
let sheetState = 'half';
function sheetPx(state) {
  const max = window.innerHeight - 48 - 58;
  if (state === 'peek') return SHEET.peek;
  if (state === 'full') return max;
  return Math.round(Math.min(max, window.innerHeight * SHEET.half));
}
function setSheet(state) {
  sheetState = state;
  panel.dataset.sheet = state;
  panel.style.setProperty('--sheet-h', sheetPx(state) + 'px');
  setTimeout(() => M.refit(), 220);
}
function initSheet() {
  const grip = $('grip');
  let startY = 0, startH = 0, moved = false, dragging = false;
  grip.addEventListener('pointerdown', (e) => {
    dragging = true; moved = false; startY = e.clientY; startH = panel.getBoundingClientRect().height;
    grip.setPointerCapture(e.pointerId); panel.classList.add('is-dragging');
  });
  grip.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dy = startY - e.clientY;
    if (Math.abs(dy) > 6) moved = true;
    const hgt = Math.max(SHEET.peek, Math.min(sheetPx('full'), startH + dy));
    panel.style.setProperty('--sheet-h', hgt + 'px');
  });
  const end = () => {
    if (!dragging) return;
    dragging = false; panel.classList.remove('is-dragging');
    if (!moved) return;
    const hgt = panel.getBoundingClientRect().height;
    const states = ['peek', 'half', 'full'];
    states.sort((a, b) => Math.abs(sheetPx(a) - hgt) - Math.abs(sheetPx(b) - hgt));
    setSheet(states[0]);
  };
  grip.addEventListener('pointerup', end);
  grip.addEventListener('pointercancel', end);
  grip.addEventListener('click', () => { if (moved) { moved = false; return; } setSheet(sheetState === 'half' ? 'full' : sheetState === 'full' ? 'peek' : 'half'); });
  grip.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowUp') { e.preventDefault(); setSheet(sheetState === 'peek' ? 'half' : 'full'); }
    if (e.key === 'ArrowDown') { e.preventDefault(); setSheet(sheetState === 'full' ? 'half' : 'peek'); }
  });
  document.addEventListener('abb:expand', () => { if (phone.matches && sheetState !== 'full') setSheet('full'); });
  // after a search, show the map and the first results together
  document.addEventListener('abb:results', () => { if (phone.matches && sheetState === 'full' && !document.querySelector('.combo__list:not([hidden])')) setSheet('half'); });
  window.addEventListener('resize', () => { if (phone.matches) setSheet(sheetState); });
  if (phone.matches) setSheet('half');
}

// ---------------------------------------------------------------- router
function parse() {
  const raw = location.hash.replace(/^#\/?/, '');
  const cut = raw.indexOf('?');
  const pathPart = cut < 0 ? raw : raw.slice(0, cut);
  const q = {};
  if (cut >= 0) new URLSearchParams(raw.slice(cut + 1)).forEach((v, k) => { q[k] = v; });
  let path;
  try { path = pathPart.split('/').filter(Boolean).map(decodeURIComponent); } catch (e) { path = []; }
  return { path, q };
}

let token = 0, lastPath = null;
async function render() {
  const mine = ++token;
  const { path, q } = parse();
  setViewLive(null);                                  // the page being opened asks again if it shows live data
  M.setVehicleFilter(path[0] === 'line' ? path[1] : null);
  const top = path[0] || 'plan';
  const tab = { plan: 'plan', lines: 'lines', line: 'lines', stops: 'stops', stop: 'stops', places: 'stops', place: 'stops', near: 'stops', fares: 'fares', about: 'about', settings: '', ride: 'plan' }[top];
  if ((tab === undefined ? 'plan' : tab) !== currentTab) { currentTab = tab === undefined ? 'plan' : tab; drawTabs(); }
  const pathKey = path.join('/');
  const moved = lastPath !== null && lastPath !== pathKey;
  lastPath = pathKey;
  const box = document.createElement('div');
  try {
    if (top === 'lines') linesView(box);
    else if (top === 'line') await lineView(box, path[1], q);
    else if (top === 'stops') stopsView(box, q);
    else if (top === 'stop') await stopView(box, path[1]);
    else if (top === 'places') stopsView(box, { v: 'places' });        // the old Places tab: now the second list of this page
    else if (top === 'place') placeView(box, path[1]);
    else if (top === 'near') nearView(box);
    else if (top === 'fares') faresView(box, q);
    else if (top === 'about') aboutView(box, q);
    else if (top === 'settings') settingsView(box);
    else if (top === 'ride') rideView(box);
    else await planView(box, q);
  } catch (e) {
    console.error(e);
    box.textContent = '';
    box.append(h('p', { class: 'empty' }, t('app.loadfail')));
  }
  if (mine !== token) return;
  view.textContent = '';
  view.append(...box.childNodes);
  if (moved) {
    scroll.scrollTop = 0;
    if (phone.matches && sheetState === 'peek') setSheet('half');
    const h1 = view.querySelector('h1');
    if (h1) { h1.setAttribute('tabindex', '-1'); h1.focus({ preventScroll: true }); }
  }
}

// ---------------------------------------------------------------- start
async function start() {
  initLang();
  applyLang();
  view.textContent = '';          // replaces the placeholder that index.html shows until the scripts have arrived
  view.append(h('p', { class: 'empty' }, t('app.loading')));
  try { M.initMap(); } catch (e) { console.error(e); }
  initSheet();
  $('langSel').addEventListener('change', (e) => {
    setLang(e.target.value); prefs.set('lang', getLang()); applyLang(); render();
  });
  $('themeBtn').addEventListener('click', () => {
    const next = currentTheme() === 'dark' ? 'light' : 'dark';
    // choosing what the device already uses goes back to following the device
    if ((darkQuery.matches ? 'dark' : 'light') === next) { try { localStorage.removeItem('abb:theme'); } catch (e) { /* ignore */ } } else prefs.set('theme', next);
    applyTheme();
  });
  if (darkQuery.addEventListener) darkQuery.addEventListener('change', applyTheme);
  onContrastChange(applyTheme);
  document.addEventListener('abb:look', applyTheme);          // a display setting was changed
  $('setBtn').append(icon('gear'));
  M.setBase(setting.map());
  M.onBase((id) => setSetting('map', id));
  try {
    await loadCore();
  } catch (e) {
    console.error(e);
    view.textContent = '';
    view.append(h('p', { class: 'empty' }, t('app.loadfail')));
    return;
  }
  applySpeed();
  M.showNetwork(false);
  M.showHome();          // open on the campus, the centre and the station; a line or a trip then frames itself
  window.addEventListener('hashchange', render);
  document.addEventListener('abb:render', render);      // a page asks to be drawn again (a position has arrived)
  M.onLocate(locate);                                   // the map's "where am I" button
  // live buses on the map, on every page
  const busLabel = (v) => lineLabel(v.line) + (v.label ? ' · ' + t('rt.bus', { n: v.label }) : '') + (v.late === null ? '' : ' · ' + lateText(v.late)) + ' · ' + clock(v.ts);
  onLive(() => M.setVehicles(RT.vehicles, busLabel));
  await render();
  startLive();
  askLook(() => { applyTheme(); render(); });          // first visit: Classic or New?
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
    navigator.serviceWorker.register('sw.js').catch(() => { /* offline support is optional */ });
  }
}
start();
