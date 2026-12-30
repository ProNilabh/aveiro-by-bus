// Optional offline support. Same-origin files only: map tiles are never stored here
// (OpenStreetMap's tile policy forbids bulk downloading; the browser's own cache handles tiles).
// The name carries the release number (version.json): a new release replaces everything stored by the old one.
const CACHE = 'aveiro-by-bus-0.12.0';
const SHELL = [
  './', 'index.html', 'manifest.webmanifest', 'css/new.css', 'css/app.css',
  'js/main.js', 'js/config.js', 'js/i18n.js', 'js/lang/es.js', 'js/lang/it.js', 'js/lang/fr.js', 'js/lang/de.js', 'js/store.js', 'js/settings.js', 'js/planner.js', 'js/ui.js', 'js/mapview.js', 'js/realtime.js', 'js/position.js',
  'js/views/plan.js', 'js/views/lines.js', 'js/views/stops.js', 'js/views/places.js', 'js/views/fares.js', 'js/views/near.js', 'js/views/about.js', 'js/views/settings.js', 'js/views/ride.js', 'js/views/look.js', 'js/views/buy.js',
  'vendor/leaflet/leaflet.js', 'vendor/leaflet/leaflet.css',
  'vendor/fonts/barlow-latin-400-normal.woff2', 'vendor/fonts/barlow-latin-500-normal.woff2',
  'vendor/fonts/barlow-latin-600-normal.woff2', 'vendor/fonts/barlow-latin-700-normal.woff2',
  'vendor/fonts/barlow-semi-condensed-latin-500-normal.woff2', 'vendor/fonts/barlow-semi-condensed-latin-600-normal.woff2',
  'icons/icon.svg', 'icons/icon-192.png',
  'data/network.json', 'data/places.json', 'data/alerts.json', 'data/fares.json', 'data/sales.json',
];
// Files the site can run without (the map-turning plugin): stored when present, never a reason for the install to fail.
const OPTIONAL = ['vendor/leaflet-rotate/leaflet-rotate-src.js'];

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(SHELL);
    for (const file of OPTIONAL) { try { await cache.add(file); } catch (e) { /* optional */ } }
    try {
      const net = await (await fetch('data/network.json', { cache: 'no-cache' })).json();
      await cache.addAll(net.lines.map((l) => 'data/lines/' + encodeURIComponent(l.id) + '.json'));
    } catch (e) { /* line files are cached later, as they are opened */ }
    self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== CACHE) await caches.delete(key);
    await self.clients.claim();
  })());
});

// Network first, so a new timetable shows up as soon as it is published; the stored copy is the fallback when offline.
// Files are re-checked with the server on every load (a short "has it changed?" request), so that after an update
// nobody runs a mix of old and new files.
self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  event.respondWith((async () => {
    try {
      const res = await (req.mode === 'navigate' ? fetch(req) : fetch(req, { cache: 'no-cache' }));
      if (res.ok) { const cache = await caches.open(CACHE); cache.put(req, res.clone()); }
      return res;
    } catch (e) {
      const hit = await caches.match(req, { ignoreSearch: true });
      if (hit) return hit;
      if (req.mode === 'navigate') return caches.match('index.html');
      throw e;
    }
  })());
});
