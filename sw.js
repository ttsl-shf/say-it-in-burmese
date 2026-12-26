// Offline support for မြန်မာလို ဘယ်လိုခေါ်မလဲ: the word list works without a connection once opened.
const C = "sib-v2";
const CORE = ["./", "index.html", "words/index.json", "zg.json", "zhs.json", "manifest.webmanifest",
  "assets/fonts/Padauk-Regular.ttf", "assets/fonts/Padauk-Bold.ttf", "assets/icons/icon-192.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(C).then(c => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== C).map(x => caches.delete(x)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  const fresh = e.request.mode === "navigate" || /\.(json|html)$/.test(u.pathname) || u.pathname.endsWith("/");
  if (fresh) {
    // Network first, so new words show at once; the saved copy is used offline.
    e.respondWith(fetch(e.request).then(r => { const k = r.clone(); caches.open(C).then(c => c.put(e.request, k)); return r; })
      .catch(() => caches.match(e.request).then(r => r || caches.match("index.html"))));
  } else {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(n => { const k = n.clone(); caches.open(C).then(c => c.put(e.request, k)); return n; })));
  }
});
