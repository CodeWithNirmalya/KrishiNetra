const CACHE = 'krishinetra-shell-v2';
const APP_SHELL = ['/', '/manifest.webmanifest', '/images/krishinetra-icon.svg'];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(APP_SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/')) return;

  // Pages: network first, so a new deploy is picked up at once; the cached shell is only the offline fallback.
  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const response = await fetch(request);
        if (response.ok) {
          const cache = await caches.open(CACHE);
          await cache.put('/', response.clone()).catch(() => undefined);
        }
        return response;
      } catch (error) {
        const appShell = await caches.match('/');
        if (appShell) return appShell;
        throw error;
      }
    })());
    return;
  }

  // Built files have content hashes in their names, so a cached copy is always the right one.
  event.respondWith((async () => {
    const cached = await caches.match(request);
    if (cached) return cached;
    const response = await fetch(request);
    if (response.ok) {
      try {
        const cache = await caches.open(CACHE);
        await cache.put(request, response.clone());
      } catch (error) {
        console.error('Could not cache the KrishiNetra app response.', error);
      }
    }
    return response;
  })());
});
