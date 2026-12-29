// Opt-in candidate for the existing lab path only. Not deployed or device-tested.
const PIN = "5a4e49a4da795d9249d40d6c8e695d89df3aee47148e637ab180eebfb9e723e4";
const TARGET = new URL("./continuation-r36.html", self.location.href).href;
const CACHE = "iris-lab-continuation-sha256-" + PIN;
async function matchesPin(response) {
  if (!response || !response.ok || response.redirected) return false;
  const bytes = await response.clone().arrayBuffer();
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), x => x.toString(16).padStart(2, "0")).join("") === PIN;
}
async function fetchPinned() {
  const response = await fetch(TARGET, {cache:"no-store",redirect:"error",credentials:"same-origin"});
  if (!(await matchesPin(response))) throw Error("LAB_ASSET_PIN_MISMATCH");
  // Keep the response headers, including origin security headers, unchanged.
  return response;
}
async function installPinned() {
  const response = await fetchPinned();
  const cache = await caches.open(CACHE);
  await cache.put(TARGET, response);
}
self.addEventListener("install", event => event.waitUntil(installPinned()));
// Do not delete other caches or force activation/control of other tabs.
self.addEventListener("fetch", event => {
  if (event.request.method !== "GET" || event.request.url !== TARGET ||
      event.request.mode !== "navigate") return;
  event.respondWith((async () => {
    try {
      const cache = await caches.open(CACHE);
      const cached = await cache.match(TARGET);
      if (await matchesPin(cached)) return cached;
      // Recover only from an exact verified response; do not serve unpinned fallback.
      const response = await fetchPinned();
      await cache.put(TARGET, response.clone());
      return response;
    } catch {
      return new Response("IRIS lab copy unavailable or invalid. Reconnect to load the pinned page.", {
        status:503, headers:{"Content-Type":"text/plain; charset=utf-8"}
      });
    }
  })());
});
