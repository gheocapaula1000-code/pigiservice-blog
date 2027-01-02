/* Blog Altravì — Service Worker SEO-safe: network-first per HTML, mai cache per sitemap/robots */
const CACHE = "blog-static-v2-2027";
const OFFLINE = "/offline.html";
const PRECACHE = [OFFLINE, "/assets/style.css", "/favicon.png?v=1", "/apple-touch-icon.png?v=1", "/icons/icon-192.png?v=1", "/icons/icon-512.png?v=1"];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(PRECACHE))
      .then(() => {
        if (!self.registration.active) return self.skipWaiting();
      })
  );
});

self.addEventListener("message", (e) => {
  if (e.data === "SKIP_WAITING" || (e.data && e.data.type === "SKIP_WAITING")) {
    e.waitUntil(self.skipWaiting());
  }
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname === "/sitemap.xml" || url.pathname === "/robots.txt" || url.pathname === "/feed.xml" || url.pathname === "/sw.js") return;
  const isHTML = req.mode === "navigate" || (req.headers.get("accept") || "").includes("text/html");
  if (isHTML) {
    e.respondWith(fetch(req).catch(() => caches.match(OFFLINE)));
    return;
  }
  if (/\.(png|svg|ico|css|js|webp|jpg|jpeg|woff2?)$/.test(url.pathname)) {
    e.respondWith(
      fetch(req).then((res) => {
        if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
        return res;
      }).catch(() => caches.match(req))
    );
  }
});
