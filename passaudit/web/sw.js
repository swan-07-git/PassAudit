/* Lưu trang để dùng khi mất mạng: ưu tiên mạng (luôn lấy bản mới), rớt mạng thì dùng bản đã lưu. */
const CACHE = "passaudit-v1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const r = e.request;
  if (r.method !== "GET" || new URL(r.url).origin !== location.origin) return;
  e.respondWith(fetch(r).then((res) => {
    if (res.status === 200) { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then((c) => c.put(r, copy))); }
    return res;
  }).catch(() => caches.match(r).then((hit) => hit || Response.error())));
});
