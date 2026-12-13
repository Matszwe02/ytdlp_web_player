const cacheName = 'offline_cache';
const cacheTTL = 28 * 24 * 60 * 60 * 1000;


self.addEventListener("install", (event) =>
{
    console.log('[Service Worker] Install event: Service worker installed.');
});


function isCacheable(request)
{
    const path = new URL(request.url).pathname;
    return (path.endsWith('.js') || path.endsWith('.css')) && !path.endsWith('user.js');
}

async function cacheRequest(event)
{
    const request = event.request;
    const cachedResponse = await caches.match(request);
    if (cachedResponse && Date.now() - new Date(cachedResponse.headers.get('Date')) < cacheTTL) return cachedResponse;
    try
    {
        const networkResponse = await fetch(request);
        if (networkResponse.ok)
        {
            const cache = await caches.open(cacheName);
            event.waitUntil(cache.put(request, networkResponse.clone()));
        }
        return networkResponse;
    }
    catch (error)
    {
        if (cachedResponse) return cachedResponse;
        throw error;
    }
}


self.addEventListener("fetch", (event) =>
{
    if (isCacheable(event.request))
    {
        event.respondWith(cacheRequest(event));
    }
});
