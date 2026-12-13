/* 智慧會計與企業財務分析儀表板 - Service Worker
 * 策略：
 *  - 本站靜態資源（precache）：Cache First，離線可用
 *  - index.html 導覽請求：Network First（4 秒逾時後改用快取）
 *  - CDN（Tailwind、Chart.js、Google Fonts）：安裝時預先快取；之後 Stale-While-Revalidate
 *  - 只處理 GET；Gemini API 等 POST 請求一律直連網路，不經過快取
 *  - 新版 SW 安裝後「等待」，由使用者在頁面按「更新」才切換，不會打斷操作
 * 更新內容時請調高 CACHE_VERSION。
 */
const CACHE_VERSION = 'v1.1.0';
const PRECACHE = `chayun-precache-${CACHE_VERSION}`;
const RUNTIME = `chayun-runtime-${CACHE_VERSION}`;

const PRECACHE_URLS = [
  './',
  './index.html',
  './manifest.json',
  './icons/icon-72.png',
  './icons/icon-96.png',
  './icons/icon-128.png',
  './icons/icon-144.png',
  './icons/icon-152.png',
  './icons/icon-192.png',
  './icons/icon-384.png',
  './icons/icon-512.png',
  './icons/maskable-192.png',
  './icons/maskable-512.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-32.png'
];

// <script src> 為 no-cors 請求，預先存成 opaque 回應即可直接執行
const SCRIPT_URLS = [
  'https://cdn.tailwindcss.com',
  'https://cdn.jsdelivr.net/npm/chart.js'
];
const FONT_CSS_URL =
  'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+TC:wght@400;500;700&display=swap';

async function cacheScript(cache, url) {
  const res = await fetch(new Request(url, { mode: 'no-cors' }));
  await cache.put(url, res);
}

// 用 CORS 讀字型 CSS，再把裡面的字型檔一併抓下來
async function cacheFonts(cache) {
  const cssRes = await fetch(FONT_CSS_URL);
  if (!cssRes.ok) return;
  const css = await cssRes.clone().text();
  await cache.put(FONT_CSS_URL, cssRes);
  const urls = Array.from(css.matchAll(/url\(([^)]+)\)/g)).map((m) => m[1].replace(/["']/g, ''));
  await Promise.allSettled(
    urls.map(async (u) => {
      const r = await fetch(u);
      if (r.ok) await cache.put(u, r);
    })
  );
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const pre = await caches.open(PRECACHE);
    await pre.addAll(PRECACHE_URLS);
    const rt = await caches.open(RUNTIME);
    // CDN 預載失敗（例如安裝當下離線）不影響安裝，之後執行期會再補
    await Promise.allSettled([...SCRIPT_URLS.map((u) => cacheScript(rt, u)), cacheFonts(rt)]);
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(
      keys
        .filter((k) => k.startsWith('chayun-') && k !== PRECACHE && k !== RUNTIME)
        .map((k) => caches.delete(k))
    );
    await self.clients.claim();
  })());
});

self.addEventListener('message', (event) => {
  if (event.data === 'SKIP_WAITING') self.skipWaiting();
});

function withTimeout(promise, ms) {
  return new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error('timeout')), ms);
    promise.then((v) => { clearTimeout(t); resolve(v); }, (e) => { clearTimeout(t); reject(e); });
  });
}

async function networkFirst(request) {
  try {
    const res = await withTimeout(fetch(request), 4000);
    if (res && res.ok) {
      const cache = await caches.open(PRECACHE);
      cache.put(request, res.clone());
    }
    return res;
  } catch (err) {
    const cached = await caches.match(request, { ignoreSearch: true });
    return cached || (await caches.match('./index.html')) || Response.error();
  }
}

async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  const res = await fetch(request);
  if (res && res.ok) {
    const cache = await caches.open(PRECACHE);
    cache.put(request, res.clone());
  }
  return res;
}

async function staleWhileRevalidate(request) {
  const cache = await caches.open(RUNTIME);
  const cached = await cache.match(request, { ignoreVary: true });
  const network = fetch(request)
    .then((res) => {
      if (res && (res.ok || res.type === 'opaque')) cache.put(request, res.clone());
      return res;
    })
    .catch(() => null);
  return cached || (await network) || Response.error();
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // Gemini API 的 URL 含金鑰：絕不快取
  if (url.hostname === 'generativelanguage.googleapis.com') return;

  if (req.mode === 'navigate') {
    event.respondWith(networkFirst(req));
    return;
  }
  if (url.origin === self.location.origin) {
    event.respondWith(cacheFirst(req));
    return;
  }
  event.respondWith(staleWhileRevalidate(req));
});
