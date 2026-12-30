/* Radar service worker: the app opens offline, but data is always taken from the network first.
   Bump VERSION when index.html changes so phones pick up the new page. */
const VERSION = 'radar-v3';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './logo.svg'];
const DATA = /\/(live\.json|live\.js|data\.js|history\.js)$/;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;          // fonts and article links go straight to the network
  const isData = DATA.test(url.pathname);
  const isPage = req.mode === 'navigate';
  if (isData || isPage) {
    // network first, never the browser's HTTP cache; the saved copy is only for when there is no connection
    e.respondWith(fetch(req, {cache: 'no-store'}).then(res => {
      if (res.ok) { const copy = res.clone(); const key = isPage ? './index.html' : url.pathname;
        caches.open(VERSION).then(c => c.put(key, copy)); }
      return res;
    }).catch(() => caches.match(isPage ? './index.html' : url.pathname, {ignoreSearch: true})));
    return;
  }
  e.respondWith(caches.match(req, {ignoreSearch: true}).then(hit => hit || fetch(req)));
});
