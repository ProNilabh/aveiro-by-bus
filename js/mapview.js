// The Leaflet map behind the panel: all stops, one line, or one planned trip.
import { S, shapeBetween, dirParts, otherOnly, agencyName, agencies, HOME } from './store.js';
import { t } from './i18n.js';
import { icon, zoneText, badge } from './ui.js';

const L = window.L;
let map = null, stopsLayer = null, zoneLayer = null, overlay = null, meMarker = null, liveLayer = null;
let liveList = [], liveFilter = null, liveLabel = null;
let zoomCtl = null, turnBtn = null, northBtn = null, legendCtl = null, legendBox = null, locateBtn = null, locateFn = null, meRing = null;
let netOn = false, netDim = false, netZoom = null, theme = 'light';
// Turning the map needs the leaflet-rotate plugin (vendor/leaflet-rotate, loaded in index.html).
// Without it everything here still works and the map simply stays north-up.
let canTurn = false;
// The maps to choose from. Each is loaded by the visitor's browser from its own service, only when it is chosen.
//   street: OpenStreetMap. sat: the 25 cm aerial photographs of 2025 by Direção-Geral do Território, Portugal's mapping agency (open data, CC BY 4.0).
//   bike: CyclOSM, drawn from OpenStreetMap and hosted by OpenStreetMap France (fair use: small sites, credit shown, no bulk downloads).
export const MAPS = ['street', 'sat', 'bike'];
const OSM = '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>';
let base = null, baseId = 'street', layersBtn = null, layersBox = null, layersMenu = null, baseFn = null, walkLines = [];
const AVEIRO = [40.6405, -8.6500];
const INK = '#14202e';
const TURN_AFTER = 12;    // degrees two fingers must twist before the map starts to turn, so that pinching to zoom does not tilt it
const SNAP_NORTH = 10;    // let go within this many degrees of north and the map straightens itself
const TURN_STEP = 45;     // degrees per press of the "Turn the map" button
const phoneQuery = window.matchMedia('(max-width: 859px)');
// Fare zones. Each stop is drawn in the colour of its zone; grey where the official sources disagree (data/source/zones.json).
export const ZONE_FILL = { Z1: '#f5b301', Z2: '#3d7bf0', ZF: '#ffffff' };
// Settings, "Colour-blind friendly": orange and dark blue differ in lightness as well as in hue, and each zone has a shape of its own
// (Zone 1 round, Zone 2 square, ferry diamond), so nothing depends on seeing a colour.
const CB_FILL = { Z1: '#f0a30a', Z2: '#00468b', ZF: '#ffffff' };
const CB_SHAPE = { Z2: 'square', ZF: 'diamond' };
let cb = false;
const fillOf = (z) => (cb ? CB_FILL : ZONE_FILL)[z];
export const ZONE_UNCLEAR = '#9aa7b5';
export const OTHER_FILL = '#dfe4ea';    // a stop that only BusWay uses: it has no Aveirobus fare zone
const GROUPS_BELOW = 16;  // below this zoom the two sides of a stop (A and B) are drawn as one dot

// A dot that can also be a square or a diamond (options.shape). Taps are found by the radius, as for a round one.
const ShapeDot = L && L.CircleMarker.extend({
  _updatePath() {
    const shape = this.options.shape, ren = this._renderer;
    if (!shape || !ren._ctx) { L.CircleMarker.prototype._updatePath.call(this); return; }
    if (!ren._drawing || this._empty()) return;
    const c = ren._ctx, p = this._point, r = this._radius;
    const d = shape === 'diamond' ? r * 1.35 : r * 0.95;
    c.beginPath();
    if (shape === 'diamond') { c.moveTo(p.x, p.y - d); c.lineTo(p.x + d, p.y); c.lineTo(p.x, p.y + d); c.lineTo(p.x - d, p.y); c.closePath(); } else c.rect(p.x - d, p.y - d, 2 * d, 2 * d);
    ren._fillStroke(c, this);
  },
});

export function initMap() {
  if (!L) return;
  canTurn = typeof L.Map.prototype.setBearing === 'function';
  const opts = { zoomControl: false, preferCanvas: true, attributionControl: true, minZoom: 10, maxZoom: 19 };
  // two-finger turning on touch screens, Shift + mouse wheel on a computer; no tilting, no compass sensor
  if (canTurn) Object.assign(opts, { rotate: true, bearing: 0, rotateControl: false, touchRotate: true, touchPitch: false, pitchDrag: false, shiftKeyRotate: true, compassBearing: false });
  map = L.map('map', opts);
  map.attributionControl.setPrefix(false);
  // OpenStreetMap standard tiles: attribution shown, tiles fetched only as the user pans (no prefetching).
  setBase('street');
  zoomCtl = L.control.zoom({ position: 'topright' }).addTo(map);
  addLocateControl();
  addLayersControl();
  zoneLayer = L.featureGroup().addTo(map);
  stopsLayer = L.featureGroup().addTo(map);
  overlay = L.layerGroup().addTo(map);
  liveLayer = L.layerGroup().addTo(map);
  map.on('rotate', drawLive);
  map.on('dragstart', () => { byHand = true; });
  map.setView(AVEIRO, 14);
  window.addEventListener('resize', () => map.invalidateSize());
  // On phones the panel is a sheet over the lower part of the map, so the credit goes to the top-left corner where it stays visible.
  const place = () => {
    map.attributionControl.setPosition(phoneQuery.matches ? 'topleft' : 'bottomright');
    if (legendCtl) { legendCtl.setPosition(phoneQuery.matches ? 'topleft' : 'bottomleft'); legendBox.open = !phoneQuery.matches; }
  };
  if (canTurn) {
    try { addTurnControl(); tameTwoFingerTurn(); } catch (e) { console.error(e); }
  }
  addZoneLegend();
  place();
  if (phoneQuery.addEventListener) phoneQuery.addEventListener('change', place);
  // the dots change with the zoom: one per stop pair when zoomed out, one per side of the road when zoomed in
  map.on('zoomend', () => { if (netOn && !netDim) drawNetwork(); });
  relabel();
}

// Light or dark: the zone line and the dots are drawn on the map in colours that read on either.
export function setTheme(th, colourBlind) {
  cb = !!colourBlind;
  theme = th === 'dark' ? 'dark' : 'light';
  if (!map) return;
  walkLines.forEach((l) => l.setStyle({ color: walkColor() }));
  drawZoneEdge();
  fillLegend();
  if (netOn) drawNetwork();
}

export function ready() { return !!map; }
export function canTurnMap() { return canTurn; }

// Names of the map buttons in the current language (called again when the language changes).
export function relabel() {
  if (!map) return;
  const name = (el, text) => { if (el) { el.title = text; el.setAttribute('aria-label', text); } };
  if (zoomCtl) { name(zoomCtl._zoomInButton, t('map.zoomin')); name(zoomCtl._zoomOutButton, t('map.zoomout')); }
  name(turnBtn, t('map.turn'));
  name(northBtn, t('map.north'));
  name(locateBtn, t('map.locate'));
  name(layersBtn, t('map.type'));
  fillLayers();
  fillLegend();
  if (netOn) drawNetwork();          // the stop names on the dots say which zone, in the page's language
}

function pad() {
  const panel = document.getElementById('panel');
  // New interface on a computer: the panel floats on the map, so the free part starts to its right
  if (!phoneQuery.matches) return { paddingTopLeft: [document.documentElement.dataset.ui === 'new' ? panel.getBoundingClientRect().right + 80 : 30, 30], paddingBottomRight: [document.documentElement.dataset.ui === 'new' ? 80 : 30, 30] };
  const sheet = panel ? panel.getBoundingClientRect().height : 0;
  const mapH = document.getElementById('map').getBoundingClientRect().height;
  // keep at least a third of the map free above the sheet
  const bottom = Math.min(sheet, Math.max(0, mapH - 140));
  return { paddingTopLeft: [24, 24], paddingBottomRight: [document.documentElement.dataset.ui === 'new' ? 72 : 24, bottom + 16] };
}

export function fit(latlngs, maxZoom) {
  if (!map || !latlngs || !latlngs.length) return;
  byHand = false;
  map.invalidateSize();
  if (canTurn && Math.abs(map.getBearing()) > 0.05) { fitTurned(latlngs, maxZoom || 17); return; }
  const b = L.latLngBounds(latlngs);
  map.fitBounds(b, { ...pad(), maxZoom: maxZoom || 17, animate: false });
}

// The same as fit(), for a map that has been turned: Leaflet's own fitBounds pads as if north were up.
// Work in map pixels turned the way the screen is turned, find the zoom at which the points fill the free
// part of the map, then choose the centre that puts the middle of the points in the middle of that free part.
function fitTurned(latlngs, maxZoom) {
  const p = pad(), size = map.getSize(), z0 = map.getZoom();
  const freeW = Math.max(40, size.x - p.paddingTopLeft[0] - p.paddingBottomRight[0]);
  const freeH = Math.max(40, size.y - p.paddingTopLeft[1] - p.paddingBottomRight[1]);
  const a = map.getBearing() * Math.PI / 180, cos = Math.cos(a), sin = Math.sin(a);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const ll of latlngs) {
    const q = map.project(L.latLng(ll), z0);
    const x = q.x * cos - q.y * sin, y = q.x * sin + q.y * cos;
    if (x < x0) x0 = x; if (x > x1) x1 = x;
    if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  const scale = Math.min(freeW / Math.max(1e-6, x1 - x0), freeH / Math.max(1e-6, y1 - y0));
  const zoom = Math.max(map.getMinZoom(), Math.min(maxZoom, Math.floor(z0 + Math.log2(scale) + 1e-9)));
  const k = Math.pow(2, zoom - z0);
  // the middle of the points, at the new zoom, shifted so that it lands in the middle of the free part and not of the whole map
  const cx = (x0 + x1) / 2 * k + size.x / 2 - (p.paddingTopLeft[0] + freeW / 2);
  const cy = (y0 + y1) / 2 * k + size.y / 2 - (p.paddingTopLeft[1] + freeH / 2);
  const centre = map.unproject(L.point(cx * cos + cy * sin, -cx * sin + cy * cos), zoom);     // turned back to north-up map pixels
  map.setView(centre, zoom, { animate: false });
}

// ---------------------------------------------------------------- turning the map
// The middle of the part of the map that is not under the panel: the map turns around this point.
function freeCentre() {
  const p = pad(), size = map.getSize();
  return L.point((p.paddingTopLeft[0] + size.x - p.paddingBottomRight[0]) / 2, (p.paddingTopLeft[1] + size.y - p.paddingBottomRight[1]) / 2);
}

let turnFrame = 0;
function turnTo(target) {
  if (!canTurn) return;
  cancelAnimationFrame(turnFrame);
  const from = map.getBearing();
  const goal = ((target % 360) + 360) % 360;
  const delta = ((goal - from) % 360 + 540) % 360 - 180;       // the short way round
  if (Math.abs(delta) < 0.01) { if (from !== goal) map.setBearing(goal); return; }
  const pt = freeCentre(), anchor = map.containerPointToLatLng(pt);
  const set = (b) => {
    map.setBearing(b);
    const off = map.latLngToContainerPoint(anchor).subtract(pt);   // keep the same place under the middle of the free part
    if (Math.abs(off.x) > 0.5 || Math.abs(off.y) > 0.5) map.panBy(off, { animate: false });
  };
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { set(goal); return; }
  const t0 = performance.now(), ms = 220;
  const step = (now) => {
    const k = Math.min(1, (now - t0) / ms);
    if (k >= 1) { set(goal); return; }
    set(from + delta * (1 - Math.pow(1 - k, 3)));
    turnFrame = requestAnimationFrame(step);
  };
  turnFrame = requestAnimationFrame(step);
}

function syncTurn() {
  if (!northBtn) return;
  const b = map.getBearing();
  const north = Math.abs(b) < 0.05 || Math.abs(b - 360) < 0.05;
  northBtn.disabled = north;
  const needle = northBtn.firstChild;
  if (needle) needle.style.transform = 'rotate(' + b.toFixed(1) + 'deg)';     // the needle keeps pointing at north
}

// Two buttons, so that the map can also be turned with one finger, a mouse or the keyboard.
function addTurnControl() {
  const Turn = L.Control.extend({
    options: { position: 'topleft' },
    onAdd() {
      const box = L.DomUtil.create('div', 'leaflet-bar mapturn');
      const button = (cls, ico, fn) => {
        const b = L.DomUtil.create('button', cls, box);
        b.type = 'button';
        b.append(icon(ico));
        L.DomEvent.on(b, 'click', (e) => { L.DomEvent.stop(e); fn(); });
        return b;
      };
      turnBtn = button('mapturn__btn', 'turn', () => turnTo((Math.floor(map.getBearing() / TURN_STEP + 1e-6) + 1) * TURN_STEP));
      northBtn = button('mapturn__btn mapturn__north', 'north', () => turnTo(0));
      L.DomEvent.disableClickPropagation(box);
      return box;
    },
  });
  new Turn().addTo(map);
  map.on('rotate', syncTurn);
  syncTurn();
}

// The plugin turns the map with every small twist of two fingers, which tilts it whenever someone pinches to zoom.
// Hold the turning back until the fingers have twisted by TURN_AFTER degrees, and straighten up near north on release.
function tameTwoFingerTurn() {
  const g = map.touchGestures;
  if (!g || typeof g._onTouchStart !== 'function' || typeof g._onTouchMove !== 'function' || typeof g._onTouchEnd !== 'function') return;
  const twist = (e) => Math.atan2(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY) * 180 / Math.PI;
  const between = (a, b) => ((a - b) % 360 + 540) % 360 - 180;
  const was = g.enabled();
  if (was) g.disable();
  const start = g._onTouchStart, move = g._onTouchMove, end = g._onTouchEnd;
  g._onTouchStart = function (e) {
    const before = this._gesture;
    if (e.touches && e.touches.length === 2) cancelAnimationFrame(turnFrame);     // fingers win over a turn that is still playing
    start.call(this, e);
    if (!before && this._gesture && this._rotating) { this._abbTwist = twist(e); this._abbFree = false; this._rotating = false; }
  };
  g._onTouchMove = function (e) {
    if (this._gesture && this.rotate && this._abbFree === false && e.touches && e.touches.length === 2 && Math.abs(between(twist(e), this._abbTwist)) >= TURN_AFTER) {
      // start turning from where the fingers are now, without a jump
      const vx = e.touches[0].clientX - e.touches[1].clientX, vy = e.touches[0].clientY - e.touches[1].clientY;
      this._startTheta = Math.atan(vx / vy);
      this._startBearing = this._map.getBearing() + (vy < 0 ? 180 : 0);
      this._rotating = true;
      this._abbFree = true;
    }
    move.call(this, e);
  };
  g._onTouchEnd = function () {
    const turned = this._abbFree === true;
    this._abbFree = null;
    end.call(this);
    if (!turned) return;
    const settle = () => { const b = map.getBearing(); if (b !== 0 && (b < SNAP_NORTH || b > 360 - SNAP_NORTH)) turnTo(0); };
    if (map._animatingZoom) map.once('zoomend', settle); else settle();     // let the zoom finish first
  };
  if (was) g.enable();
}

// "Where am I": a button under the zoom buttons. It does nothing until it is pressed; then the page that handles it
// (views/near.js) asks the phone for its position. The position never leaves the device.
function addLocateControl() {
  const Locate = L.Control.extend({
    options: { position: 'topright' },
    onAdd() {
      const box = L.DomUtil.create('div', 'leaflet-bar maplocate');
      locateBtn = L.DomUtil.create('button', 'maplocate__btn', box);
      locateBtn.type = 'button';
      locateBtn.append(icon('near'));
      L.DomEvent.on(locateBtn, 'click', (e) => { L.DomEvent.stop(e); if (locateFn) locateFn(); });
      L.DomEvent.disableClickPropagation(box);
      return box;
    },
  });
  new Locate().addTo(map);
}
// Which map lies underneath: a button that opens a short list.
function baseLayer(id) {
  if (id === 'sat') {
    return L.tileLayer.wms('https://geo.dgterritorio.gov.pt/wms/ortos2025/service', { layers: 'Ortos2025-RGB', format: 'image/jpeg', version: '1.1.1', maxZoom: 19,
      attribution: '&copy; <a href="https://www.dgterritorio.gov.pt/dados-abertos" target="_blank" rel="noopener">Direção-Geral do Território</a>, 2025, CC BY 4.0' });
  }
  if (id === 'bike') return L.tileLayer('https://{s}.tile-cyclosm.openstreetmap.fr/cyclosm/{z}/{x}/{y}.png', { maxZoom: 19, attribution: OSM + ', <a href="https://www.cyclosm.org/" target="_blank" rel="noopener">CyclOSM</a>, OSM France' });
  return L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: OSM + ' contributors' });
}
export function setBase(id) {
  if (!map) return;
  id = MAPS.includes(id) ? id : 'street';
  if (base && id === baseId) return;
  if (base) {
    map.removeLayer(base);
    // Leaflet counts a credit again each time the credit line changes corner, so take the old one off completely
    const ac = map.attributionControl, old = base.options.attribution;
    for (let k = 0; k < 20 && ac._attributions && ac._attributions[old]; k++) ac.removeAttribution(old);
  }
  baseId = id;
  base = baseLayer(id).addTo(map);
  document.documentElement.dataset.map = id;               // the dark theme turns the street map dark, never a photograph
  // a map service that does not answer: go back to the streets instead of leaving the map empty
  let good = 0, bad = 0;
  const mine = base;
  base.on('tileload', () => { good++; });
  base.on('tileerror', () => { bad++; if (id !== 'street' && !good && bad >= 6 && base === mine) { setBase('street'); if (layersBox) layersBox.classList.add('is-failed'); fillLayers(t('map.fail', { x: t('map.' + id) })); openLayers(true); } });
  walkLines.forEach((l) => l.setStyle({ color: walkColor() }));
  drawZoneEdge();
  fillLayers();
}
export function onBase(fn) { baseFn = fn; }
const onDark = () => theme === 'dark' || baseId === 'sat';
const walkColor = () => (onDark() ? '#ffffff' : INK);
function dashedLine(latlngs, opts) { const l = L.polyline(latlngs, { color: walkColor(), lineCap: 'round', interactive: false, ...opts }); walkLines.push(l); return l; }

function openLayers(on) {
  if (!layersMenu) return;
  layersMenu.hidden = !on;
  layersBtn.setAttribute('aria-expanded', String(!!on));
}
function fillLayers(message) {
  if (!layersMenu) return;
  layersMenu.textContent = '';
  layersMenu.setAttribute('aria-label', t('map.type'));
  if (message) { const p = document.createElement('p'); p.className = 'maplayers__msg'; p.setAttribute('role', 'status'); p.textContent = message; layersMenu.append(p); }
  for (const id of MAPS) {
    const b = document.createElement('button'), name = document.createElement('b'), sub = document.createElement('span');
    b.type = 'button';
    b.setAttribute('aria-pressed', String(id === baseId));
    name.textContent = t('map.' + id);
    sub.textContent = t('map.' + id + '.sub');
    b.append(name, sub);
    b.addEventListener('click', () => { setBase(id); if (baseFn) baseFn(id); openLayers(false); layersBtn.focus(); });
    layersMenu.append(b);
  }
}
function addLayersControl() {
  const Layers = L.Control.extend({
    options: { position: 'topright' },
    onAdd() {
      layersBox = L.DomUtil.create('div', 'leaflet-bar maplocate maplayers');
      layersBtn = L.DomUtil.create('button', 'maplocate__btn maplayers__btn', layersBox);
      layersBtn.type = 'button';
      layersBtn.setAttribute('aria-expanded', 'false');
      layersBtn.append(icon('layers'));
      layersMenu = L.DomUtil.create('div', 'maplayers__menu', layersBox);
      layersMenu.setAttribute('role', 'group');
      layersMenu.hidden = true;
      layersBtn.addEventListener('click', () => { const on = layersMenu.hidden; if (on) fillLayers(); openLayers(on); });
      layersBox.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !layersMenu.hidden) { openLayers(false); layersBtn.focus(); } });
      document.addEventListener('pointerdown', (e) => { if (!layersBox.contains(e.target)) openLayers(false); });
      L.DomEvent.disableClickPropagation(layersBox);
      L.DomEvent.disableScrollPropagation(layersBox);
      return layersBox;
    },
  });
  new Layers().addTo(map);
}
export function onLocate(fn) { locateFn = fn; }
export function setLocating(on) { if (locateBtn) locateBtn.classList.toggle('is-busy', !!on); }

export function clear() { walkLines = []; if (overlay) overlay.clearLayers(); }

// ---------------------------------------------------------------- live buses
// list: [{line, lat, lon, bearing, label, ts}] from realtime.js. label(v) gives the tooltip text.
export function setVehicles(list, label) { liveList = list || []; liveLabel = label || null; drawLive(); }
// On a line page only that line's buses are shown; everywhere else, all of them.
export function setVehicleFilter(lineId) { if (liveFilter !== (lineId || null)) { liveFilter = lineId || null; drawLive(); } }
function drawLive() {
  if (!map || !liveLayer) return;
  liveLayer.clearLayers();
  const turned = canTurn ? map.getBearing() : 0;
  for (const v of liveList) {
    if (liveFilter && v.line !== liveFilter) continue;
    const meta = S.lineMeta[v.line];
    if (!meta) continue;
    const box = document.createElement('div');
    box.className = 'mk-bus';
    box.style.background = meta.color;
    box.style.color = meta.text || '#fff';
    box.textContent = meta.short;
    if (typeof v.bearing === 'number' && isFinite(v.bearing)) {
      const arrow = document.createElement('i');
      arrow.className = 'mk-bus__dir';
      arrow.style.transform = 'rotate(' + (v.bearing + turned).toFixed(0) + 'deg)';
      arrow.style.setProperty('--c', meta.color);
      box.append(arrow);
    }
    if (v.late > 0) {                                   // running late: by how many minutes
      const tag = document.createElement('b');
      tag.className = 'mk-bus__late';
      tag.textContent = '+' + v.late;
      box.append(tag);
    }
    const hit = document.createElement('div');          // a 44 px area to tap, around the 30 px marker
    hit.className = 'mk-bushit';
    hit.append(box);
    const m = L.marker([v.lat, v.lon], { icon: L.divIcon({ className: '', html: hit, iconSize: [44, 44], iconAnchor: [22, 22] }), keyboard: false, zIndexOffset: 600 });
    if (liveLabel) m.bindTooltip(liveLabel(v), { direction: 'top', offset: [0, -16] });
    m.on('click', () => { location.hash = '#/line/' + v.line; });
    m.addTo(liveLayer);
  }
}

function stopDot(id, opts) {
  const s = S.net.stops[id];
  if (!s || s.lat === undefined) return null;
  const m = L.circleMarker([s.lat, s.lon], { radius: 5, color: INK, weight: 1.5, fillColor: '#fff', fillOpacity: 1, ...(opts || {}) });
  if (s.ap) m.setStyle({ dashArray: '2 3' });
  m.bindTooltip(s.n + (s.ap ? ' (' + t(s.ap === 'order' || s.ap === 'alias' ? 'line.unconfirmed' : 'line.approx') + ')' : ''), { direction: 'top', offset: [0, -4] });
  m.on('click', () => { location.hash = '#/stop/' + s.g; });
  return m;
}

function zoneFill(s) { return s.zq ? ZONE_UNCLEAR : (s.z ? fillOf(s.z) || '#fff' : OTHER_FILL); }
// What a stop's dot says after its name: its fare zone, or the operator when it is a stop without Aveirobus zones.
function dotText(s) { return s.z ? zoneText(s) : agencyName(agencies().find((a) => a !== HOME) || HOME); }
function dotRadius(z) { return z <= 12 ? 3 : z === 13 ? 3.5 : z <= 16 ? 4.5 : 5.5; }

// Every stop, coloured by fare zone (the resting state of the map). Zoomed out, the two sides of a stop are one dot.
function drawNetwork() {
  if (!map) return;
  stopsLayer.clearLayers();
  const z = map.getZoom(), r = dotRadius(z);
  netZoom = z;
  // net: one of the background dots. A stop without a zone (BusWay only) is drawn a little smaller, in a quiet grey.
  const style = (s, ap) => ({ radius: s.z ? r : Math.max(2.5, r - 1), color: s.z ? INK : '#5b6876', weight: z <= 12 ? 1 : 1.5, fillColor: zoneFill(s), fillOpacity: 1, dashArray: ap ? '2 3' : null, net: true, shape: cb && !s.zq ? CB_SHAPE[s.z] : null });
  if (z < GROUPS_BELOW) {
    for (const gid in S.net.groups) {
      const g = S.net.groups[gid];
      if (g.lat === undefined) continue;
      const first = g.stops.map((id) => S.net.stops[id]).find((x) => x.z) || S.net.stops[g.stops[0]];     // the pair's Aveirobus stop, when it has one
      const ap = g.stops.some((id) => S.net.stops[id].ap);
      const m = new ShapeDot([g.lat, g.lon], style(first, ap));
      m.bindTooltip(g.n + ' · ' + dotText(first), { direction: 'top', offset: [0, -4] });
      m.on('click', () => { location.hash = '#/stop/' + gid; });
      m.addTo(stopsLayer);
    }
  } else {
    for (const id in S.net.stops) {
      const s = S.net.stops[id];
      if (s.lat === undefined) continue;
      const m = new ShapeDot([s.lat, s.lon], style(s, s.ap));
      const pos = s.ap ? ' (' + t(s.ap === 'order' || s.ap === 'alias' ? 'line.unconfirmed' : 'line.approx') + ')' : '';
      m.bindTooltip(s.n + pos + ' · ' + dotText(s), { direction: 'top', offset: [0, -4] });
      m.on('click', () => { location.hash = '#/stop/' + s.g; });
      m.addTo(stopsLayer);
    }
  }
  sendBack();
}
// The stops and the zone line stay under whatever a page draws on top (a stop, a place, a trip), however often they are redrawn.
function sendBack() {
  if (map.hasLayer(stopsLayer)) stopsLayer.bringToBack();
  if (map.hasLayer(zoneLayer)) zoneLayer.bringToBack();
}

// The dotted line between Zone 1 and Zone 2. Worked out from the stops when the data is built: it is not an official boundary.
function drawZoneEdge() {
  if (!map || !zoneLayer) return;
  zoneLayer.clearLayers();
  const edge = S.net && S.net.zones ? S.net.zones.edge : null;
  if (!edge) return;
  const dark = onDark();
  for (const line of edge) {
    L.polyline(line, { color: dark ? '#0b1118' : '#ffffff', weight: 8, opacity: 0.7, lineCap: 'round', lineJoin: 'round', interactive: false }).addTo(zoneLayer);
    L.polyline(line, { color: dark ? '#e9eef3' : INK, weight: 4, opacity: 0.9, dashArray: '0.1 8', lineCap: 'round', interactive: false }).addTo(zoneLayer);
  }
  sendBack();
}

// The key to the colours: open on a computer; on a phone a small button that opens it, so the map stays clear.
function addZoneLegend() {
  const Legend = L.Control.extend({
    options: { position: 'bottomleft' },
    onAdd() {
      legendBox = L.DomUtil.create('details', 'mapzones');
      legendBox.hidden = !netOn || netDim;
      L.DomEvent.disableClickPropagation(legendBox);
      L.DomEvent.disableScrollPropagation(legendBox);
      fillLegend();
      return legendBox;
    },
  });
  legendCtl = new Legend().addTo(map);
}
function fillLegend() {
  if (!legendBox) return;
  const open = legendBox.open;
  const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text) x.textContent = text; return x; };
  const swatch = (z) => { const fill = fillOf(z) || z; const i = el('i', 'mz' + (cb && CB_SHAPE[z] ? ' mz--' + CB_SHAPE[z] : '')); i.style.background = fill; i.setAttribute('aria-hidden', 'true'); return i; };
  const sum = el('summary', 'mapzones__sum');
  sum.append(swatch('Z1'), swatch('Z2'), el('span', null, t('map.zones')));
  const ul = el('ul', 'mapzones__list');
  const item = (mark, text) => { const li = el('li'); li.append(mark, el('span', null, text)); ul.append(li); };
  item(swatch('Z1'), zoneText({ z: 'Z1' }));
  item(swatch('Z2'), zoneText({ z: 'Z2' }));
  item(swatch('ZF'), t('map.zone.ferry'));
  if (S.net && Object.values(S.net.stops).some((s) => s.zq)) item(swatch(ZONE_UNCLEAR), t('map.zone.unclear'));
  if (S.net && Object.values(S.net.stops).some(otherOnly)) { const sw = swatch(OTHER_FILL); sw.classList.add('mz--o'); item(sw, t('map.zone.other', { x: agencyName(agencies().find((a) => a !== HOME) || '') })); }
  if (S.net && S.net.zones && S.net.zones.edge && S.net.zones.edge.length) { const e = el('i', 'mz-edge'); e.setAttribute('aria-hidden', 'true'); item(e, t('map.zone.edge')); }
  legendBox.textContent = '';
  legendBox.append(sum, ul);
  legendBox.open = open;
}

// Every stop as a small dot, with the zone line and its key (the resting state of the map).
export function showNetwork(fitAll) {
  if (!map) return;
  netOn = true;
  drawZoneEdge();
  drawNetwork();
  fillLegend();
  if (legendBox) legendBox.hidden = netDim;
  if (fitAll) {
    // the city network (the stops with a fare zone): the regional lines reach 50 km out, which would shrink Aveiro to a dot
    let pts = [];
    for (const id in S.net.stops) { const s = S.net.stops[id]; if (s.lat !== undefined && s.z) pts.push([s.lat, s.lon]); }
    if (!pts.length) for (const id in S.net.stops) { const s = S.net.stops[id]; if (s.lat !== undefined) pts.push([s.lat, s.lon]); }
    if (pts.length) fit(pts, 15);
  }
}
export function dimNetwork(dim) {
  if (!map) return;
  netDim = !!dim;
  for (const layer of [zoneLayer, stopsLayer]) { if (dim) map.removeLayer(layer); else if (!map.hasLayer(layer)) layer.addTo(map); }
  if (!dim) { if (netOn && netZoom !== map.getZoom()) drawNetwork(); else sendBack(); }
  if (legendBox) legendBox.hidden = !!dim || !netOn;
}

// Where the site opens: the campus, the centre and the station (the places list), not the whole region.
export function showHome() {
  if (!map) return;
  const pts = (S.places || []).filter((p) => p.lat !== undefined && p.lat !== null).map((p) => [p.lat, p.lon]);
  if (pts.length > 1) fit(pts, 15);
  else showNetwork(true);
}

function casing(latlngs) { return L.polyline(latlngs, { color: '#fff', weight: 9, opacity: 0.9, lineCap: 'round', lineJoin: 'round', interactive: false }); }

export function showLine(lineData, meta, activeDir) {
  if (!map) return;
  clear();
  dimNetwork(true);
  const pts = [];
  const dirs = [...lineData.dirs].sort((a, b) => (a.id === activeDir ? 1 : 0) - (b.id === activeDir ? 1 : 0));
  for (const dir of dirs) {
    const on = dir.id === activeDir;
    // one path element for the whole direction, so stretches that overlap do not look darker
    const parts = dirParts(dir);
    if (parts.length) {
      if (on) casing(parts).addTo(overlay);
      L.polyline(parts, { color: meta.color, weight: on ? 5 : 4, opacity: on ? 1 : 0.55, lineCap: 'round', lineJoin: 'round', interactive: false }).addTo(overlay);
    }
    for (const id of dir.stops) {
      const m = stopDot(id, { radius: on ? 6 : 4, color: meta.color, weight: on ? 3 : 2, opacity: on ? 1 : 0.7 });
      if (m) { m.addTo(overlay); pts.push(m.getLatLng()); }
    }
  }
  fit(pts, 16);
}

function endIcon(letter) { return L.divIcon({ className: '', html: '<div class="mk-end">' + letter + '</div>', iconSize: [22, 22], iconAnchor: [11, 11] }); }

// One planned trip: bus legs in the line colours, walking dashed, the change stop ringed.
export function showTrip(it, fromLL, toLL, fromLabel, toLabel) {
  if (!map) return;
  clear();
  dimNetwork(true);
  const pts = [];
  let cursor = fromLL, rideNo = 0;
  const walkLine = (a, b) => {
    if (!a || !b) return;
    dashedLine([a, b], { weight: 4, dashArray: '1 9' }).addTo(overlay);
    L.polyline([a, b], { color: '#fff', weight: 7, opacity: 0.55, interactive: false }).addTo(overlay).bringToBack();
  };
  const ll = (id) => { const s = S.net.stops[id]; return s && s.lat !== undefined ? [s.lat, s.lon] : null; };
  for (const leg of it.legs || []) {
    if (leg.type === 'walk') {
      if (leg.end === 'start') { walkLine(fromLL, ll(leg.toStop)); cursor = ll(leg.toStop); }
      else walkLine(ll(leg.fromStop), toLL);
    } else if (leg.type === 'ride') {
      const meta = S.lineMeta[leg.line];
      const path = shapeBetween(leg.dir, leg.i, leg.j, leg.t);
      if (path.length > 1) {
        casing(path).addTo(overlay);
        L.polyline(path, { color: meta.color, weight: 6, lineCap: 'round', lineJoin: 'round', interactive: false }).addTo(overlay);
        if (cb) {
          // the second bus has a white stripe, and each bus its number on the route: the two can be told apart without colour
          if (rideNo) L.polyline(path, { color: '#fff', weight: 2, lineCap: 'round', lineJoin: 'round', interactive: false }).addTo(overlay);
          L.marker(path[Math.floor(path.length / 2)], { icon: L.divIcon({ className: 'mk-line', html: badge(leg.line), iconSize: null }), keyboard: false, interactive: false }).addTo(overlay);
        }
        rideNo++;
        pts.push(...path);
      }
      for (const c of leg.calls) {
        const end = c.id === leg.from || c.id === leg.to;
        const m = stopDot(c.id, { radius: end ? 7 : 3.5, color: meta.color, weight: end ? 3 : 2 });
        if (m) { m.addTo(overlay); if (end) pts.push(m.getLatLng()); }
      }
      cursor = ll(leg.to);
    } else if (leg.type === 'change') {
      // where to get off and where to board the next bus: a ring around each, named on hover or tap
      const a = ll(leg.at), b = ll(leg.to);
      const ring = (at, id, text) => L.circleMarker(at, { radius: 12, color: INK, weight: 3, fill: false })
        .bindTooltip(text, { direction: 'top', offset: [0, -10] }).on('click', () => { location.hash = '#/stop/' + S.net.stops[id].g; }).addTo(overlay);
      if (a && b && leg.at !== leg.to) walkLine(a, b);
      if (a) ring(a, leg.at, leg.at === leg.to ? t('plan.changeat', { x: S.net.stops[leg.at].n }) : t('plan.alight', { x: S.net.stops[leg.at].n }));
      if (b && leg.at !== leg.to) ring(b, leg.to, t('plan.board', { x: S.net.stops[leg.to].n }));
    }
  }
  if (it.kind === 'walk') walkLine(fromLL, toLL);
  if (fromLL) { L.marker(fromLL, { icon: endIcon('A'), keyboard: false }).bindTooltip(fromLabel || 'A').addTo(overlay); pts.push(fromLL); }
  if (toLL) { L.marker(toLL, { icon: endIcon('B'), keyboard: false }).bindTooltip(toLabel || 'B').addTo(overlay); pts.push(toLL); }
  fit(pts, 17);
}

export function showEnds(fromLL, toLL, fromLabel, toLabel) {
  if (!map) return;
  clear();
  dimNetwork(false);
  const pts = [];
  if (fromLL) { L.marker(fromLL, { icon: endIcon('A'), keyboard: false }).bindTooltip(fromLabel || 'A').addTo(overlay); pts.push(fromLL); }
  if (toLL) { L.marker(toLL, { icon: endIcon('B'), keyboard: false }).bindTooltip(toLabel || 'B').addTo(overlay); pts.push(toLL); }
  if (pts.length) fit(pts, 16);
}

export function showGroup(gid) {
  if (!map) return;
  clear();
  dimNetwork(false);
  const g = S.net.groups[gid];
  if (!g) return;
  const pts = [];
  for (const id of g.stops) {
    const s = S.net.stops[id];
    if (s.lat === undefined) continue;
    const m = L.circleMarker([s.lat, s.lon], { radius: 9, color: INK, weight: 3, fillColor: '#fff', fillOpacity: 1 });
    const k = g.stops.indexOf(id);
    m.bindTooltip(s.n, { permanent: g.stops.length > 1, direction: g.stops.length > 1 ? (k % 2 ? 'bottom' : 'top') : 'top', offset: [0, k % 2 ? 8 : -8] });
    m.addTo(overlay);
    pts.push([s.lat, s.lon]);
  }
  fit(pts, 17);
}

export function showPlace(p, nearGroups) {
  if (!map) return;
  clear();
  dimNetwork(false);
  if (p.lat === undefined) return;
  const pts = [[p.lat, p.lon]];
  L.marker([p.lat, p.lon], { icon: L.divIcon({ className: '', html: '<div class="mk-place"></div>', iconSize: [14, 14], iconAnchor: [7, 7] }), keyboard: false }).addTo(overlay);
  for (const n of nearGroups || []) {
    const g = S.net.groups[n.g];
    if (!g || g.lat === undefined) continue;
    dashedLine([[p.lat, p.lon], [g.lat, g.lon]], { weight: 3, dashArray: '1 8' }).addTo(overlay);
    for (const id of g.stops) { const m = stopDot(id, { radius: 7, weight: 3 }); if (m) { m.addTo(overlay); pts.push(m.getLatLng()); } }
  }
  fit(pts, 17);
}

// Where the phone is: a ring with a plus, and a faint circle as wide as the position is uncertain. Kept until the page is reloaded.
// The visitor's own position. A new position glides there from the last one; nothing is redrawn.
let glide = 0;
export function showMe(lat, lon, accuracy) {
  if (!map) return;
  cancelAnimationFrame(glide);
  const ring = accuracy && accuracy > 15 && accuracy < 2000;
  if (!ring && meRing) { map.removeLayer(meRing); meRing = null; }
  if (ring && !meRing) meRing = L.circle([lat, lon], { radius: accuracy, color: '#0d4f9e', weight: 1, fillColor: '#0d4f9e', fillOpacity: 0.08, interactive: false }).addTo(map);
  if (!meMarker) {
    meMarker = L.marker([lat, lon], { icon: L.divIcon({ className: '', html: '<div class="mk-me"></div>', iconSize: [26, 26], iconAnchor: [13, 13] }), keyboard: false, interactive: false, zIndexOffset: 800 }).addTo(map);
    return;
  }
  const put = (a, b) => { meMarker.setLatLng([a, b]); if (meRing) meRing.setLatLng([a, b]); };
  if (meRing) meRing.setRadius(accuracy);
  const from = meMarker.getLatLng(), far = map.distance(from, [lat, lon]);
  if (far < 1 || far > 300 || document.hidden || window.matchMedia('(prefers-reduced-motion: reduce)').matches) { put(lat, lon); return; }
  const t0 = performance.now();
  const step = (now) => {
    const u = Math.max(0, Math.min(1, (now - t0) / 700));
    put(from.lat + (lat - from.lat) * u, from.lng + (lon - from.lng) * u);
    if (u < 1) glide = requestAnimationFrame(step);
  };
  glide = requestAnimationFrame(step);
}
export function hideMe() {
  cancelAnimationFrame(glide);
  if (meMarker) map.removeLayer(meMarker);
  if (meRing) map.removeLayer(meRing);
  meMarker = meRing = null;
}
// Keep a walking visitor in the free part of the map, unless the map has been moved by hand since it was last framed.
let byHand = false;
export function keepInView(lat, lon) {
  if (!map || byHand) return;
  const p = map.latLngToContainerPoint([lat, lon]), size = map.getSize(), q = pad();
  const x0 = q.paddingTopLeft[0], y0 = q.paddingTopLeft[1], x1 = size.x - q.paddingBottomRight[0], y1 = size.y - q.paddingBottomRight[1];
  if (p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1) return;
  map.panBy([p.x - (x0 + x1) / 2, p.y - (y0 + y1) / 2]);
}

// The stops nearest to the phone: each one marked, a dotted line to the two closest.
// quiet: only draw again, without moving the map (the visitor is walking)
export function showNear(lat, lon, near, quiet) {
  if (!map) return;
  clear();
  dimNetwork(false);
  const pts = [[lat, lon]];
  (near || []).forEach((n, k) => {
    const g = S.net.groups[n.g];
    if (!g || g.lat === undefined) return;
    if (k < 2) dashedLine([[lat, lon], [g.lat, g.lon]], { weight: 3, dashArray: '1 8' }).addTo(overlay);
    for (const id of g.stops) { const m = stopDot(id, { radius: 7, weight: 3 }); if (m) { m.addTo(overlay); pts.push(m.getLatLng()); } }
  });
  if (!quiet) fit(pts, 17);
}

export function resetView() {
  if (!map) return;
  clear();
  dimNetwork(false);
}

export function refit() { if (map) map.invalidateSize(); }
