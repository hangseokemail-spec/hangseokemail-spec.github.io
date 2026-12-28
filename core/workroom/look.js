/* 상황실 노선도를 다섯 크기, 여섯 상태로 띄워 글이 잘리거나 겹치는지, 방을 눌러 연 창이 화면 안에 있는지, 길이 자료와 같은지 본다.
   node core/workroom/look.js [--engine chromium|webkit] [--out 그림 폴더]   (NODE_PATH에 playwright)
   자료는 지금 허브의 core/ops/fresh_map.json이다. 고장과 늦음이 섞인 다섯 경우는 그 상태 칸만 바꿔 만든다. 화면 문(core/ui/gate)은 비밀번호 앞 화면만 보므로 이것을 따로 둔다 */
const PW = require('playwright'), fs = require('fs'), http = require('http'), path = require('path'), os = require('os'), { execFileSync } = require('child_process');
const A = process.argv, opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; }, HUB = path.resolve(__dirname, '../..'), ENG = opt('engine', 'chromium'), OUT = opt('out', path.join(os.tmpdir(), 'workroom-look'));
fs.mkdirSync(OUT, { recursive: true });
const J = p => JSON.parse(fs.readFileSync(path.join(HUB, p), 'utf8')), T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', webmanifest: 'application/json' };
const mats = ['s_text', 's_rep', 's_earn', 's_px', 's_mac', 's_big'], all = v => Object.fromEntries(mats.map(i => [i, v])), on = { brief: '정상', radar: '정상', top100: '정상' };
const CASES = { '지금': {}, '모두 정상': { ...on, ...all('정상') }, '실적만 고장': { ...on, ...all('정상'), s_earn: '고장' }, '고장과 늦음 하나씩': { ...on, ...all('정상'), s_earn: '고장', s_text: '늦음' },
  '여럿이 고장과 늦음': { ...on, ...all('고장'), brief: '고장', s_mac: '늦음', s_big: '늦음', s_px: '정상' }, '앱과 재료가 모두 고장': { ...all('고장'), brief: '늦음', radar: '늦음', top100: '고장' } };
const maps = Object.entries(CASES).map(([n, k], i) => { const d = J('core/ops/fresh_map.json'); for (const x of d.items) if (k[x.id]) x.state = k[x.id]; const f = path.join(OUT, `fresh${i}.json`); fs.writeFileSync(f, JSON.stringify(d)); return [n, JSON.parse(execFileSync('python3', [path.join(__dirname, 'map_state.py'), f], { encoding: 'utf8' }))]; });
const SIZES = [['아이패드', 1366, 1024], ['낮은 아이패드', 1180, 820], ['세로 아이패드', 1024, 1366], ['휴대폰', 390, 844], ['작은 휴대폰', 360, 740]];

const labels = () => {   // 이름표, 상태 줄, 범례가 지도 밖으로 나가거나 서로 겹치나
  const st = [...document.querySelectorAll('.stn')], box = document.querySelector('#rail').getBoundingClientRect(), M = (document.querySelector('.mapbox') || document.querySelector('#rail')).getBoundingClientRect(), bad = [], L = st.flatMap((e, i) => [...e.querySelectorAll('.nm,.ln')].map(x => ({ i, x, r: x.getBoundingClientRect(), t: x.innerText.replace(/\s+/g, ' ') })));
  const out = r => r.left < M.left - 1 || r.right > M.right + 1 || r.bottom > M.bottom + 1;
  for (const a of L) { if (out(a.r)) bad.push('밖 ' + a.t); if (a.x.scrollWidth > a.x.clientWidth + 1) bad.push('잘림 ' + a.t); for (const c of L) if (c.i > a.i && a.r.left < c.r.right - 1 && c.r.left < a.r.right - 1 && a.r.top < c.r.bottom - 1 && c.r.top < a.r.bottom - 1) bad.push(`겹침 ${a.t} / ${c.t}`); }
  return { bad, n: L.length, hit: L.filter(a => a.t === '영향 받음').length, way: [...document.querySelectorAll('.way')].map(e => e.className.replace('way ', '').replace(' go', '')).join(' ') };
};
const pop = () => {   // 방을 눌러 연 창
  const c = document.querySelector('.stopc'); if (!c) return ['창이 열리지 않음']; const R = c.getBoundingClientRect(), bad = [];
  if (R.left < -1 || R.right > innerWidth + 1 || R.top < -1 || R.bottom > innerHeight + 1) bad.push('창이 화면 밖');
  const g = document.createRange(), w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT), P = [];
  while (w.nextNode()) { const e = w.currentNode.parentElement; if (!w.currentNode.data.trim() || !e.checkVisibility()) continue; g.selectNodeContents(w.currentNode); for (const r of g.getClientRects()) if (r.width > 1) { P.push({ r, t: w.currentNode.data.trim().slice(0, 24) }); if (r.left < R.left - 1 || r.right > R.right + 1) bad.push('창 밖 글 ' + w.currentNode.data.trim().slice(0, 24)); } }
  P.forEach((a, i) => P.slice(i + 1).forEach(c => { if (a.r.left < c.r.right - 2 && c.r.left < a.r.right - 2 && a.r.top < c.r.bottom - 4 && c.r.top < a.r.bottom - 4) bad.push(`창 글 겹침 ${a.t} / ${c.t}`); }));
  return bad;
};
(async () => {
  let map, no = 0, seen = 0, pops = 0, hits = 0; const st = J('core/workroom/state.json');
  const s = http.createServer((q, r) => {
    let p = decodeURIComponent(q.url.split('?')[0]); const js = o => { r.setHeader('content-type', 'application/json'); r.end(JSON.stringify(o)); }, t = new Date().toISOString();
    if (p === '/api/radar/me') return js({ unlocked: true }); if (p === '/api/workroom/state' || p === '/core/workroom/state.json') return js({ ...st, at: t, built: t, map }); if (p.startsWith('/api/')) return js({ asks: [], ok: true });
    if (p.endsWith('/')) p += 'index.html'; const f = path.join(HUB, p); if (!f.startsWith(HUB)) { r.statusCode = 403; return r.end(); }
    try { const b = fs.readFileSync(f); r.setHeader('content-type', T[p.split('.').pop()] || 'application/octet-stream'); r.end(b); } catch { r.statusCode = 404; r.end(); }
  });
  await new Promise(k => s.listen(0, '127.0.0.1', k)); const b = await PW[ENG].launch(), url = `http://127.0.0.1:${s.address().port}/workroom/?rail`;
  for (const [n, w, h] of SIZES) {
    const cx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, hasTouch: true, isMobile: w < 640, locale: 'ko-KR', timezoneId: 'Asia/Seoul', serviceWorkers: 'block' }), p = await cx.newPage(), er = []; await cx.route(/api\.met\.no/, r => r.fulfill({ status: 503, headers: { 'access-control-allow-origin': '*' }, body: '{}' }));   // 날씨는 바깥 주소라 화면을 옮길 때 끊기면 사파리가 오류로 적는다
    p.on('pageerror', e => er.push('오류 ' + e.message));
    for (const [i, [k, m]] of maps.entries()) {
      map = m; er.length = 0; await p.goto(url); await p.waitForSelector('.stn', { timeout: 30000 }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
      const r = await p.evaluate(labels), bad = [...r.bad], want = m.links.map(l => l[2]).join(' '); if (r.way !== want) bad.push(`길이 자료와 다름 ${r.way} | ${want}`); seen++; hits += r.hit;
      await p.screenshot({ path: path.join(OUT, `${n}-${i}.png`) });
      for (const x of m.stops) { await p.evaluate(id => document.querySelector(`[data-stop="${id}"]`).click(), x.id); await p.waitForTimeout(120); bad.push(...(await p.evaluate(pop)).map(y => `${x.name}: ${y}`)); pops++; if (i === 5 && x.id === 'brief' || i === 4 && x.id === 'data') await p.screenshot({ path: path.join(OUT, `${n}-${i}-${x.id}.png`) }); await p.evaluate(() => document.querySelector('.stopc .mx')?.click()); await p.waitForTimeout(60); }
      bad.push(...er); if (bad.length) { no += bad.length; console.log(`${n} / ${k}\n  ` + [...new Set(bad)].join('\n  ')); }
    } await cx.close();
  }
  await b.close(); s.close(); console.log(`${ENG}: 화면 ${seen}장, 창 ${pops}개, '영향 받음'만 뜬 곳 ${hits}번, 걸린 것 ${no}건. 그림 ${OUT}`); process.exit(no ? 1 : 0);
})();
