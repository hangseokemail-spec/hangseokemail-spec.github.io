/* 집 PC에서 브리프 한 화면을 열 때 어디서 시간이 걸리는지 잰다(probe.py gate). node gate_probe.js <허브 사본> <chrome|chrome-nogpu|webkit> <함께 열 창 수> */
const fs = require('fs'), path = require('path'), os = require('os'), { chromium, webkit } = require('playwright');
const [ROOT, KIND, N] = [process.argv[2], process.argv[3], +process.argv[4] || 1], HOST = 'https://seoks.app', FC = path.join(os.tmpdir(), 'screen-gate-fonts');
const TY = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', css: 'text/css; charset=utf-8', json: 'application/json', svg: 'image/svg+xml', png: 'image/png' };
const SITES = Object.entries(JSON.parse(process.env.GATE_SITES || '{}')).sort((a, b) => b[0].length - a[0].length);
const S = {}, add = (k, ms) => { const s = S[k] || (S[k] = [0, 0, 0]); s[0]++; s[1] += ms; s[2] = Math.max(s[2], ms); }, tm = async (k, f) => { const t = Date.now(); try { return await f(); } finally { add(k, Date.now() - t); } };
const sha = u => require('crypto').createHash('sha1').update(u).digest('hex'), SCAN = fs.readFileSync(path.join(ROOT, 'core/ui/gate/scan.js'), 'utf8');
async function serve(rt) {
  const u = rt.request().url();
  if (u.startsWith(HOST + '/')) { let p = decodeURIComponent(new URL(u).pathname), sub = SITES.find(([k]) => p.startsWith(k)), f = sub ? path.join(sub[1], p.slice(sub[0].length)) : path.join(ROOT, p); try { if (fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); const b = fs.readFileSync(f); add('허브 파일 KB', b.length / 1024); return await rt.fulfill({ body: b, contentType: TY[f.split('.').pop()] || 'application/octet-stream' }); } catch { return rt.fulfill({ status: 404, body: '' }).catch(() => { }); } }
  if (/jsdelivr|googleapis|gstatic|unpkg|cloudflare/.test(u)) {
    const k = path.join(FC, (KIND[0] === 'w' ? 'w' : 'c') + sha(u)), h = new URL(u).host; if (fs.existsSync(k)) { add('글꼴 있던 것', 0); return rt.fulfill({ body: fs.readFileSync(k), contentType: fs.readFileSync(k + '.t', 'utf8'), headers: { 'access-control-allow-origin': '*' } }).catch(() => { }); }
    const r = await tm('글꼴 새로 받기 ' + h, () => rt.fetch({ timeout: 20000 }).catch(() => null)); if (r && r.ok()) return rt.fulfill({ response: r }).catch(() => { }); add('글꼴 못 받음 ' + h, 0); return rt.abort().catch(() => { });
  }
  return rt.abort().catch(() => { });
}
const INIT = `window.__mut=performance.now();new MutationObserver(()=>window.__mut=performance.now()).observe(document,{subtree:true,childList:true,attributes:true,characterData:true});`;
const calm = async (pg, max) => { const t0 = Date.now(); let why; while (Date.now() - t0 < max) { why = await pg.evaluate(() => performance.now() - window.__mut <= 140 ? '화면이 계속 바뀜' : document.fonts.status !== 'loaded' ? '글꼴 기다림' : '').catch(() => '못 물음'); if (!why) return; await new Promise(r => setTimeout(r, 50)); } add('안 가라앉음: ' + why, max); };
async function one(br, h) {
  const cx = await tm('창 만들기', () => br.newContext({ viewport: { width: 1690, height: 850 }, locale: 'ko-KR', timezoneId: 'Asia/Seoul', serviceWorkers: 'block' })); await cx.addInitScript(INIT); await cx.route('**/*', serve); const pg = await cx.newPage();
  await tm('열기', () => pg.goto(HOST + '/brief/#' + h, { waitUntil: 'load', timeout: 45000 }).catch(() => { })); await tm('가라앉기', () => calm(pg, 6000)); await tm('아무것도 안 묻기', () => pg.evaluate(() => 1)); await pg.evaluate(SCAN);
  for (let i = 0; i < 3; i++) { await tm('훑기', () => pg.evaluate(() => { window.__scan({}); return 1; })); await tm('사진', () => pg.screenshot({ type: 'jpeg', quality: 72 })); await tm('탭 누르기', () => pg.evaluate(i => { const b = document.querySelectorAll('.top .tab'); b[i % b.length]?.click(); }, i + 1)); await tm('누른 뒤 가라앉기', () => calm(pg, 2500)); }
  await tm('닫기', () => cx.close());
}
(async () => {
  const t = Date.now(), br = await tm('브라우저 켜기', () => KIND === 'webkit' ? webkit.launch() : chromium.launch({ ...(process.env.GATE_CHANNEL ? { channel: process.env.GATE_CHANNEL } : {}), args: KIND === 'chrome-nogpu' ? ['--disable-gpu'] : [] }));
  await Promise.all(['front', 'desk', 'etf', 'chart/NVDA'].slice(0, N).map(h => one(br, h))); await br.close(); console.log(`${KIND} 창 ${N}개 모두 ${((Date.now() - t) / 1000).toFixed(1)}초`);
  for (const [k, [n, s, m]] of Object.entries(S)) console.log(`  ${k}: ${n}번 · 평균 ${Math.round(s / n)} · 최대 ${Math.round(m)}`);
})();
