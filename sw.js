// sw.js — minimal service worker shared by all three apps
// (index.html, planning_culte.html, calendrier-staff.html).
//
// Why this file exists: Chrome's PWA "installability" check (the one that
// puts "Installer l'application" in the 3-dot menu / shows the install
// banner) still requires a registered service worker on a number of Android
// builds and OEM browser skins, even though newer stock Chrome relaxed that
// requirement. Without this file, install eligibility was inconsistent
// across devices — present on some phones, silently absent on others.
//
// It deliberately does NOT intercept cross-origin requests (Firebase
// Firestore, EmailJS, Google Fonts), so realtime sync is never affected.
// It only caches each page's own HTML shell for a basic offline fallback.

const CACHE_NAME = 'eglise-roubaix-shell-v1';

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;

  // Only handle same-origin GET requests for the page shell itself.
  // Everything else (Firestore streaming, EmailJS, fonts, Google Calendar
  // links, etc.) is left completely untouched and goes straight to network.
  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (req.method !== 'GET' || url.origin !== self.location.origin) return;
  if (url.pathname.endsWith('.html') === false && url.pathname !== '/' ) return;

  event.respondWith(
    fetch(req)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
        return res;
      })
      .catch(() => caches.match(req).then((cached) => cached || Response.error()))
  );
});
