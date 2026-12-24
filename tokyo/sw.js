/* Keeps the pages on the phone, so they open without internet after the first visit. */
const C = "tokyo-1", FILES = ["./", "food.html", "shopping.html", "disney.html"];
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(FILES))); });
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || !e.request.url.startsWith(self.registration.scope)) return;
  const key = e.request.url.split(/[?#]/)[0].replace(/index\.html$/, "");
  e.respondWith((async () => {
    const c = await caches.open(C), saved = await c.match(key);
    const net = fetch(e.request).then(r => { if (r.ok) e.waitUntil(c.put(key, r.clone())); return r; });
    if (!saved) return net;
    return Promise.race([net.catch(() => saved), new Promise(r => setTimeout(() => r(saved), 4000))]);
  })());
});
