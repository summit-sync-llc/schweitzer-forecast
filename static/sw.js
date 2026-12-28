/* Service worker for the installed app. One job: open the last good forecast when there's no signal.
   Rule: the network always wins. The page, its data and the snow maps come from the network whenever it answers,
   and the saved copy is used only when it fails or takes longer than WAIT. So an installed copy can't get stuck.
   To remove it from every phone, replace this whole file with:
     self.addEventListener('install', () => self.skipWaiting());
     self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.map(c => caches.delete(c)))).then(() => self.clients.claim())));
   Each phone drops the saved copy the next time it opens the app with a signal, and the app is then a plain web page.
   Don't just delete this file: phones would keep running the copy they have. */
const CACHE = 'schw-v2', WAIT = 6000;
// Files that rarely change: shown from the saved copy right away, refreshed in the background.
const STEADY = /\/(leaflet\.(js|css)|radar\.(js|css)|trail-(bowl|outback)\.jpg|vexo-logo\.png|icon-\d+\.png|apple-touch-icon\.png)$/;

// Saved on the first visit, so the app works with no signal from then on. One missing file doesn't stop the rest.
const SHELL = ['/', '/leaflet.js', '/leaflet.css', '/radar.js', '/radar.css', '/trail-bowl.jpg', '/trail-outback.jpg', '/vexo-logo.png', '/icon-192.png', '/apple-touch-icon.png'];

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => Promise.all(SHELL.map(f => c.add(new Request(f, {cache: 'no-cache'})).catch(() => {})))));
});
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));

self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  // Cams, radar and fonts go straight to the network. version.json must never be saved: it's how the page spots a newer build.
  if (r.method !== 'GET' || u.origin !== location.origin || u.pathname === '/version.json') return;
  const page = r.mode === 'navigate';
  if (page && u.pathname !== '/' && u.pathname !== '/index.html') return;
  const key = page ? '/' : u.origin + u.pathname;
  const net = fetch(page ? new Request(r.url, {cache: 'no-store', credentials: 'same-origin'}) : r, page ? {} : {cache: 'no-cache'})
    .then(async res => {
      if (res.status === 200 && !res.redirected) { const copy = res.clone(); await (await caches.open(CACHE)).put(key, copy); }
      return res;
    });
  e.waitUntil(net.catch(() => {}));
  e.respondWith((async () => {
    const saved = await caches.match(key);
    if (!saved) return net;
    if (STEADY.test(u.pathname)) return saved;
    const slow = new Promise(ok => setTimeout(ok, WAIT, saved));
    return Promise.race([net.then(res => res.ok ? res : saved, () => saved), slow]);
  })());
});
