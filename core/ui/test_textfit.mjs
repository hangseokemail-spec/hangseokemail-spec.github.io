// 글자 맞춤 시험(헤드리스 크롬) — node core/ui/test_textfit.mjs [--pages brief,radar] [--shots <폴더>] [--base https://seoks.app]
// 줄마다 '낱말 사이 평균 간격 ÷ 글자 폭'을 재서 문단 안 줄끼리의 표준편차를 '붙이기 전(?textfit=0)'과 견준다. --base를 주면 전 = 그 주소(지금 올라가 있는 판).
// 저장소 뿌리를 작은 서버로 띄우고, 없는 파일은 seoks.app에서 받아 준다.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import {createRequire} from 'node:module'; import {fileURLToPath} from 'node:url';
const {chromium} = createRequire(import.meta.url)('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), arg = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : process.argv[i + 1]; };
const PAGES = {fixture: '/core/ui/fixture.html', brief: '/brief/#front', brief2: '/brief/#brief', lens: '/brief/#lens', desk: '/brief/#desk', flow: '/brief/#flow', seokonomy: '/seokonomy/', radar: '/radar/', radarco: '/radar/#AVGO', lab: '/stock/?only=lab#backtest', finder: '/stock/?only=lab#finder', retire: '/stock/?only=retire#plan', goal: '/stock/?only=retire#goal', wealth: '/wealth/', picker: '/chart/view.html', hub: '/', top100: '/top100/', guru13f: '/guru13f/', nova: '/nova/', gyeol: '/gyeol/', modum: '/gyeol/modum/', bioinfo: '/bioinfo-manual/', aimanual: '/ai-manual/', dangol: '/dangol/'};
const want = arg('--pages', 'fixture').split(','), shots = arg('--shots', ''), base = arg('--base', ''), slow = +arg('--slow', 1);
const SIZE = {세로: [1032, 1376], 가로: [1376, 1032], 폰: [390, 844]}, sizes = arg('--sizes', '세로,가로,폰').split(',');
const INJ = process.argv.includes('--inject');   // 아직 안 붙인 다른 저장소 앱에 한 줄을 끼워 미리 본다
const MIME = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webmanifest': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg'};
const srv = http.createServer(async (q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u);
  if (f.startsWith(ROOT) && fs.existsSync(f) && fs.statSync(f).isFile()) { r.writeHead(200, {'content-type': (MIME[path.extname(f)] || 'application/octet-stream') + ';charset=utf-8'}); return fs.createReadStream(f).pipe(r); }
  try { const x = await fetch('https://seoks.app' + q.url); r.writeHead(x.status, {'content-type': x.headers.get('content-type') || ''}); let b = Buffer.from(await x.arrayBuffer());
    if (INJ && /html/.test(x.headers.get('content-type') || '')) { const t = b.toString(); if (!t.includes('textfit.js')) b = Buffer.from(t.replace(/<\/body>/i, '<script src="/core/ui/textfit.js" defer></script></body>')); } r.end(b); } catch { r.writeHead(502); r.end(); }
}).listen(0);
await new Promise(k => srv.once('listening', k)); const local = `http://127.0.0.1:${srv.address().port}`;

const METRIC = () => {
  const rg = document.createRange(), P = [];
  for (const el of document.querySelectorAll('p,li,dd,blockquote,.j,.sm,.bwhat,.qs,li>div,li>span,[data-textfit]')) {
    if (!el.offsetWidth || (el.checkVisibility && !el.checkVisibility()) || (el.textContent || '').trim().length < 50 || el.querySelector('p,li,div,table,br') || el.closest('svg,button,[data-textfit="off"]')) continue;
    const cs = getComputedStyle(el); if (/flex|grid/.test(cs.display) || !/justify|start|left/.test(cs.textAlign)) continue;
    const fs = parseFloat(cs.fontSize), tw = document.createTreeWalker(el, 4), W = []; let sp = true;
    while (tw.nextNode()) { const t = tw.currentNode.data, re = /\S+/g; let m, at = 0; while ((m = re.exec(t))) { if (m.index > at) sp = true; rg.setStart(tw.currentNode, m.index); rg.setEnd(tw.currentNode, m.index + m[0].length); const b = rg.getBoundingClientRect(); W.push({l: b.left, r: b.right, n: m[0].length, sp}); sp = false; at = m.index + m[0].length; } if (t.length > at) sp = true; }
    const L = []; let c = null, p = null; for (const w of W) { if (!c || w.l < p.r - fs * .5) L.push(c = {g: [], w: 0, n: 0, r: 0}); else if (w.sp) c.g.push(w.l - p.r); c.w += w.r - w.l; c.n += w.n; c.r = w.r; p = w; }
    const X = L.slice(0, -1).filter(l => l.g.length > 1); if (X.length < 2) continue;
    const v = X.map(l => l.g.reduce((a, b) => a + b, 0) / l.g.length / fs), mean = v.reduce((a, b) => a + b, 0) / v.length;
    const R = el.getBoundingClientRect().right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth);
    P.push({sd: Math.sqrt(v.reduce((a, b) => a + (b - mean) ** 2, 0) / v.length), mean, max: Math.max(...v), rag: Math.max(...X.map(l => Math.abs(R - l.r))), n: X.length});
  }
  const avg = k => +(P.reduce((a, p) => a + p[k] * p.n, 0) / Math.max(1, P.reduce((a, p) => a + p.n, 0))).toFixed(4);
  return {문단: P.length, 줄: P.reduce((a, p) => a + p.n, 0), 표준편차: avg('sd'), 평균간격: avg('mean'), 최대간격: avg('max'), 오른쪽들쭉: avg('rag'), 넘침: document.documentElement.scrollWidth - innerWidth, tf: window.TextFit ? TextFit.stats : null};
};
const br = await chromium.launch(); let bad = 0;
if (want.includes('fixture')) {   // 동작 시험: 글이 안 바뀌나·숨은 탭·다시 그리기·창 폭·빼는 자리
  const pg = await br.newPage({viewport: {width: 820, height: 1180}}); await pg.goto(local + PAGES.fixture + '?textfit=0'); const raw = await pg.evaluate(() => document.querySelector('main').textContent);
  await pg.goto(local + PAGES.fixture); await pg.waitForLoadState('networkidle').catch(() => 0); await pg.waitForTimeout(900);
  const n = id => pg.evaluate(i => document.getElementById(i).querySelectorAll('tf-l').length, id), t = [];
  t.push(['글이 그대로', await pg.evaluate(() => document.querySelector('main').textContent) === raw]);
  for (const id of ['a', 'f', 'b', 'r', 'm', 'k']) t.push([`다듬음 #${id}`, await n(id) > 0]);
  for (const id of ['c', 'e', 'hp']) t.push([`안 건드림 #${id}`, await n(id) === 0]);
  const split = () => pg.evaluate(() => { const el = document.getElementById('j'), w = document.createTreeWalker(el, 4), r = document.createRange(); let prev = null; const bad = []; while (w.nextNode()) { const t = w.currentNode; for (let i = 0; i < t.length; i++) { if (/\s/.test(t.data[i])) { prev = null; continue; } r.setStart(t, i); r.setEnd(t, i + 1); const b = r.getBoundingClientRect(); if (prev && b.left < prev.left && t.data[i] !== '(') bad.push(t.data.slice(Math.max(0, i - 4), i) + '｜' + t.data.slice(i, i + 4)); prev = b; } } return bad; });
  let cut = []; for (let w = 11; w < 24; w += .5) { await pg.evaluate(x => { document.getElementById('j').style.width = x + 'em'; }, w); await pg.waitForTimeout(230); cut.push(...await split()); } t.push([`숫자·부호 뒤 조사가 안 갈라짐(${cut.join(' ')})`, !cut.length]);
  t.push(['br 앞 줄은 그대로', await pg.evaluate(() => document.getElementById('b').firstChild.nodeType === 3)]);
  t.push(['되돌림 없음', await pg.evaluate(() => TextFit.stats.back) === 0]);
  await pg.evaluate(() => { document.getElementById('h').hidden = false; }); await pg.waitForTimeout(500); t.push(['숨은 탭 열면 다듬음', await n('hp') > 0]);
  await pg.evaluate(() => { document.getElementById('a').innerHTML = '새로 그린 글도 바로 다듬어져야 한다. 앱이 같은 자리에 다른 글을 넣으면 앞에 감싼 것은 사라지고 새 글이 들어온다. 그때 폭은 그대로여도 글이 바뀌었으니 다시 재어 글자 사이를 나눈다. 한 줄로 끝나지 않게 조금 더 길게 적는다.'; }); await pg.waitForTimeout(500); t.push(['다시 그린 글', await n('a') > 0]);
  const runs = await pg.evaluate(() => TextFit.stats.paras); await pg.evaluate(() => TextFit.run()); t.push(['안 바뀌면 다시 안 함', await pg.evaluate(() => TextFit.stats.paras) === runs]);
  await pg.setViewportSize({width: 500, height: 900}); await pg.waitForTimeout(700); t.push(['폭 바뀌면 한 줄 안', await pg.evaluate(() => [...document.querySelectorAll('tf-l')].every(b => b.getClientRects().length < 2))]);
  await pg.evaluate(() => document.body.insertAdjacentHTML('beforeend', '<table style="width:120px"><tr><td id="nw" style="white-space:nowrap">12-24</td><td>이중 바닥에서 되돌리는 신호가 나온 자리</td></tr></table>')); await pg.waitForTimeout(500);
  await pg.evaluate(() => document.fonts.dispatchEvent(new Event('loadingdone'))); await pg.waitForTimeout(700); t.push(['글꼴이 뜬 뒤 다시 맞춰도 앱이 적은 nowrap은 남음', await pg.evaluate(() => getComputedStyle(document.getElementById('nw')).whiteSpace) === 'nowrap']);
  for (const [k, ok] of t) { if (!ok) bad++; console.log((ok ? '좋음 ' : '문제 ') + k); } await pg.close();
}
for (const name of want) for (const s of sizes) {
  const out = {};
  for (const when of ['전', '후']) {
    const pg = await br.newPage({viewport: {width: SIZE[s][0], height: SIZE[s][1]}, deviceScaleFactor: shots ? 2 : 1, hasTouch: true}), errs = [];
    pg.on('pageerror', e => errs.push(String(e).slice(0, 160))); pg.on('console', m => { if (m.type() === 'warning' && /글자 맞춤/.test(m.text())) errs.push(m.text().slice(0, 200)); });
    if (slow > 1) { const c = await pg.context().newCDPSession(pg); await c.send('Emulation.setCPUThrottlingRate', {rate: slow}); }
    let u = PAGES[name]; if (when === '전' && !base) u = u.includes('?') ? u.replace('?', '?textfit=0&') : u.replace(/(#|$)/, '?textfit=0$1');
    await pg.goto((when === '전' && base ? base : local) + u, {waitUntil: 'load', timeout: 60000}).catch(e => errs.push('열기 ' + e.message.slice(0, 80)));
    await pg.waitForLoadState('networkidle', {timeout: 12000}).catch(() => 0); await pg.waitForTimeout(1500 * Math.min(slow, 3));
    out[when] = await pg.evaluate(METRIC); out[when].errs = errs;
    if (shots) { fs.mkdirSync(shots, {recursive: true}); await pg.screenshot({path: `${shots}/${name}_${s}_${when}.png`}); }
    await pg.close();
  }
  const a = out.전, b = out.후, ok = b.문단 === 0 || ((b.표준편차 <= Math.max(a.표준편차, .03) || a.오른쪽들쭉 > 8 && b.오른쪽들쭉 < a.오른쪽들쭉 && b.표준편차 < .2) && b.넘침 <= Math.max(0, a.넘침) && !b.errs.length && b.tf); if (!ok) bad++;
  console.log(`${ok ? '좋음' : '문제'} ${name} ${s}: 문단 ${b.문단}·줄 ${b.줄} | 줄 간 표준편차 ${a.표준편차} → ${b.표준편차} | 가장 넓은 간격 ${a.최대간격} → ${b.최대간격} | 오른쪽 ${a.오른쪽들쭉} → ${b.오른쪽들쭉}px | 넘침 ${a.넘침} → ${b.넘침}` + (b.tf ? ` | ${b.tf.paras}문단 ${b.tf.ms.toFixed(0)}ms(${b.tf.runs}번, 되돌림 ${b.tf.back})` : '') + (b.errs.length ? ' | ' + b.errs.join(' / ') : '') + (a.errs.length ? ' | (전에도) ' + a.errs.join(' / ') : ''));
}
await br.close(); srv.close(); process.exit(bad ? 1 : 0);
