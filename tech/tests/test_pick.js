// node tech/tests/test_pick.js  조건으로 고르기를 눌러 본다(묶음 → 조건 → 차례 → 저장 → 회사 → 뒤로)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const ROOT = path.resolve(__dirname, '../..'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const srv = http.createServer((q, r) => { let f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(b) }) });
const D = JSON.parse(fs.readFileSync(path.join(ROOT, 'tech/data/screen.json'))), R = D.rows.map(r => Object.fromEntries(D.cols.map((c, i) => [c, r[i]])));
srv.listen(0, async () => {
  const at = `http://localhost:${srv.address().port}/tech/screen.html`, b = await chromium.launch(), bad = [];
  const size = async ([w, h]) => {
    const p = await (await b.newContext({ viewport: { width: w, height: h } })).newPage(), small = w <= 1000, n = () => p.locator('.sum h2').textContent().then(parseFloat); p.on('pageerror', e => bad.push(w + e.message));
    const fit = async s => assert.deepEqual(await p.evaluate(() => [document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight, document.querySelector('.tb').scrollWidth - document.querySelector('.tb').clientWidth]), [0, 0, 0], `${w} ${s}`);
    if (w !== 1440) await p.route('**/api/radar/plan', r => r.fulfill({ json: { list: [{ t: R[0].t, show: true }, { t: R[1].t, passed: 2, trust: '약함', show: false }, { t: R[2].t, show: true }, { t: R[3].t, passed: 1 }] } }));     // 1440은 카드를 못 받은 날
    let un = w === 1440; const S0 = JSON.parse(fs.readFileSync(path.join(ROOT, 'tech/screen_sets.json'))), js = (r, c, j) => r.fulfill({ status: c, json: j });     // 잠긴 기기에는 비밀번호 칸만. 표는 연 뒤에만
    await p.route('**/api/radar/me', r => js(r, 200, { ok: true, unlocked: un })); await p.route('**/api/radar/screen', r => un ? js(r, 200, { ok: true, d: D, s: S0 }) : js(r, 401, { ok: false })); await p.route('**/api/radar/login', r => { un = r.request().postDataJSON().pw === 'ok'; return js(r, un ? 200 : 401, { ok: un }) });
    await p.goto(at);
    if (!un) { await p.waitForSelector('#pw:visible'); assert.equal(await p.locator('tbody tr').count(), 0); assert.ok(!await p.locator('main').isVisible()); await p.fill('#pw', 'no'); await p.click('#go'); await p.waitForFunction(() => document.querySelector('#msg').textContent); assert.ok(!un); await p.fill('#pw', 'ok'); await p.click('#go') }
    await p.waitForSelector('tbody tr'); assert.ok(!await p.locator('#gate').isVisible()); assert.equal(await n(), R.length); await fit('처음'); assert.equal(await p.locator('tbody small u').count(), w === 1440 ? 0 : 2, '카드 표시');
    if (w !== 1440) { await p.click('#only'); assert.equal(await n(), 2, '카드 있는 곳만'); await fit('카드만'); await p.click('[data-off=card]'); assert.equal(await n(), R.length) }
    await p.click('[data-set=growcheap]'); const want = R.filter(r => r.sq >= 15 && r.pe != null && r.pe >= 0 && r.pe <= 20).length; assert.equal(await n(), want); await fit('묶음'); assert.match(await p.locator('.past').textContent(), /같은 섹터의 중간보다/);
    const open = async t => { if (small) await p.click('#edit'); if (w < 2200) await p.click(`[data-tab="${t}"]`) }, shut = async () => { if (small) await p.click('#see') };
    await open('값과 빚'); const c = p.locator('[data-k=de]:not([disabled])').first(), left = +await c.locator('i').textContent(); await c.click(); await shut(); assert.equal(await n(), left, w + ' 단추의 수와 결과'); await fit('조건 더함');
    await p.click('#save'); assert.equal(await p.locator('.my').count(), 1); await p.click('#clear'); assert.equal(await n(), R.length); await p.click('[data-my="0"]'); assert.equal(await n(), left);
    await p.click('[data-sort=pe]'); const v = await p.evaluate(() => { const i = [...document.querySelectorAll('thead th')].findIndex(e => e.querySelector('[data-sort=pe]')); return [...document.querySelectorAll('tbody tr')].map(r => parseFloat(r.children[i].textContent)) }); assert.deepEqual(v, [...v].sort((a, b) => a - b));
    await p.click('#how'); assert.match(await p.locator('#help').textContent(), /SEC/); await p.click('#shut');
    const t = await p.locator('tbody tr').first().getAttribute('data-t'); await p.locator('tbody tr').first().click(); await p.waitForURL(u => u.hash === '#' + t && !u.pathname.includes('screen')); await p.goBack(); await p.waitForSelector('tbody tr'); assert.equal(await n(), left, '뒤로 오면 조건이 남아 있음');
    for (const [id, ts] of Object.entries(D.new?.by || {}).slice(0, 2)) { await p.click('#clear').catch(() => { }); await p.click(`[data-set="${id}"]`); assert.equal(await p.locator('tbody small em').count(), ts.length, '새로 든 곳'); assert.match(await p.locator('.nu b').textContent(), new RegExp(` ${ts.length}$`)); await fit('새로') }
    await p.click('[data-del="0"]'); assert.equal(await p.locator('.my').count(), 0); await p.close();
  };
  try { await Promise.all([[2541, 1290], [1440, 900], [1366, 1024], [1024, 1366], [834, 1194], [390, 844], [320, 640]].map(size)); assert.deepEqual(bad, []); console.log('통과') }
  catch (e) { console.log(e.stack.slice(0, 900)); process.exitCode = 1 } finally { await b.close(); srv.close() }
});
