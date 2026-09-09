// JARVIS HUD — Autonomous Offline Service Worker
const CACHE_NAME = 'jarvis-hud-v7.0-offline';

const PRECACHE_ASSETS = [
    '/',
    '/static/css/style.css',
    '/static/js/app.js',
    '/api/voices',
    '/api/music/list',
    '/api/system-stats',
    '/api/memory/stats'
];

// Install Event: Pre-cache essential app shell assets
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            console.log('[JARVIS ServiceWorker] Pre-caching offline shell assets');
            return cache.addAll(PRECACHE_ASSETS).catch((err) => {
                console.warn('[JARVIS ServiceWorker] Pre-cache partial warning:', err);
            });
        }).then(() => self.skipWaiting())
    );
});

// Activate Event: Clean up stale caches
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) => {
            return Promise.all(
                keys.map((key) => {
                    if (key !== CACHE_NAME) {
                        console.log('[JARVIS ServiceWorker] Removing old cache:', key);
                        return caches.delete(key);
                    }
                })
            );
        }).then(() => self.clients.claim())
    );
});

// Fetch Event: Network-first for dynamic API, cache-fallback for assets and offline navigation
self.addEventListener('fetch', (event) => {
    const request = event.request;
    const url = new URL(request.url);

    // Skip caching for stream audio chunks and POST commands
    if (request.method !== 'GET' || url.pathname.startsWith('/api/music/proxy') || url.pathname.startsWith('/api/command')) {
        return;
    }

    event.respondWith(
        fetch(request)
            .then((response) => {
                // If network fetch succeeds, cache a clone for offline use
                if (response && response.status === 200 && response.type === 'basic') {
                    const responseToCache = response.clone();
                    caches.open(CACHE_NAME).then((cache) => {
                        cache.put(request, responseToCache);
                    });
                }
                return response;
            })
            .catch(() => {
                // Network failed: return cached copy if available
                return caches.match(request).then((cachedResponse) => {
                    if (cachedResponse) {
                        return cachedResponse;
                    }
                    // For HTML navigation when completely offline, return cached index
                    if (request.mode === 'navigate' || request.headers.get('accept').includes('text/html')) {
                        return caches.match('/');
                    }
                    return new Response(JSON.stringify({
                        success: false,
                        offline: true,
                        message: "Offline Protocol Active: Device is disconnected from internet."
                    }), {
                        headers: { 'Content-Type': 'application/json' }
                    });
                });
            })
    );
});
