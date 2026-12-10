/* 석스 자산관리사 알림 전용 서비스 워커(2026-12-10 2판) — 범위 /wealth/ 한정, push·notificationclick만, 캐시 안 함.
   가판대 '서비스 워커 금지'는 허브 전체 범위 얘기 — /wealth/ 범위 push 전용은 석스님 요청으로 예외(허브 CLAUDE.md 4절). */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('push', (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch { d = { title: '석스 자산관리사', body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || '석스 자산관리사', { body: d.body || '새 알림 — 앱에서 보세요', tag: d.tag || 'wealth', data: { url: d.url || '/wealth/#account' }, icon: '/icons/wealth-cover.svg', badge: '/icons/wealth-cover.svg' }));
});
self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || '/wealth/';
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((cs) => {
    for (const c of cs) if (c.url.includes('/wealth/') && 'focus' in c) { c.navigate(url); return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
