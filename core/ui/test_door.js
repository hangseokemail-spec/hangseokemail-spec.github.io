/* 문(core/ui/door.js)을 쓰는 세 화면: 바쁨이면 입력 창 없이 알리고 스스로 잇기, 잠금이면 입력 창, 틀림, 넣은 뒤 서버가 바빠지면 스스로 다시 확인, 쓰다가 풀리면 창
   NODE_PATH=$(npm root -g) node core/ui/test_door.js [그림 폴더] */
const ONLY = process.env.APP, { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const R = path.resolve(__dirname, '../..'), OUT = process.argv[2], T = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html', '.json': 'application/json', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.png': 'image/png' };
const st = JSON.stringify({ v: 1, members: { ca: { state: 'rest', kind: 'rest', task: '쉬는 중' } }, projects: [], events: [], updated: new Date().toISOString() });
(async () => {
  const b = await chromium.launch(); let bad = 0; const errs = [];
  const say = (ok, t) => { if (!ok) bad++; console.log((ok ? '맞음 ' : '틀림 ') + t); };
  for (const [w, h, tag] of [[1194, 834, '아이패드'], [390, 844, '휴대폰']]) for (const app of ['workroom', 'org', 'map', 'dangol', 'wealth'].filter(a => !ONLY || a === ONLY)) {
    const cx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, serviceWorkers: 'block' }), p = await cx.newPage(); let mode = 'busy', n = 0;
    await cx.addInitScript(() => { try { localStorage.setItem('ss.sess', '1'); } catch { } const o = window.setTimeout; window.setTimeout = (f, t, ...a) => o(f, [5000, 8000, 12000, 20000, 30000].includes(t) ? 700 : t, ...a); });   // 다시 묻는 틈만 줄임
    if (process.env.V) { p.on('console', m => console.log(m.text().slice(0, 200))); p.on('response', r => r.status() >= 400 && console.log(r.status(), r.url())); p.on('requestfailed', r => console.log('실패', r.url())); } p.on('pageerror', e => { errs.push(app + ' ' + e.message); if (process.env.V) console.log(e.stack.slice(0, 400)); });
    await cx.route('**/*', async r => {
      const u = new URL(r.request().url()), js = (c, o) => r.fulfill({ status: c, contentType: 'application/json', body: typeof o === 'string' ? o : JSON.stringify(o) });
      if (u.hostname !== 'door.example') return u.hostname.includes('jsdelivr') ? r.continue().catch(() => {}) : r.abort();
      if (u.pathname.startsWith('/api/')) {
        if (mode === 'busy') return r.fulfill({ status: 502, body: 'error code: 502' });
        if (u.pathname === '/api/radar/me') return js(200, { ok: true, unlocked: mode === 'open' });
        if (u.pathname === '/api/radar/login') { n++; const ok = JSON.parse(r.request().postData()).pw === 'right'; if (ok) mode = 'open'; return js(ok ? 200 : 401, { ok }); }
        if (mode === 'lock') return js(401, { ok: false });
        if (u.pathname === '/api/radar/org') return r.fulfill({ status: 200, contentType: 'text/html', body: '<h1 id="in">열림</h1>' });
        return js(200, u.pathname === '/api/workroom/state' ? st : { ok: true, book: null });
      }
      if (u.pathname === '/stock/js/core/auth.js') return r.fulfill({ status: 200, contentType: 'text/javascript', body: 'const u={id:"t",name:"보기"};export const PERSONAL=new Set(),currentUser=()=>u,restoreSession=async()=>u,login=async()=>({ok:true}),logout=()=>{},wasMoved=()=>false,vaultGet=()=>null,vaultSet=()=>{};' });
      let f = path.join(R, decodeURIComponent(u.pathname)); if (f.endsWith('/')) f += 'index.html';
      if (!fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
      return r.fulfill({ status: 200, contentType: T[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) });
    });
    const shot = k => OUT && p.screenshot({ path: path.join(OUT, `${app}-${tag}-${k}.png`) }), t = `${app} ${tag}: `;
    await p.goto(`http://door.example/${app}/`); await p.waitForTimeout(1500);
    if (app === 'wealth') {   // 앱 로그인은 지나온 것으로 두고 장부 문만 본다
      const main = p.locator('#main'), f = p.locator('#unlockF input');
      say(/바쁩니다/.test(await main.innerText()) && !(await f.isVisible()), t + '바쁘면 입력 창 없이 알림'); await shot('바쁨');
      mode = 'lock'; await f.waitFor({ state: 'visible', timeout: 8000 }).catch(() => {}); say(await f.isVisible(), t + '로그인이 필요하면 스스로 입력 창'); await shot('비밀번호');
      await f.fill('wrong'); await f.press('Enter'); await p.waitForTimeout(400); say(/다릅니다/.test(await main.innerText()), t + '틀리면 다르다고 알림'); await shot('틀림');
      mode = 'busy'; await f.fill('right'); await f.press('Enter'); await p.waitForTimeout(400); say(/넣으신 비밀번호로/.test(await main.innerText()), t + '넣었는데 바쁘면 그대로 두고 알림'); await shot('넣은 뒤 바쁨');
      mode = 'lock'; await p.waitForTimeout(2600); say(mode === 'open' && !(await f.isVisible()), t + '답이 오면 스스로 연결'); await cx.close(); continue;
    }
    const pw = p.locator(app === 'dangol' ? '#pass' : '#pw'), box = p.locator(app === 'org' || app === 'map' ? '#gate' : '#lock');
    say(await box.isVisible() && !(await pw.isVisible()) && /바쁩니다/.test(await box.innerText()), t + '바쁘면 입력 창 없이 알림'); await shot('바쁨');
    mode = 'lock'; await pw.waitFor({ state: 'visible', timeout: 8000 }).catch(() => {}); say(await pw.isVisible(), t + '서버가 돌아오고 로그인이 필요하면 스스로 입력 창'); await shot('비밀번호');
    say(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), t + '옆으로 넘치지 않음'); await pw.fill('wrong'); await pw.press('Enter'); await p.waitForTimeout(500); say(/다릅니다/.test(await box.innerText()) && await pw.isVisible(), t + '틀리면 다르다고 알림'); await shot('틀림');
    mode = 'busy'; await pw.fill('right'); await pw.press('Enter'); await p.waitForTimeout(400); say(/바쁩니다[\s\S]*넣으신 비밀번호로/.test(await box.innerText()), t + '넣었는데 바쁘면 저절로 열린다고 알림'); await shot('넣은 뒤 바쁨');
    mode = 'lock'; const n0 = n; await p.waitForTimeout(2600); say(n === n0 + 1 && (app === 'map' || app === 'dangol' ? mode === 'open' : app === 'org' ? await p.locator('#in').isVisible() : !(await box.isVisible())), t + '답이 오면 넣은 비밀번호로 스스로 들어감');
    if (app === 'workroom') { mode = 'lock'; await p.waitForTimeout(9500); say(await pw.isVisible(), t + '쓰다가 로그인이 풀리면 창이 뜸'); await shot('풀림'); await pw.fill('right'); await pw.press('Enter'); await p.waitForTimeout(800); say(!(await box.isVisible()), t + '다시 넣으면 하던 화면으로'); }
    await cx.close();
  }
  await b.close(); const e = [...new Set(errs)]; say(!e.length, '화면 오류 없음 ' + e.join(' | ').slice(0, 400)); console.log(bad ? '실패' : '통과'); process.exit(bad ? 1 : 0);
})();
