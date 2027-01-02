#!/usr/bin/env node
/* 화면 문: 글자가 겹치거나 잘리거나 갈라진 화면을 내보내기 전에 막는 공용 검사.
   node core/ui/gate/gate.js <앱,…|all> [--quick] [--engine chromium|webkit] [--size 이름,…] [--page 글자] [--dir 폴더] [--out 폴더] [--good 나가 있는 화면 폴더] [--live] [--jobs 4] [--only tabs]
   바뀐 탭부터(12/27 석스님): --diff는 나가 있는 화면(--good)과 그림을 견주어 바뀐 탭을 <out>/diff.json에 적는다. --tabs front,desk는 그 탭만, --rest front,desk는 나머지만 본다
   목록에 없는 화면: gate.js any --url /wealth/ --only tabs, 비공개 시안은 --dir <폴더>를 더한다
   끝 코드 0 통과, 1 막음, 2 검사를 못 함(글꼴이나 자료를 못 받음). 쓰는 법은 README.md */
const fs = require('fs'), path = require('path'), os = require('os');
const { chromium, webkit } = require('playwright');
const A = process.argv.slice(2), opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1] && !A[i + 1].startsWith('--') ? A[i + 1] : true; };
const HUB = path.resolve(__dirname, '../../..'), ALL = require('./apps.js')(opt), SZ = require('./sizes.json').sizes;
const DIR = opt('dir') ? path.resolve(opt('dir')) : null, ROOT = DIR || HUB, ENG = opt('engine', 'chromium'), OUT = path.resolve(opt('out', path.join(os.tmpdir(), 'screen-gate'))), JOBS = +opt('jobs', Math.max(2, os.cpus().length));
const ONE = opt('page'), QUICK = opt('quick'), SCAN = fs.readFileSync(path.join(__dirname, 'scan.js'), 'utf8'), HOST = 'https://seoks.app';
const TY = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', mjs: 'text/javascript', css: 'text/css; charset=utf-8', json: 'application/json', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', webp: 'image/webp', woff2: 'font/woff2', webmanifest: 'application/json' };
const FC = path.join(os.tmpdir(), 'screen-gate-fonts'); fs.mkdirSync(FC, { recursive: true });
const GOOD0 = opt('good') ? path.resolve(opt('good')) : null, PREV = GOOD0 && path.join(GOOD0, '../../prev', path.basename(GOOD0)); // 바뀐 탭만 통과해 먼저 나간 판이 있으면 그 앞의 다 통과한 판과 견준다(저와 견주면 무엇이든 '전부터 있던 것'이 된다)
const GOOD = PREV && fs.existsSync(PREV + '.json') ? PREV : GOOD0; // 지금 나가 있는 화면 코드. 같은 자료로 견주어 전부터 있던 것은 막지 않는다
const J = p => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
/* GATE_LIVE=1: GATE_SITES에 없는 다른 저장소 자료는 누구나 보는 실제 주소에서 한 번 받아 쓴다. 비공개 저장소의 열쇠가 필요 없고, 이미 공개된 것만 그림에 남는다 */
const LIVE = new Map(), live = p => { if (!LIVE.has(p)) LIVE.set(p, (async () => { for (let i = 0; i < 4; i++) { try { const r = await fetch(HOST + encodeURI(p), { headers: { 'user-agent': 'Mozilla/5.0 (seoks screen-gate)' }, signal: AbortSignal.timeout(20000) }); if (r.ok) return Buffer.from(await r.arrayBuffer()); if (r.status === 404) return null; } catch { } await sleep(800 * 2 ** i); } throw Object.assign(new Error('실제 주소의 자료를 못 받음 ' + p), { infra: 1 }); })()); return LIVE.get(p); };
const sleep = ms => new Promise(r => setTimeout(r, ms));

/* 장중 상태를 흉내 낼 때 쓰는 시세: 종가에서 조금 움직인 값 */
let PX = null; const px = () => { if (PX) return PX; PX = {}; try { for (const r of J('pb/board.json').rows) PX[r.t] = +r.px; } catch { } return PX; };
const nextOpen = () => { let d; try { d = new Date(J('pb/live.json').next + 'T15:30:00Z'); } catch { d = new Date(); } return d; }; // 뉴욕 오전 장중

const mem = new Map();
// 12/25 GATE_SITES='{"/seoks/":"<seoks 사본>","/top100/gh-data/":"<top100 data 갈래>","/top100/":"<top100 사본>"}' — 다른 저장소 자료도 실제처럼(브리프 S&P 500 차트가 빈 채로 통과하던 것). 없으면 예전처럼 허브만.
const SITES = Object.entries(JSON.parse(process.env.GATE_SITES || '{}')).sort((a, b) => b[0].length - a[0].length);
async function serve(rt, st) {
  const u = rt.request().url();
  if (u.startsWith(HOST + '/')) {
    let p = decodeURIComponent(new URL(u).pathname); if (/^\/api\//.test(p)) return rt.fulfill({ status: 503, body: '{}' });
    if (process.env.GATE_LIVE && /^\/(seoks|top100)\//.test(p) && !DIR && !SITES.some(([k]) => p.startsWith(k))) { try { const b = await live(p); if (!b) st.miss.add(p); return await rt.fulfill(b ? { body: b, contentType: TY[p.split('.').pop()] || 'application/octet-stream' } : { status: 404, body: '' }); } catch (e) { if (e.infra && !now.infra) { now.infra = 1; console.log(e.message); } return rt.abort().catch(() => { }); } }
    let f = path.join(ROOT, p); const sub = SITES.find(([k]) => p.startsWith(k)); if (sub) f = path.join(sub[1], p.slice(sub[0].length)); if (st.old) { const g = path.join(GOOD, p.endsWith('/') ? p + 'index.html' : p); if (fs.existsSync(g) && fs.statSync(g).isFile()) f = g; } if (!f.startsWith(ROOT) && !st.old && !sub || f.includes('..')) return rt.abort(); 
    try { if (fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); return await rt.fulfill({ body: fs.readFileSync(f), contentType: TY[f.split('.').pop()] || 'application/octet-stream' }); } catch { st.miss.add(p); return rt.fulfill({ status: 404, body: '' }).catch(() => { }); }
  }
  if (st.live && u.includes('/quote?t=')) { const at = Math.floor(nextOpen() / 1000), q = {}; decodeURIComponent(u.split('?t=')[1]).split(',').forEach((t, i) => { const c = px()[t]; if (c) { const m = 1 + [.031, -.028, .012, -.041][i % 4]; q[t] = [+(c * m).toFixed(2), +((m - 1) * 100).toFixed(2), at, c, c, +(c * Math.max(1, m) * 1.004).toFixed(2), +(c * Math.min(1, m) * .996).toFixed(2)]; } }); return rt.fulfill({ body: JSON.stringify({ q }), contentType: 'application/json', headers: { 'access-control-allow-origin': '*' } }); }
  if (/^https:\/\/(cdn\.jsdelivr\.net|fonts\.googleapis\.com|fonts\.gstatic\.com|unpkg\.com|cdnjs\.cloudflare\.com)\//.test(u)) {
    const k = path.join(FC, ENG[0] + require('crypto').createHash('sha1').update(u).digest('hex'));
    if (!mem.has(k)) mem.set(k, (async () => { if (fs.existsSync(k)) return { h: fs.readFileSync(k + '.t', 'utf8'), b: fs.readFileSync(k) }; for (let i = 0; i < 4; i++) { try { const r = await rt.fetch({ timeout: 20000 }); if (r.ok()) { const b = await r.body(), h = r.headers()['content-type'] || ''; fs.writeFileSync(k + '.t', h); fs.writeFileSync(k, b); return { h, b }; } } catch { } await sleep(500 * 2 ** i); } mem.delete(k); return null; })());
    const v = await mem.get(k); if (v) return rt.fulfill({ body: v.b, contentType: v.h, headers: { 'access-control-allow-origin': '*' } }).catch(() => { }); st.font.add(u.slice(0, 90)); return rt.abort().catch(() => { });
  }
  return rt.abort().catch(() => { });
}

/* 화면이 가라앉을 때까지: 바뀜이 120ms 동안 없고 글꼴이 다 오면 끝 */
const INIT = `window.__mut=performance.now();new MutationObserver(()=>window.__mut=performance.now()).observe(document,{subtree:true,childList:true,attributes:true,characterData:true});
addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='*,*::before,*::after{animation-duration:0s!important;animation-delay:0s!important;transition:none!important;scroll-behavior:auto!important;caret-color:transparent!important}';document.head.append(s)});`;
const calm = async (pg, max = 2500) => { const t0 = Date.now(); await sleep(60); while (Date.now() - t0 < max) { const ok = await pg.evaluate(() => performance.now() - window.__mut > 140 && document.fonts.status === 'loaded').catch(() => false); if (ok) return; await sleep(50); } };
const cold = pg => pg.waitForFunction(() => ![...document.querySelectorAll('iframe')].some(f => f.matches('.cold') && f.checkVisibility()), null, { timeout: 8000 }).catch(() => { });
const frames = async pg => { const L = [pg.mainFrame()]; for (const f of pg.frames()) if (f !== pg.mainFrame()) { const h = await f.frameElement().catch(() => null); if (h && await h.evaluate(e => e.checkVisibility({ visibilityProperty: true }) && e.getBoundingClientRect().width > 50).catch(() => 0)) L.push(f); } return L; };

/* 누를 수 있는 것: 탭, 고르기 단추, 창을 여는 단추, 접힌 칸. 같은 모양이 아홉 개 넘게 늘어서면 처음 것과 글이 가장 긴 것만 */
const BTN = nope => {
  const pops = [...document.querySelectorAll('dialog[open],[aria-modal=true],[role=dialog]')].filter(e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().height > 40), root = pops.pop() || document;
  const sig = e => e.tagName + '.' + (typeof e.className === 'string' ? e.className : '').split(/\s+/).filter(c => !/^(on|sel|active)$/.test(c)).slice(0, 1).join('.'), G = new Map(), o = [];
  for (const e of root.querySelectorAll('button,[role=tab],[role=button],summary,nav a[href^="#"],[onclick],.clk,[aria-haspopup]')) {
    if (e.disabled || !e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) || e instanceof SVGElement || nope && e.matches(nope)) continue; const t = (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40), r = e.getBoundingClientRect();
    if (r.width < 4 || /^(닫기|✕|×|‹|이전|뒤로|›|다음)/.test(t) || /로그아웃|삭제|내 종목/.test(t)) continue;
    const p = e.parentElement, q = p.parentElement, k = [q && sig(q), sig(p), sig(e)].join('>'); if (!G.has(k)) G.set(k, []); G.get(k).push({ e, t, n: e.textContent.trim().length });
  }
  for (const [k, L] of G) { const pickd = L.length > 12 ? [L[0], [...L].sort((a, b) => b.n - a.n)[0]] : L; for (const x of new Set(pickd)) o.push(k + '|' + x.t + '|' + (x.e.id || L.filter(y => y.t === x.t).indexOf(x))); }
  window.__btn = key => { for (const [k, L] of G) for (const x of L) if (k + '|' + x.t + '|' + (x.e.id || L.filter(y => y.t === x.t).indexOf(x)) === key) return x.e; return null; };
  return { list: o, pop: !!pops.length || root !== document };
};

/* 칸 안 빈 공간(석스님 2026-12-27 "비어보이는 공간 없게 잘 재치해"): 앱이 fill에 적은 칸마다 마지막 내용(글, 그림, 안쪽 상자)과 칸 바닥 사이가 48px과 칸 높이의 12%를 모두 넘으면 막는다 */
const FILL = sel => { const o = []; for (const e of document.querySelectorAll(sel)) { if (!e.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue; const R = e.getBoundingClientRect(); if (R.height < 160 || R.width < 200) continue; let m = R.top; const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), g = document.createRange();
  while (w.nextNode()) if (w.currentNode.data.trim()) { g.selectNodeContents(w.currentNode); m = Math.max(m, g.getBoundingClientRect().bottom); } for (const x of e.querySelectorAll('*')) { const c = getComputedStyle(x); if (/^(svg|img|canvas)$/i.test(x.tagName) || !/^(rgba\(0, 0, 0, 0\)|transparent)$/.test(c.backgroundColor)) m = Math.max(m, x.getBoundingClientRect().bottom); }
  const gap = R.bottom - parseFloat(getComputedStyle(e).paddingBottom) - m; if (gap > 48 && gap > R.height * .12) o.push({ lv: '막음', k: '칸 아래가 비어 있음', a: '.' + String(e.className).split(' ').filter(x => x !== 'full').join('.'), b: '', t: (e.querySelector('h2') || e).textContent.trim().slice(0, 30), t2: '', px: Math.round(gap), box: [R.left, m, R.width, gap].map(Math.round) }); } return o; };
/* 문단과 상자의 양끝(석스님 2026-12-27 "문단 정렬 제대로..아래쪽 도형과 문단 가로폭을 맞춰야지"): 앱이 edge에 적은 글마다 ① 마지막 줄 말고는 줄 끝이 칸의 오른쪽 끝에서 1.6글자 넘게 모자라면, ② 바로 위나 아래 상자와 왼쪽, 오른쪽 끝이 3px 넘게 다르면 막는다. 한 줄에 18글자가 안 드는 좁은 칸은 뺀다 */
const EDGE = sel => { const o = [], ok = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }), g = document.createRange(), box = e => { const c = getComputedStyle(e); return !/^(rgba\(0, 0, 0, 0\)|transparent)$/.test(c.backgroundColor) || parseFloat(c.borderLeftWidth) > 0; };
  for (const e of document.querySelectorAll(sel)) { if (!ok(e) || e.closest('[data-textfit="off"]') || e.querySelector('p,li,div,ul,table')) continue; const t = e.textContent.trim(), c = getComputedStyle(e), fs = parseFloat(c.fontSize), fr = [...e.getClientRects()].filter(q => q.width), R = fr[0] || e.getBoundingClientRect(), l0 = R.left + parseFloat(c.paddingLeft) + parseFloat(c.borderLeftWidth), r0 = R.right - parseFloat(c.paddingRight) - parseFloat(c.borderRightWidth); if (t.length < 30 || r0 - l0 < fs * 18 || /center|right|end/.test(c.textAlign)) continue;
    const put = (k, px, t2, b) => o.push({ lv: '막음', k, a: (e.parentElement.className ? '.' + String(e.parentElement.className).split(' ')[0] + '>' : '') + e.tagName.toLowerCase(), b: b || '', t: t.slice(0, 30), t2: t2 || '', px: Math.round(px), box: [R.left, R.top, R.width, R.height].map(Math.round) });
    g.selectNodeContents(e); const L = []; for (const q of g.getClientRects()) { if (q.width < 1) continue; const m = (q.top + q.bottom) / 2, z = fr.find(y => q.left >= y.left - 2 && q.left < y.right) || R, k = L.find(x => x.z === z && Math.abs(x.m - m) < fs * .6); if (k) k.r = Math.max(k.r, q.right); else L.push({ m, r: q.right, z }); }
    L.sort((a, b) => fr.indexOf(a.z) - fr.indexOf(b.z) || a.m - b.m); const far = Math.max(0, ...L.slice(0, -1).map(x => x.z.right - (R.right - r0) - x.r));   // 신문처럼 여러 단이면 단마다 잰다 if (far > fs * 1.6) put('문단 끝이 들쭉날쭉함', far);
    if (fr.length < 2) for (const n of [e.previousElementSibling, e.nextElementSibling]) { if (!n || !ok(n)) continue; const B = (box(n) ? [n] : [...n.children].filter(x => ok(x) && box(x))).map(x => x.getBoundingClientRect()); if (!B.length) continue; const l = Math.min(...B.map(q => q.left)), r = Math.max(...B.map(q => q.right)); if (r - l < (r0 - l0) * .6) continue; const d = Math.max(Math.abs(l - l0), Math.abs(r - r0)); if (d > 3) put('문단과 상자의 너비가 다름', d, '', '.' + String(n.className).split(' ')[0]); } } return o; };
const TAB = require('./tabs.js'), tabs = [];
const { report, key: gkey, fresh } = require('./report.js'), now = [], was = [], again = [], met = new Set(), miss = new Set(), errs = [], shots = [];
async function visit(br, app, url, sn, live, old, re) { // old: 지금 나가 있는 화면, re: 새로 걸린 화면을 한 번 더
  const z = SZ[sn], cfg = ALL[app], st = { live, miss, font: new Set(), old }, res = re ? again : old ? was : now;
  const cx = await br.newContext({ viewport: { width: z.w, height: z.h }, isMobile: !!(z.phone || z.text), hasTouch: !!(z.phone || z.touch), deviceScaleFactor: 1, locale: 'ko-KR', timezoneId: 'Asia/Seoul', serviceWorkers: 'block', ignoreHTTPSErrors: true });
  await cx.addInitScript(INIT); if (z.text) await cx.addInitScript(`addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='html,body{-webkit-text-size-adjust:${z.text * 100}%!important;text-size-adjust:${z.text * 100}%!important}';document.head.append(s)})`); await cx.route('**/*', rt => serve(rt, st)); const pg = await cx.newPage(); if (live) await pg.clock.setFixedTime(nextOpen());
  pg.on('pageerror', e => errs.push(`${app} ${url} ${sn}: ${e.message.slice(0, 160)}`)); pg.on('dialog', d => d.dismiss().catch(() => { }));
  const seen = new Set(), sigs = new Set(); let n = 0;
  const look = async trail => {
    let pop = false;
    for (const f of await frames(pg)) {
      let r = null; try { if (!await f.evaluate(() => !!window.__scan)) await f.evaluate(SCAN); const go = async () => { const q = await f.evaluate(o => window.__scan(o), { skip: cfg.skip }); if (cfg.fill && z.w >= 760) q.out.push(...await f.evaluate(FILL, cfg.fill)); if (cfg.edge && z.w >= 800) q.out.push(...await f.evaluate(EDGE, cfg.edge)); return q; }; r = await go(); if (r.out.some(o => o.lv === '막음' && !met.has(gkey(app, o)))) { await sleep(500); await calm(pg); r = await go(); for (const o of r.out) met.add(gkey(app, o)); } } catch (e) { if (!/Target|detached|navigat|destroyed/i.test(e.message)) errs.push(`검사 오류 ${app} ${url} ${sn}: ${e.message.slice(0, 300)}`); continue; }
      pop = pop || r.pop; const key = r.sig + r.pop; if (sigs.has(key)) continue; sigs.add(key); n++;
      const id = `${app}-${ENG}-${sn}-${String(res.length).padStart(4, '0')}`, rec = { app, url, size: sn, live: !!live, trail: trail.join(' › '), frame: f === pg.mainFrame() ? '' : new URL(f.url()).pathname, out: r.out, id, texts: r.n }; res.push(rec);
      const bad = r.out.some(o => o.lv === '막음'); if (old || re) continue; if (bad || trail.length <= 1 && !opt('noshot')) { rec.shot = id + '.jpg'; let off = [0, 0]; if (rec.frame) { const b = await (await f.frameElement()).boundingBox().catch(() => null); if (b) off = [b.x, b.y]; } rec.off = off; const low = r.out.some(o => o.lv === '막음' && o.box && o.box[1] + o.box[3] + off[1] > z.h); await pg.screenshot({ path: path.join(OUT, rec.shot), type: 'jpeg', quality: 72, fullPage: low }).catch(() => { }); }
    }
    return pop;
  };
  const start = async () => { for (let i = 0; i < 3; i++) { st.font.clear(); await pg.goto(HOST + url, { waitUntil: 'load', timeout: 45000 }).catch(e => errs.push(`${app} ${url} ${sn}: ${e.message.slice(0, 120)}`)); await sleep(300); await calm(pg, 6000); await cold(pg); /* 화면 안에 다른 앱을 불러오는 앱(석스 콜)은 그 앱이 뜬 뒤에 누른다 */ if (await pg.$('iframe')) await calm(pg, 6000); if (!st.font.size) return; } throw Object.assign(new Error('글꼴을 못 받음 ' + [...st.font][0]), { infra: 1 }); };
  const shut = async () => { await pg.keyboard.press('Escape').catch(() => { }); await calm(pg, 500); for (const f of await frames(pg)) await f.evaluate(() => { const P = [...document.querySelectorAll('dialog[open],[aria-modal=true],[role=dialog]')].filter(e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true })); const p = P.pop(); if (!p) return; const b = [...p.querySelectorAll('button')].find(b => /^(닫기|✕|×)/.test((b.getAttribute('aria-label') || b.textContent).trim())); if (b) b.click(); else if (p.close) p.close(); }).catch(() => { }); await calm(pg, 700); };
  /* 탭 높이: 모든 탭을 한 번에 견줘야 하므로 앱과 크기마다 한 일감으로 따로 돈다 */
  if (url.startsWith('탭 ')) {
    url = url.slice(2).trim();
    try {
      await start(); let sh = 0; const still = async q => { await calm(q); await cold(q); }, snap = old || re ? null : async () => { const s = `${app}-${ENG}-${sn}-탭${sh++}.jpg`; await pg.screenshot({ path: path.join(OUT, s), type: 'jpeg', quality: 72, fullPage: true }).catch(() => { }); return s; }, L = await TAB.walk(pg, cfg.tabs || cfg.menu, still, snap);
      /* 안쪽 화면은 빨리 보는 크기와 세로·PC 크기에서만(크기를 골라 부르면 늘). 주소는 apps.js의 pages와 화면에 보이는 링크에서 모은다 */
      const me = new URL(HOST + url), deep = L.length > 1 && (z.quick || z.tabs || opt('size')) ? await TAB.inner(pg, cfg.tabs || cfg.menu, still, snap, L, cfg.pages(J).map(u => new URL(HOST + u)).filter(u => u.pathname === me.pathname && u.search === me.search && u.hash.length > 1 && !L.own.has(u.hash)).map(u => u.hash)) : [];
      for (const G of [L, ...deep]) {
        const at = G.screen || '', O = TAB.judge(G), stop = cfg.even; for (const o of O) if (stop && !(o.no && o.k === '큰 빈칸')) o.lv = '막음';
        G.forEach((x, i) => res.push({ app, url, size: sn, live: !!live, tab: 1, trail: (at ? at + ' ' : '') + x.name, frame: '', out: O.filter(o => o.i === i), id: `${app}-${sn}-${at}탭${i}`, texts: 0, shot: x.shot }));
        if (!old && !re) tabs.push({ app, at, size: sn, w: z.w, h: z.h, list: G.map(x => ({ name: x.name, end: x.m.end, part: x.blank ? Math.round(x.blank.view * 100) : 0, box: x.blank?.box, shot: x.shot })) });
      }
    } catch (e) { if (e.infra) now.infra = 1; console.log(`탭 높이를 못 잼 ${app} ${sn}: ${e.message.slice(0, 160)}`); if (cfg.even) errs.push(`검사 오류 ${app} 탭 높이 ${sn}: ${e.message.slice(0, 200)}`); }
    return cx.close().catch(() => { });
  }
  try {
    await start(); if (await pg.evaluate(() => [document, ...[...document.querySelectorAll('iframe')].filter(f => f.checkVisibility()).map(f => f.contentDocument)].map(d => d?.body?.innerText || '').join('').trim().length < 20)) errs.push(`${app} ${url} ${sn}: 화면이 비어 있음`);
    await look([]); const MAX = +opt('max', QUICK ? 40 : 90); let trail = [];
    for (let i = 0; i < MAX * 2 && n < MAX; i++) {
      let hit = null, fr = null; for (const f of (await frames(pg)).reverse()) { const L = await f.evaluate(BTN, cfg.menu).catch(() => null); if (!L) continue; const k = L.list.filter(k => !seen.has(k)).pop(); if (k) { hit = k; fr = f; break; } if (L.pop) { fr = f; break; } }
      if (!hit) { if (fr) { await shut(); trail = []; const still = await fr.evaluate(BTN, cfg.menu).catch(() => ({})); if (still.pop) break; continue; } break; }
      seen.add(hit); const h0 = pg.url(); const ok = await fr.evaluate(k => { const e = window.__btn(k); if (!e) return 0; e.click(); return 1; }, hit).catch(() => 0); if (!ok) continue; await calm(pg);
      if (!pg.url().startsWith(HOST) || new URL(pg.url()).pathname !== new URL(HOST + url).pathname) { await start(); continue; }
      await look([hit.split('|')[1]]);
      if (pg.url() !== h0 && ALL[app].pages && !hit.startsWith('NAV') && !/tab/i.test(hit)) { await start(); } // 다른 회사로 넘어간 단추면 제자리로
    }
  } catch (e) { errs.push(`${app} ${url} ${sn}: ${e.message.slice(0, 200)}`); if (e.infra) now.infra = 1; }
  await cx.close().catch(() => { });
}

/* 바뀐 탭 가리기: 같은 자료, 같은 시각으로 나가 있는 화면과 새 화면을 그려 그림이 한 점이라도 다르면 바뀐 탭이다. 다르게 나오면 한 번 더 그려 본다.
   파일 이름으로 가리지 않는 까닭은 함께 쓰는 css나 부품이 어느 탭을 바꿨는지 이름만으로는 알 수 없어서다. 누른 뒤에만 보이는 창이 바뀐 것은 여기서 안 잡히고 나머지를 잴 때 잡힌다 */
const tabOf = u => (u.split('#')[1] || '').split('/')[0];
async function diff(br, app) {
  if (!GOOD) throw new Error('--good이 없음'); const at = new Date(), L = [], C = new Set(), pages = ALL[app].pages(J).filter(u => !ONE || u.includes(ONE)); for (const u of pages) for (const s of Object.keys(SZ).filter(k => SZ[k].quick)) L.push([u, s]);
  const draw = async (u, sn, old) => { const z = SZ[sn], st = { miss, font: new Set(), old }, cx = await br.newContext({ viewport: { width: z.w, height: z.h }, isMobile: !!z.phone, hasTouch: !!(z.phone || z.touch), deviceScaleFactor: 1, locale: 'ko-KR', timezoneId: 'Asia/Seoul', serviceWorkers: 'block', ignoreHTTPSErrors: true });
    try { await cx.addInitScript(INIT); await cx.route('**/*', rt => serve(rt, st)); const pg = await cx.newPage(); await pg.clock.setFixedTime(at); for (let i = 0; i < 3; i++) { st.font.clear(); await pg.goto(HOST + u, { waitUntil: 'load', timeout: 45000 }); await sleep(300); await calm(pg, 6000); await sleep(400); await calm(pg, 2000); if (!st.font.size) break; } if (st.font.size) throw new Error('글꼴을 못 받음 ' + [...st.font][0]); return require('crypto').createHash('sha1').update(await pg.screenshot({ fullPage: true })).digest('hex'); } finally { await cx.close().catch(() => { }); } };
  await Promise.all(Array.from({ length: JOBS }, async () => { let j; while (j = L.shift()) { const [u, s] = j, t = tabOf(u); if (C.has(t)) continue; const a = [await draw(u, s, true)], b = [await draw(u, s, false)]; if (a[0] !== b[0]) { a.push(await draw(u, s, true)); b.push(await draw(u, s, false)); } if (!a.some(x => b.includes(x))) C.add(t); } }));
  const tabs = [...new Set(pages.map(tabOf))]; return { changed: tabs.filter(t => C.has(t)), all: tabs, share: pages.filter(u => C.has(tabOf(u))).length / pages.length };
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true }); for (const f of fs.readdirSync(OUT)) if (/\.(jpg|json|md|html)$/.test(f)) fs.unlinkSync(path.join(OUT, f));
  const names = !A[0] || A[0] === 'all' ? Object.keys(ALL).filter(k => !ALL[k].private) : A[0].split(','), sizes = opt('size') ? opt('size').split(',') : Object.keys(SZ).filter(k => !SZ[k].tabs && (!QUICK || SZ[k].quick)), t0 = Date.now(), jobs = [];
  for (const a of names) { if (!ALL[a]) { console.error('모르는 앱', a); process.exit(2); } for (const u of ALL[a].pages(J)) { if (ONE && !u.includes(ONE)) continue; for (const s of sizes) { jobs.push([a, u, s, !!opt('live')]); if (!QUICK && !opt('live') && !DIR && SZ[s].live) jobs.push([a, u, s, true]); } } }
    if (!opt('live') && (!ONE || opt('only') === 'tabs')) for (const a of names) for (const s of opt('size') ? sizes : [...sizes, ...(QUICK ? [] : Object.keys(SZ).filter(k => SZ[k].tabs))]) jobs.push([a, '탭 ' + (ONE || ALL[a].pages(J)[0]), s, false]);
  if (opt('only') === 'tabs') jobs.splice(0, jobs.length, ...jobs.filter(j => j[1].startsWith('탭 ')));
  if (opt('tabs')) { const T = new Set(opt('tabs').split(',')); jobs.splice(0, jobs.length, ...jobs.filter(j => !j[1].startsWith('탭 ') && T.has(tabOf(j[1])))); }
  if (opt('rest')) { const T = new Set(opt('rest').split(',')); jobs.splice(0, jobs.length, ...jobs.filter(j => j[1].startsWith('탭 ') || !T.has(tabOf(j[1])))); }
  if (opt('part')) { const [i, m] = opt('part').split('/').map(Number); jobs.splice(0, jobs.length, ...jobs.filter((_, k) => k % m === i - 1)); }
  if (!jobs.length) { console.error('볼 화면이 없다'); process.exit(2); } const total = jobs.length, jobs0 = [...jobs];
  // 12/25 GATE_CHANNEL=chrome: 집 PC에 깔린 크롬으로(테스트용 크롬 받기가 막힐 때)
  const br = await (ENG === 'webkit' ? webkit : chromium).launch(ENG === 'webkit' ? {} : { ...(process.env.GATE_CHANNEL ? { channel: process.env.GATE_CHANNEL } : {}), args: process.platform === 'win32' ? ['--disable-gpu'] : [] }); // 집 PC에서 다른 일(3D 그리기)과 그래픽 카드를 다투지 않게
  if (opt('diff')) { const r = await diff(br, names[0]).catch(e => ({ error: e.message })); fs.writeFileSync(path.join(OUT, 'diff.json'), JSON.stringify(r)); console.log(r.error ? '바뀐 탭을 못 가림: ' + r.error : `바뀐 탭 ${r.changed.join(', ') || '없음'} / 모두 ${r.all.length} · ${Math.round((Date.now() - t0) / 1000)}초`); await br.close(); process.exit(r.error || now.infra ? 2 : 0); }
  const all = () => Promise.all(Array.from({ length: JOBS }, async () => { let j; while (j = jobs.shift()) await visit(br, ...j); })); await all();
  if (GOOD) { const k = new Set(now.filter(r => r.out.some(o => o.lv === '막음')).map(r => JSON.stringify([r.app, (r.tab ? '탭 ' : '') + r.url, r.size, r.live, true]))); jobs.push(...[...k].map(x => JSON.parse(x))); await all(); }
  // 새로 걸린 것은 그 화면을 한 번 더 연다. 다시 열어 안 나오면 그리는 중에 잡힌 것이라 막지 않고 알림으로 남긴다
  { const F = fresh(now, GOOD ? was : null), k = new Set(now.filter(r => r.out.some(o => F.has(gkey(r.app, o)))).map(r => JSON.stringify([r.app, (r.tab ? '탭 ' : '') + r.url, r.size, r.live]))); for (const x of k) { const j = JSON.parse(x); jobs.push([...j, false, true]); if (GOOD) jobs.push([...j, true]); } await all(); }
  // --solo는 탭이 하나뿐인 호(Seoks Weekly). 탭을 한 크기에서도 못 찾았는데 통과라고 하면 안 된다(잠긴 화면, 잘못 적은 단추)
  for (const a of names) if (!opt('solo') && ALL[a].even && jobs0.some(j => j[0] === a && j[1].startsWith('탭 ')) && !tabs.some(t => t.app === a && t.list.length > 1)) errs.push(`검사 오류 ${a}: 탭을 못 찾아 세로 길이를 재지 못함. apps.js의 tabs를 본다`);
  const code = report({ tabs, res: now, again, was: GOOD ? was : null, errs, miss: [...miss], names, engine: ENG, out: OUT, secs: Math.round((Date.now() - t0) / 1000), visits: total, infra: now.infra, sizes: SZ, all: ALL });
  // 눈으로 볼 그림: 걸린 곳 한 장, 앱마다 크기별 화면 모음 한 장
  try { const p = await br.newPage({ viewport: { width: 1500, height: 900 } }); await p.goto(require('url').pathToFileURL(path.join(OUT, 'sheet.html')).href); await p.evaluate(() => Promise.all([...document.images].map(i => { i.loading = 'eager'; return i.decode().catch(() => { }); }))); for (const e of await p.$$('section')) { const id = await e.getAttribute('id'), b = await e.boundingBox(); if (b) { await p.screenshot({ path: path.join(OUT, id + '.jpg'), type: 'jpeg', quality: 70, fullPage: true, clip: { x: b.x, y: b.y, width: b.width, height: Math.min(b.height, 7000) } }); console.log('눈으로 볼 그림: ' + path.join(OUT, id + '.jpg')); } } } catch (e) { console.log('그림 모음을 못 만듦', e.message.slice(0, 100)); }
  await br.close(); process.exit(code);
})();
