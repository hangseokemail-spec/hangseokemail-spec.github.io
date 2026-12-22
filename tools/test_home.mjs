#!/usr/bin/env node
// home.js(이전·가판대 단추) 시험 — 실제로 눌러서 넘어갔다 돌아온다.
//   node tools/test_home.mjs                         이 저장소를 작은 서버로 띄워 시험(옆 폴더의 guru13f·top100도 붙임)
//   node tools/test_home.mjs https://seoks.app       실제 주소
//   BROWSER=webkit · SHOT=<폴더>(화면 저장) · ONLY=ipad · NONAV=1(Navigation API가 없는 옛 사파리 흉내)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const pw = createRequire(import.meta.url)('playwright'), ROOT = path.resolve(import.meta.dirname, '..'), E = process.env;
let BASE = process.argv[2], srv;
if (!BASE) {
  const T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', png: 'image/png' };
  srv = http.createServer((q, r) => {
    let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
    if (/[^/]\.html$/.test(p) && !p.endsWith('index.html')) { r.writeHead(308, { location: p.slice(0, -5) }); r.end(); return; }   // 실제 서버처럼 .html을 뗀다
    if (!/\.\w+$/.test(p)) p += '.html';
    const m = p.match(/^\/(guru13f|top100|seoks)\//), f = m ? path.join(ROOT, '..', p) : path.join(ROOT, p);
    fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': (T[f.split('.').pop()] || 'application/octet-stream') + '; charset=utf-8' }); r.end(e ? '' : b); });
  }).listen(0); BASE = 'http://127.0.0.1:' + srv.address().port;
}
const kind = E.BROWSER || 'chromium'
  , b = await pw[kind].launch(), b2 = kind === 'chromium' ? await pw.chromium.launch({ channel: 'chromium', ignoreDefaultArgs: ['--disable-back-forward-cache'] }) : null;   // b2 = 앞 화면을 통째로 기억하는 브라우저(아이패드 사파리와 같은 방식)
let bad = 0; const ok = (c, t) => { if (!c) bad++; console.log((c ? '좋음 ' : '문제 ') + t); };
const APPS = ['/brief/', '/seokonomy/', '/guru13f/', '/stock/?only=lab#backtest', '/stock/?only=retire#plan', '/wealth/', '/radar/v3/', '/radar/v3/c/NVDA.html', '/regime/', '/ta/', '/pb/', '/fund/', '/top100/', '/chart/view.html#NVDA'];
const DEV = { ipad: { width: 1366, height: 1024 }, small: { width: 1180, height: 820 }, phone: { width: 390, height: 844 } };
const prev = 'a.sk-prev:not([hidden])', home = 'a.sk-home';
for (const [dn, viewport] of Object.entries(DEV).filter(([d]) => !E.ONLY || d === E.ONLY)) {
  const ctx = await b.newContext({ viewport, hasTouch: true, deviceScaleFactor: E.SHOT ? 2 : 1 });
  if (E.NONAV) await ctx.addInitScript(() => { Object.defineProperty(window, 'navigation', { value: undefined }); });
  const p = await ctx.newPage(); p.setDefaultTimeout(9000);
  const open = async (u) => { await p.goto(BASE + u, { waitUntil: 'load' }); await p.waitForTimeout(500); };
  const follow = async (u, to) => { await p.evaluate((h) => { const a = document.createElement('a'); a.href = h; if (location.pathname !== '/') a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'x'; a.style.cssText = 'position:fixed;left:50%;top:50%;z-index:2147483647;padding:20px'; a.id = '__t'; document.body.append(a); }, u); await p.click('#__t'); await p.waitForURL((x) => x.pathname.replace(/\.html$/, '') === (to || new URL(u, BASE).pathname).replace(/\.html$/, '')); await p.waitForLoadState('load'); await p.waitForTimeout(500); await p.evaluate(() => document.getElementById('__t')?.remove()); };
  // ① 앱마다: 바로 열면 가판대만, 브리프에서 넘어오면 '‹ 브리프'도
  for (const u of APPS) {
    try {
      await open(u);
      const solo = await p.locator(prev).count() === 0 && await p.locator(home).isVisible();
      const from = u === '/brief/' ? ['/pb/', '석스 콜'] : ['/brief/', '브리프'];
      await open(from[0]); await follow(u);
      const r = await p.evaluate(([a, h]) => {
        const q = (s) => document.querySelector(s), R = (e) => e && e.getBoundingClientRect(), P = R(q(a)), H = R(q(h));
        const hit = (e) => { const x = R(e); if (!x) return false; const t = document.elementFromPoint(x.x + x.width / 2, x.y + x.height / 2); return !!t && (e.contains(t)); };
        const over = [...q(h).parentElement.children].filter((e) => { const x = R(e); return x.width && !e.matches('a.sk-nav') && getComputedStyle(e).visibility !== 'hidden' && getComputedStyle(e).position !== 'absolute' && [P, H, ...[...q(h).parentElement.children].filter((o) => o !== e && !o.matches('a.sk-nav')).map(R).filter((o) => o.width)].some((z) => z && x.left < z.right - 1 && x.right > z.left + 1 && x.top < z.bottom - 6 && x.bottom > z.top + 6); }).map((e) => e.className || e.localName);
        return { t: q(a)?.textContent, P: P && [P.x, P.y, P.width, P.height].map(Math.round), H: H && [H.x, H.y, H.width, H.height].map(Math.round), hit: [hit(q(a)), hit(q(h))], over, wide: document.documentElement.scrollWidth - innerWidth };
      }, [prev, home]);
      if (E.SHOT) await p.screenshot({ path: `${E.SHOT}/${dn}${u.replace(/[^a-z0-9]+/gi, '_')}.png`, clip: { x: 0, y: 0, width: viewport.width, height: Math.min(viewport.height, 420) } });
      ok(solo && r.t === from[1] && r.hit.every(Boolean) && !r.over.length && r.wide <= 1 && r.P[0] >= 0 && r.P[3] >= 40, `${dn} ${u} ${solo ? '' : '바로 열었을 때 틀림 '}${JSON.stringify(r)}`);
      await p.click(prev); await p.waitForURL((x) => x.pathname === from[0]); ok(true, `${dn} ${u} → ${from[1]}로 돌아감`);
    } catch (e) { ok(false, `${dn} ${u} ${String(e.message).split('\n')[0]}`); }
  }
  // ② 여러 번 이어서: 브리프(탭·스크롤) → 석스 콜(안에서 두 번 옮김) → 타점 → 한 단계씩
  try {
    await open('/brief/#desk'); await p.waitForTimeout(1500);
    await p.evaluate(() => { window.__alive = 1; scrollTo({ top: 260, behavior: 'instant' }); }); await p.waitForTimeout(200);
    const y0 = await p.evaluate(() => scrollY), h0 = await p.evaluate(() => location.hash);
    await follow('/pb/'); await p.evaluate(() => { location.hash = 'why'; }); await p.waitForTimeout(300); await p.evaluate(() => { location.hash = 'NVDA'; }); await p.waitForTimeout(500);
    await follow('/ta/#NVDA'); ok(await p.locator(prev).textContent() === '석스 콜', `${dn} 두 번째 단계 이름`);
    await p.click(prev); await p.waitForURL((x) => x.pathname === '/pb/'); await p.waitForTimeout(700);
    ok(await p.evaluate(() => location.hash) === '#NVDA' && await p.locator(prev).textContent() === '브리프', `${dn} 석스 콜의 보던 종목으로, 단추는 브리프`);
    await p.click(prev); await p.waitForURL((x) => x.pathname === '/brief/'); await p.waitForTimeout(2500);
    const z = await p.evaluate(() => ({ h: location.hash, y: scrollY, alive: !!window.__alive })); ok(z.h === h0 && Math.abs(z.y - y0) < 4, `${dn} 브리프 보던 탭·자리 ${JSON.stringify({ h0, y0, ...z })}`);
    ok(await p.locator(prev).count() === 0, `${dn} 처음 화면에서는 가판대만`);
    await follow('/pb/'); await p.click(home); await p.waitForURL((x) => x.pathname === '/'); ok(true, `${dn} 가판대 단추 → 가판대`);
  } catch (e) { ok(false, `${dn} 이어서 넘어가기 ${String(e.message).split('\n')[0]}`); }
  // ②-2 넘겨 주는 옛 주소(/radar/)는 돌아갈 곳이 아니다 · 기업 화면은 티커로 부른다
  try {
    await open('/pb/'); await p.click(home); await p.waitForURL((x) => x.pathname === '/'); await follow('/radar/', '/radar/v3/'); ok(await p.locator(prev).count() === 0 && await p.locator(home).isVisible(), `${dn} 가판대 → 옛 레이더 주소: 가판대 단추만`);
    await open('/brief/'); await follow('/radar/', '/radar/v3/'); ok(await p.locator(prev).textContent() === '브리프', `${dn} 브리프 → 옛 레이더 주소: 브리프로`);
    await follow('/radar/v3/c/NVDA.html'); ok(await p.locator(prev).textContent() === '실적 레이더', `${dn} 레이더 → 기업 화면`);
    await follow('/top100/'); ok(await p.locator(prev).textContent() === 'NVDA', `${dn} 기업 화면 → TOP100: 티커 이름`);
    for (const x of ['/radar/v3/c/NVDA', '/radar/v3/', '/brief/']) { await p.click(prev); await p.waitForURL((y) => y.pathname.replace(/\.html$/, '') === x); await p.waitForTimeout(500); } ok(await p.locator(prev).count() === 0, `${dn} 세 단계를 하나씩 되짚어 브리프까지`);
  } catch (e) { ok(false, `${dn} 옛 주소·기업 화면 ${String(e.message).split('\n')[0]}`); }
  await ctx.close();
}
// ③ 앞 화면을 기억하는 브라우저: 열어 둔 창까지 그대로여야 한다(playwright의 waitForURL은 이 방식을 못 따라와서 직접 본다)
if (b2) {
  const p = await (await b2.newContext({ viewport: DEV.ipad })).newPage(); p.setDefaultTimeout(9000);
  const at = async (path) => { for (let i = 0; i < 60; i++) { try { if (await p.evaluate(() => location.pathname) === path) return true; } catch { /* 넘어가는 중 */ } await new Promise((r) => setTimeout(r, 150)); } return false; };
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  try {
    await p.goto(BASE + '/brief/#front'); await wait(2500); await p.evaluate(() => { window.__alive = 1; });
    await p.evaluate(() => { location.href = '/pb/'; }); await at('/pb/'); await wait(800);
    await p.evaluate(() => { location.hash = 'why'; }); await wait(300); await p.evaluate(() => { location.hash = 'test'; }); await wait(300);
    await p.evaluate(() => document.querySelector('a.sk-prev:not([hidden])').click()); await at('/brief/'); await wait(500);
    ok(await p.evaluate(() => window.__alive === 1 && location.hash === '#front' && !document.querySelector('a.sk-prev:not([hidden])')), '기억하는 브라우저: 떠나던 화면 그대로');
  } catch (e) { ok(false, '기억하는 브라우저 ' + String(e.message).split('\n')[0]); }
  await b2.close();
}
await b.close(); srv?.close(); console.log(bad ? `문제 ${bad}건` : '모두 좋음'); process.exit(bad ? 1 : 0);
