const cacheName = 'offline_cache';
const cacheTTL = 24 * 60 * 60 * 1000;


self.addEventListener("install", (event) =>
{
    console.log('[Service Worker] Install event: Service worker installed.');
});


function isCacheable(request)
{
    return !request.url.includes("?") && !request.url.includes("user.js");
}

async function cacheFirstWithRefresh(request)
{
    const cachedResponse = await caches.match(request);
    if (Date.now() - new Date(cachedResponse?.headers.get('Date')) < cacheTTL) return cachedResponse;
    const fetchResponsePromise = fetch(request).then(async (networkResponse) =>
    {
        if (networkResponse.ok)
        {
            const cache = await caches.open(cacheName);
            cache.put(request, networkResponse.clone());
        }
        return networkResponse;
    });

    return cachedResponse || (await fetchResponsePromise);
}

self.addEventListener("fetch", (event) =>
{
    if (isCacheable(event.request))
    {
        event.respondWith(cacheFirstWithRefresh(event.request));
    }
});
