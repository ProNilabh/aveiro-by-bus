// The Leaflet map behind the panel: all stops, one line, or one planned trip.
import { S, shapeBetween } from './store.js';
import { t } from './i18n.js';

const L = window.L;
let map = null, stopsLayer = null, overlay = null, meMarker = null;
const AVEIRO = [40.6405, -8.6500];
const INK = '#14202e';

export function initMap() {
  if (!L) return;
  map = L.map('map', { zoomControl: false, preferCanvas: true, attributionControl: true, minZoom: 10, maxZoom: 19 });
  map.attributionControl.setPrefix(false);
  // OpenStreetMap standard tiles: attribution shown, tiles fetched only as the user pans (no prefetching).
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
  }).addTo(map);
  L.control.zoom({ position: 'topright' }).addTo(map);
  stopsLayer = L.layerGroup().addTo(map);
  overlay = L.layerGroup().addTo(map);
  map.setView(AVEIRO, 14);
  window.addEventListener('resize', () => map.invalidateSize());
  // On phones the panel is a sheet over the lower part of the map, so the credit goes to the top-left corner where it stays visible.
  const phone = window.matchMedia('(max-width: 859px)');
  const place = () => map.attributionControl.setPosition(phone.matches ? 'topleft' : 'bottomright');
  place();
  if (phone.addEventListener) phone.addEventListener('change', place);
}

export function ready() { return !!map; }

function pad() {
  const phone = window.matchMedia('(max-width: 859px)').matches;
  if (!phone) return { paddingTopLeft: [30, 30], paddingBottomRight: [30, 30] };
  const panel = document.getElementById('panel');
  const sheet = panel ? panel.getBoundingClientRect().height : 0;
  const mapH = document.getElementById('map').getBoundingClientRect().height;
  // keep at least a third of the map free above the sheet
  const bottom = Math.min(sheet, Math.max(0, mapH - 140));
  return { paddingTopLeft: [24, 24], paddingBottomRight: [24, bottom + 16] };
}

export function fit(latlngs, maxZoom) {
  if (!map || !latlngs || !latlngs.length) return;
  map.invalidateSize();
  const b = L.latLngBounds(latlngs);
  map.fitBounds(b, { ...pad(), maxZoom: maxZoom || 17, animate: false });
}

export function clear() { if (overlay) overlay.clearLayers(); }

function stopDot(id, opts) {
  const s = S.net.stops[id];
  if (!s || s.lat === undefined) return null;
  const m = L.circleMarker([s.lat, s.lon], { radius: 5, color: INK, weight: 1.5, fillColor: '#fff', fillOpacity: 1, ...(opts || {}) });
  if (s.ap) m.setStyle({ dashArray: '2 3' });
  m.bindTooltip(s.n + (s.ap ? ' (' + t(s.ap === 'order' ? 'line.unconfirmed' : 'line.approx') + ')' : ''), { direction: 'top', offset: [0, -4] });
  m.on('click', () => { location.hash = '#/stop/' + s.g; });
  return m;
}

// Every stop as a small dot (the resting state of the map).
export function showNetwork(fitAll) {
  if (!map) return;
  stopsLayer.clearLayers();
  const pts = [];
  for (const id in S.net.stops) {
    const m = stopDot(id, { radius: 4 });
    if (m) { m.addTo(stopsLayer); pts.push(m.getLatLng()); }
  }
  if (fitAll && pts.length) fit(pts, 15);
}
export function dimNetwork(dim) {
  if (!map) return;
  if (dim) map.removeLayer(stopsLayer); else stopsLayer.addTo(map);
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
    if (dir.shape && dir.shape.length > 1) {
      if (on) casing(dir.shape).addTo(overlay);
      L.polyline(dir.shape, { color: meta.color, weight: on ? 5 : 4, opacity: on ? 1 : 0.55, lineCap: 'round', lineJoin: 'round', interactive: false }).addTo(overlay);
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
  let cursor = fromLL;
  const walkLine = (a, b) => {
    if (!a || !b) return;
    L.polyline([a, b], { color: INK, weight: 4, dashArray: '1 9', lineCap: 'round', interactive: false }).addTo(overlay);
    L.polyline([a, b], { color: '#fff', weight: 7, opacity: 0.55, interactive: false }).addTo(overlay).bringToBack();
  };
  const ll = (id) => { const s = S.net.stops[id]; return s && s.lat !== undefined ? [s.lat, s.lon] : null; };
  for (const leg of it.legs || []) {
    if (leg.type === 'walk') {
      if (leg.end === 'start') { walkLine(fromLL, ll(leg.toStop)); cursor = ll(leg.toStop); }
      else walkLine(ll(leg.fromStop), toLL);
    } else if (leg.type === 'ride') {
      const meta = S.lineMeta[leg.line];
      const path = shapeBetween(leg.dir, leg.i, leg.j);
      if (path.length > 1) {
        casing(path).addTo(overlay);
        L.polyline(path, { color: meta.color, weight: 6, lineCap: 'round', lineJoin: 'round', interactive: false }).addTo(overlay);
        pts.push(...path);
      }
      for (const c of leg.calls) {
        const end = c.id === leg.from || c.id === leg.to;
        const m = stopDot(c.id, { radius: end ? 7 : 3.5, color: meta.color, weight: end ? 3 : 2 });
        if (m) { m.addTo(overlay); if (end) pts.push(m.getLatLng()); }
      }
      cursor = ll(leg.to);
    } else if (leg.type === 'change') {
      const a = ll(leg.at), b = ll(leg.to);
      if (a && b && leg.at !== leg.to) walkLine(a, b);
      if (a) L.circleMarker(a, { radius: 12, color: INK, weight: 3, fill: false, interactive: false }).addTo(overlay);
      if (b && leg.at !== leg.to) L.circleMarker(b, { radius: 12, color: INK, weight: 3, fill: false, interactive: false }).addTo(overlay);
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
    L.polyline([[p.lat, p.lon], [g.lat, g.lon]], { color: INK, weight: 3, dashArray: '1 8', lineCap: 'round', interactive: false }).addTo(overlay);
    for (const id of g.stops) { const m = stopDot(id, { radius: 7, weight: 3 }); if (m) { m.addTo(overlay); pts.push(m.getLatLng()); } }
  }
  fit(pts, 17);
}

export function showMe(lat, lon) {
  if (!map) return;
  if (meMarker) map.removeLayer(meMarker);
  meMarker = L.marker([lat, lon], { icon: L.divIcon({ className: '', html: '<div class="mk-me"></div>', iconSize: [16, 16], iconAnchor: [8, 8] }), keyboard: false, interactive: false }).addTo(map);
}

export function resetView() {
  if (!map) return;
  clear();
  dimNetwork(false);
}

export function refit() { if (map) map.invalidateSize(); }
