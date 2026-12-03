"use strict";
// Kök Bağlan uygulama kabuğu: arayüz dosyaları önbelleğe alınır (çevrimdışı açılış), API ve akışlar asla önbelleğe alınmaz.
const AD = "kok-baglan-v1.0", KABUK = ["/", "/app.js", "/stil.css", "/ikon.png", "/manifest.json"];
self.addEventListener("install", (e) => { e.waitUntil(caches.open(AD).then((c) => c.addAll(KABUK)).then(() => self.skipWaiting())); });
self.addEventListener("activate", (e) => { e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((x) => x !== AD).map((x) => caches.delete(x)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || !KABUK.includes(u.pathname)) return;   // /api, /ws, /ekran.mjpg ... ağdan
  e.respondWith(fetch(e.request).then((r) => { const k = r.clone(); caches.open(AD).then((c) => c.put(e.request, k)); return r; }).catch(() => caches.match(e.request)));
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: "window" }).then((l) => (l.length ? l[0].focus() : self.clients.openWindow("/"))));
});
