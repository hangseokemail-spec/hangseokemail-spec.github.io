/* AI 연합 작업실 알림 전용 서비스 워커(2026-12-21 승인실) — 범위 /workroom/ 한정, push·notificationclick만, 캐시 안 함.
   자산관리사 /wealth/sw.js와 같은 예외(허브 CLAUDE.md 4절 — 범위 한정 push 전용). */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('push', (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch { d = { title: 'AI 연합 작업실', body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || 'AI 연합 작업실', { body: d.body || '승인실에 새 질문 — 앱에서 보세요', tag: d.tag || 'workroom', renotify: true, data: { url: d.url || '/workroom/' }, icon: '/workroom/img/app-180.png', badge: '/workroom/img/app-180.png' }));
});
self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || '/workroom/';
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((cs) => {
    for (const c of cs) if (c.url.includes('/workroom/') && 'focus' in c) { c.navigate(url); return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
