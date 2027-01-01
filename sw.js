// Netzwerk zuerst, Cache als Reserve (ohne oder mit schwachem Empfang). Datenbankabfragen werden nie gecacht.
const CACHE = "skitage-v5";
const SHELL = ["./", "index.html", "config.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "apple-touch-icon.png",
  "avatar-winter-mami.jpg", "avatar-winter-daedi.jpg", "avatar-winter-nina.jpg",
  "avatar-sommer-mami.jpg", "avatar-sommer-daedi.jpg", "avatar-sommer-nina.jpg", "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0"];
self.addEventListener("install", e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => Promise.allSettled(SHELL.map(u => c.add(new Request(u, { cache: "reload" }))))));
});
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(k => Promise.all(k.filter(n => n !== CACHE).map(n => caches.delete(n)))).then(() => clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || (u.origin !== location.origin && u.hostname !== "cdn.jsdelivr.net")) return;
  const net = fetch(e.request).then(r => {
    if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
    return r;
  });
  e.waitUntil(net.catch(() => {}));
  e.respondWith(caches.match(e.request).then(hit => !hit ? net :
    Promise.race([net.catch(() => hit), new Promise(ok => setTimeout(() => ok(hit), 3000))])));
});
