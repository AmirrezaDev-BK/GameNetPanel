'use strict';

/*
|--------------------------------------------------------------------------
| تنظیمات اصلی Service Worker
|--------------------------------------------------------------------------
| نسخه کش را هنگام تغییر فایل‌های اصلی افزایش بده تا کش قدیمی پاک شود.
*/

const CACHE_NAME = 'gamenet-panel-v2';

const OFFLINE_URLS = [
    '/panel/',
    '/static/css/style.css',
];

/*
|--------------------------------------------------------------------------
| تنظیمات صف آفلاین
|--------------------------------------------------------------------------
*/

const QUEUE_DB = 'gamenet-queue';
const QUEUE_STORE = 'requests';
const QUEUE_DB_VERSION = 2;


/*
|--------------------------------------------------------------------------
| نصب Service Worker
|--------------------------------------------------------------------------
| هنگام نصب، فایل‌های ضروری در کش ذخیره می‌شوند.
*/

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => {
                return cache.addAll(OFFLINE_URLS);
            })
            .catch((error) => {
                console.error(
                    'خطا در ذخیره فایل‌های اولیه کش:',
                    error
                );
            })
    );

    // فعال‌سازی سریع نسخه جدید
    self.skipWaiting();
});


/*
|--------------------------------------------------------------------------
| فعال‌سازی Service Worker
|--------------------------------------------------------------------------
| کش‌های نسخه‌های قبلی حذف می‌شوند.
*/

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys()
            .then((cacheNames) => {
                return Promise.all(
                    cacheNames.map((cacheName) => {
                        if (cacheName !== CACHE_NAME) {
                            return caches.delete(cacheName);
                        }

                        return Promise.resolve();
                    })
                );
            })
            .then(() => {
                return self.clients.claim();
            })
    );
});


/*
|--------------------------------------------------------------------------
| مدیریت درخواست‌های GET
|--------------------------------------------------------------------------
| ابتدا شبکه بررسی می‌شود.
| اگر اینترنت در دسترس نباشد، نسخه کش‌شده نمایش داده می‌شود.
*/

self.addEventListener('fetch', (event) => {
    const request = event.request;

    // فقط درخواست‌های GET مدیریت می‌شوند.
    if (request.method !== 'GET') {
        return;
    }

    const requestURL = new URL(request.url);

    // درخواست‌های خارج از دامنه سایت مدیریت نمی‌شوند.
    if (requestURL.origin !== self.location.origin) {
        return;
    }

    // درخواست‌های غیر از HTTP و HTTPS نادیده گرفته می‌شوند.
    if (
        requestURL.protocol !== 'http:' &&
        requestURL.protocol !== 'https:'
    ) {
        return;
    }

    event.respondWith(
        fetch(request)
            .then((response) => {
                // پاسخ نامعتبر یا خطادار وارد کش نشود.
                if (
                    !response ||
                    !response.ok ||
                    response.type === 'opaque'
                ) {
                    return response;
                }

                const responseToCache = response.clone();

                // ذخیره پاسخ جدید در کش
                caches.open(CACHE_NAME)
                    .then((cache) => {
                        cache.put(request, responseToCache);
                    })
                    .catch((error) => {
                        console.warn(
                            'ذخیره پاسخ در کش ناموفق بود:',
                            error
                        );
                    });

                return response;
            })
            .catch(async () => {
                // در صورت قطع اینترنت، ابتدا همان درخواست از کش خوانده شود.
                const cachedResponse = await caches.match(request);

                if (cachedResponse) {
                    return cachedResponse;
                }

                // اگر صفحه اصلی درخواست شده باشد، نسخه آفلاین پنل نمایش داده شود.
                if (request.mode === 'navigate') {
                    const offlinePage = await caches.match('/panel/');

                    if (offlinePage) {
                        return offlinePage;
                    }
                }

                // در صورت نبود نسخه کش‌شده، پاسخ خطای آفلاین برگردد.
                return new Response(
                    'اتصال اینترنت برقرار نیست و این صفحه در حافظه آفلاین موجود نیست.',
                    {
                        status: 503,
                        statusText: 'Service Unavailable',
                        headers: {
                            'Content-Type': 'text/plain; charset=utf-8',
                        },
                    }
                );
            })
    );
});


/*
|--------------------------------------------------------------------------
| اتصال به IndexedDB
|--------------------------------------------------------------------------
| درخواست‌هایی که در زمان قطع اینترنت ایجاد می‌شوند،
| در این پایگاه داده ذخیره خواهند شد.
*/

function openDB() {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open(
            QUEUE_DB,
            QUEUE_DB_VERSION
        );

        request.onupgradeneeded = (event) => {
            const db = event.target.result;

            // ساخت فروشگاه درخواست‌ها در صورت نبود آن
            if (!db.objectStoreNames.contains(QUEUE_STORE)) {
                db.createObjectStore(QUEUE_STORE, {
                    keyPath: 'id',
                    autoIncrement: true,
                });
            }
        };

        request.onsuccess = () => {
            resolve(request.result);
        };

        request.onerror = () => {
            reject(request.error);
        };
    });
}


/*
|--------------------------------------------------------------------------
| ذخیره درخواست در صف آفلاین
|--------------------------------------------------------------------------
| اطلاعات درخواست شامل آدرس، بدنه، روش ارسال و زمان ثبت است.
*/

async function queueRequest(url, body, headers = {}) {
    const db = await openDB();

    return new Promise((resolve, reject) => {
        const transaction = db.transaction(
            QUEUE_STORE,
            'readwrite'
        );

        const store = transaction.objectStore(QUEUE_STORE);

        const request = store.add({
            url: url,
            body: body,
            headers: headers,
            method: 'POST',
            time: Date.now(),
        });

        request.onsuccess = () => {
            resolve(request.result);
        };

        request.onerror = () => {
            reject(request.error);
        };

        transaction.oncomplete = () => {
            db.close();
        };

        transaction.onerror = () => {
            db.close();
            reject(transaction.error);
        };
    });
}


/*
|--------------------------------------------------------------------------
| دریافت درخواست‌های ذخیره‌شده
|--------------------------------------------------------------------------
*/

async function getAllQueued() {
    const db = await openDB();

    return new Promise((resolve, reject) => {
        const transaction = db.transaction(
            QUEUE_STORE,
            'readonly'
        );

        const request = transaction
            .objectStore(QUEUE_STORE)
            .getAll();

        request.onsuccess = () => {
            resolve(request.result || []);
            db.close();
        };

        request.onerror = () => {
            db.close();
            reject(request.error);
        };
    });
}


/*
|--------------------------------------------------------------------------
| حذف یک درخواست از صف
|--------------------------------------------------------------------------
| هر درخواست فقط بعد از دریافت پاسخ موفق از سرور حذف می‌شود.
*/

async function deleteQueuedRequest(id) {
    const db = await openDB();

    return new Promise((resolve, reject) => {
        const transaction = db.transaction(
            QUEUE_STORE,
            'readwrite'
        );

        transaction.objectStore(QUEUE_STORE).delete(id);

        transaction.oncomplete = () => {
            db.close();
            resolve();
        };

        transaction.onerror = () => {
            db.close();
            reject(transaction.error);
        };
    });
}


/*
|--------------------------------------------------------------------------
| تعداد درخواست‌های منتظر ارسال
|--------------------------------------------------------------------------
*/

async function getQueueCount() {
    const db = await openDB();

    return new Promise((resolve, reject) => {
        const transaction = db.transaction(
            QUEUE_STORE,
            'readonly'
        );

        const request = transaction
            .objectStore(QUEUE_STORE)
            .count();

        request.onsuccess = () => {
            db.close();
            resolve(request.result);
        };

        request.onerror = () => {
            db.close();
            reject(request.error);
        };
    });
}


/*
|--------------------------------------------------------------------------
| دریافت CSRF Token
|--------------------------------------------------------------------------
| برای درخواست‌های POST جنگو، توکن CSRF از کوکی خوانده می‌شود.
*/

function getCSRFToken() {
    const cookies = self.documentCookie;

    if (!cookies) {
        return '';
    }

    const csrfCookie = cookies
        .split(';')
        .map((cookie) => cookie.trim())
        .find((cookie) => cookie.startsWith('csrftoken='));

    if (!csrfCookie) {
        return '';
    }

    return decodeURIComponent(
        csrfCookie.substring('csrftoken='.length)
    );
}


/*
|--------------------------------------------------------------------------
| اطلاع‌رسانی به صفحه‌های باز پنل
|--------------------------------------------------------------------------
*/

async function notifyClients(message) {
    const clients = await self.clients.matchAll({
        type: 'window',
        includeUncontrolled: true,
    });

    clients.forEach((client) => {
        client.postMessage(message);
    });
}


/*
|--------------------------------------------------------------------------
| دریافت پیام از صفحه پنل
|--------------------------------------------------------------------------
| صفحه می‌تواند درخواست ناموفق را برای ارسال در آینده به صف اضافه کند.
*/

self.addEventListener('message', (event) => {
    const data = event.data;

    if (!data || !data.type) {
        return;
    }

    if (data.type === 'QUEUE_REQUEST') {
        event.waitUntil(
            (async () => {
                try {
                    const url = new URL(
                        data.url,
                        self.location.origin
                    );

                    // فقط درخواست‌های POST داخلی پذیرفته می‌شوند.
                    if (
                        url.origin !== self.location.origin ||
                        url.protocol !== self.location.protocol
                    ) {
                        throw new Error(
                            'آدرس درخواست برای صف آفلاین مجاز نیست.'
                        );
                    }

                    const requestId = await queueRequest(
                        url.pathname + url.search,
                        data.body || {},
                        data.headers || {}
                    );

                    const queueCount = await getQueueCount();

                    await notifyClients({
                        type: 'QUEUE_ADDED',
                        id: requestId,
                        queueCount: queueCount,
                    });

                    // تلاش برای ثبت Background Sync
                    if (
                        self.registration.sync &&
                        typeof self.registration.sync.register === 'function'
                    ) {
                        try {
                            await self.registration.sync.register(
                                'sync-queue'
                            );
                        } catch (error) {
                            console.warn(
                                'ثبت Background Sync امکان‌پذیر نبود:',
                                error
                            );
                        }
                    }

                    // تلاش برای ارسال فوری صف
                    if (self.navigator && self.navigator.onLine) {
                        await sendQueue();
                    }

                } catch (error) {
                    console.error(
                        'ذخیره درخواست آفلاین ناموفق بود:',
                        error
                    );

                    await notifyClients({
                        type: 'QUEUE_ERROR',
                        message: error.message,
                    });
                }
            })()
        );
    }

    // درخواست ارسال مجدد صف از طرف صفحه
    if (data.type === 'SYNC_QUEUE') {
        event.waitUntil(sendQueue());
    }

    // درخواست دریافت تعداد موارد صف
    if (data.type === 'GET_QUEUE_COUNT') {
        event.waitUntil(
            getQueueCount()
                .then((count) => {
                    if (event.source) {
                        event.source.postMessage({
                            type: 'QUEUE_COUNT',
                            count: count,
                        });
                    }
                })
                .catch((error) => {
                    console.error(
                        'دریافت تعداد درخواست‌های صف ناموفق بود:',
                        error
                    );
                })
        );
    }
});


/*
|--------------------------------------------------------------------------
| Background Sync
|--------------------------------------------------------------------------
| هنگامی که اینترنت دوباره برقرار شود، مرورگر تلاش می‌کند
| درخواست‌های ذخیره‌شده را به سرور ارسال کند.
*/

self.addEventListener('sync', (event) => {
    if (event.tag === 'sync-queue') {
        event.waitUntil(sendQueue());
    }
});


/*
|--------------------------------------------------------------------------
| ارسال درخواست‌های صف‌شده
|--------------------------------------------------------------------------
| هر درخواست جداگانه ارسال می‌شود.
| درخواست موفق همان لحظه حذف می‌شود تا دوباره اجرا نشود.
| درخواست ناموفق در صف باقی می‌ماند.
*/

async function sendQueue() {
    let items = [];

    try {
        items = await getAllQueued();
    } catch (error) {
        console.error(
            'خواندن صف آفلاین ناموفق بود:',
            error
        );

        return;
    }

    if (!items.length) {
        await notifyClients({
            type: 'QUEUE_EMPTY',
            sent: 0,
            remaining: 0,
        });

        return;
    }

    let successCount = 0;
    let failedCount = 0;

    // درخواست‌ها به ترتیب ثبت ارسال می‌شوند.
    for (const item of items) {
        try {
            const requestURL = new URL(
                item.url,
                self.location.origin
            );

            // جلوگیری از ارسال درخواست به دامنه خارجی
            if (requestURL.origin !== self.location.origin) {
                failedCount++;
                continue;
            }

            const headers = new Headers({
                'Content-Type': 'application/json',
            });

            // هدرهای ثبت‌شده همراه درخواست
            if (item.headers && typeof item.headers === 'object') {
                Object.entries(item.headers).forEach(([key, value]) => {
                    if (
                        typeof value === 'string' &&
                        key.toLowerCase() !== 'cookie'
                    ) {
                        headers.set(key, value);
                    }
                });
            }

            // افزودن CSRF Token در صورت موجود بودن
            const csrfToken = getCSRFToken();

            if (csrfToken) {
                headers.set('X-CSRFToken', csrfToken);
            }

            const response = await fetch(requestURL.href, {
                method: 'POST',
                headers: headers,
                body: JSON.stringify(item.body || {}),
                credentials: 'same-origin',
                cache: 'no-store',
            });

            // فقط پاسخ موفق باعث حذف درخواست می‌شود.
            if (response.ok) {
                await deleteQueuedRequest(item.id);
                successCount++;
            } else {
                failedCount++;

                // اگر سرور درخواست را نپذیرفت، صف متوقف می‌شود.
                // درخواست فعلی و درخواست‌های بعدی حفظ می‌شوند.
                break;
            }

        } catch (error) {
            failedCount++;

            console.warn(
                'ارسال درخواست آفلاین ناموفق بود:',
                error
            );

            // احتمال قطع اینترنت؛ درخواست‌ها حفظ شوند.
            break;
        }
    }

    const remainingCount = await getQueueCount();

    // اطلاع‌رسانی نتیجه ارسال به صفحه پنل
    await notifyClients({
        type: 'QUEUE_SENT',
        sent: successCount,
        failed: failedCount,
        total: items.length,
        remaining: remainingCount,
    });
}


/*
|--------------------------------------------------------------------------
| بررسی آنلاین شدن مرورگر
|--------------------------------------------------------------------------
| در صورت بازگشت اینترنت، ارسال صف دوباره امتحان می‌شود.
*/

self.addEventListener('message', (event) => {
    if (
        event.data &&
        event.data.type === 'NETWORK_ONLINE'
    ) {
        event.waitUntil(sendQueue());
    }
});