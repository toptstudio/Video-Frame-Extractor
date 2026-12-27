const CACHE_NAME = "vtf-v3";
const NETWORK_TIMEOUT_MS = 500;
const APP_ROOT = new URL("./", self.registration.scope);
const appURL = path => new URL(path, APP_ROOT).href;

const LANGUAGES = [
  "af", "am", "ar", "az", "bg", "bn", "ca", "cs", "da", "de", "el", "es",
  "et", "fa", "fi", "fil", "fr", "gu", "he", "hi", "hr", "hu", "id", "is",
  "it", "ja", "kk", "kn", "ko", "lt", "ml", "mr", "ms", "nb", "ne", "nl",
  "pa", "pl", "pt", "ro", "ru", "si", "sk", "sr", "sv", "sw", "ta", "te",
  "th", "tr", "uk", "ur", "uz", "vi", "yo", "zh", "zu"
];

const APP_SHELL = [
  appURL("./"),
  appURL("index.html"),
  appURL("privacy.html"),
  appURL("app.html"),
  appURL("manifest.json"),
  appURL("icon.svg"),
  appURL("assets/manifest/manifest.json"),
  appURL("assets/icons/vf-icon.svg"),
  appURL("assets/css/site.css"),
  appURL("assets/js/site.js"),
  ...LANGUAGES.map(code => appURL(`lang/${code}.js"))
];

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await cache.addAll(APP_SHELL);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(
      keys
        .filter(key => key.startsWith("vtf-") && key !== CACHE_NAME)
        .map(key => caches.delete(key))
    );
    await self.clients.claim();
  })());
});

async function fetchWithTimeout(request, timeoutMs) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    return await fetch(request, { signal: controller.signal });
  } finally {
    clearTimeout(timeoutId);
  }
}

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;

  const requestURL = new URL(request.url);
  if (requestURL.origin !== self.location.origin) return;

  const languagePath = new URL("lang/", APP_ROOT).pathname;
  const isLanguageFile = requestURL.pathname.startsWith(languagePath);

  if (request.mode === "navigate") {
    event.respondWith((async () => {
      try {
        const response = await fetchWithTimeout(request, NETWORK_TIMEOUT_MS);
        if (response && response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(request, response.clone());
        }
        return response;
      } catch {
        return await caches.match(request)
          || await caches.match(appURL("index.html"))
          || new Response("This page is not available offline yet.", {
            status: 503,
            headers: { "Content-Type": "text/plain; charset=utf-8" }
          });
      }
    })());
    return;
  }

  if (isLanguageFile) {
    event.respondWith((async () => {
      try {
        const response = await fetchWithTimeout(request, NETWORK_TIMEOUT_MS);
        if (response && response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(request, response.clone());
        }
        return response;
      } catch {
        return await caches.match(request)
          || new Response("Translation unavailable offline.", {
            status: 503,
            headers: { "Content-Type": "application/javascript; charset=utf-8" }
          });
      }
    })());
    return;
  }

  event.respondWith((async () => {
    const cached = await caches.match(request);
    if (cached) return cached;

    try {
      const response = await fetch(request);
      if (response && response.ok && response.type === "basic") {
        const cache = await caches.open(CACHE_NAME);
        await cache.put(request, response.clone());
      }
      return response;
    } catch {
      return new Response("This resource is not available offline.", {
        status: 503,
        headers: { "Content-Type": "text/plain; charset=utf-8" }
      });
    }
  })());
});
