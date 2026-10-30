const CACHE_NAME = 'gamenet-panel-v1';
const OFFLINE_URLS = ['/panel/', '/static/css/style.css',];

// ===== نصب → کش اولیه =====
self.addEventListener('install', (event) => {
    event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(OFFLINE_URLS)));
    self.skipWaiting();
});

// ===== فعال‌سازی → پاک کردن کش قدیمی =====
self.addEventListener('activate', (event) => {
    event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))));
    self.clients.claim();
});

// ===== fetch: شبکه اول، اگه قطع بود کش =====
self.addEventListener('fetch', (event) => {
    if (event.request.method !== 'GET') return;

    event.respondWith(fetch(event.request)
        .then((response) => {
            const clone = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
            return response;
        })
        .catch(() => caches.match(event.request).then((cached) => {
            return cached || caches.match('/panel/');
        })));
});

// ============================================================
// صف آفلاین با IndexedDB
// ============================================================
const QUEUE_DB = 'gamenet-queue';
const QUEUE_STORE = 'requests';

function openDB() {
    return new Promise((resolve, reject) => {
        const req = indexedDB.open(QUEUE_DB, 1);
        req.onupgradeneeded = () => {
            req.result.createObjectStore(QUEUE_STORE, {autoIncrement: true});
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
    });
}

async function queueRequest(url, body) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
        const tx = db.transaction(QUEUE_STORE, 'readwrite');
        tx.objectStore(QUEUE_STORE).add({url, body, time: Date.now()});
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
    });
}

async function getAllQueued() {
    const db = await openDB();
    return new Promise((resolve, reject) => {
        const tx = db.transaction(QUEUE_STORE, 'readonly');
        const req = tx.objectStore(QUEUE_STORE).getAll();
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
    });
}

async function clearQueued() {
    const db = await openDB();
    return new Promise((resolve, reject) => {
        const tx = db.transaction(QUEUE_STORE, 'readwrite');
        tx.objectStore(QUEUE_STORE).clear();
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
    });
}

// ===== پیام از صفحه: درخواست رو صف کن =====
self.addEventListener('message', async (event) => {
    if (event.data && event.data.type === 'QUEUE_REQUEST') {
        await queueRequest(event.data.url, event.data.body);

        // ثبت Background Sync (اگه پشتیبانی بشه)
        if ('sync' in self.registration) {
            try {
                await self.registration.sync.register('sync-queue');
            } catch (e) {
            }
        }
    }
});

// ===== Background Sync → ارسال صف =====
self.addEventListener('sync', async (event) => {
    if (event.tag === 'sync-queue') {
        event.waitUntil(sendQueue());
    }
});

async function sendQueue() {
    const items = await getAllQueued();
    if (items.length === 0) return;

    let successCount = 0;
    for (const item of items) {
        try {
            const res = await fetch(item.url, {
                method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(item.body),
            });
            if (res.ok) successCount++;
        } catch (e) {
            // خطا → نگه دار برای بعد
            return;
        }
    }

    // اگه همه موفق بودن، صف رو خالی کن
    if (successCount === items.length) {
        await clearQueued();
    }

    // به همه کلاینت‌ها بگو
    const clients = await self.clients.matchAll();
    clients.forEach(c => c.postMessage({
        type: 'QUEUE_SENT', sent: successCount, total: items.length,
    }));
}