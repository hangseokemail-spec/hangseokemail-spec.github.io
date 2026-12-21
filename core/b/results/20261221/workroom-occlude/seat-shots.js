// 앉는 자리 37곳을 모두 채워 가까이 찍음(움직임 멈춤) — node core/b/results/20261221/workroom-occlude/seat-shots.js <꼬리> [시각] · 저장소 맨 위에서 python3 -m http.server 8765
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const BASE = process.env.BASE || 'http://localhost:8765', TAG = process.argv[2] || 'after', T = process.argv[3] || '15:30', OUT = process.env.OUT || path.join(__dirname, 'seats'); fs.mkdirSync(OUT, { recursive: true });
const ids = ['ca', 'bd', 'cb', 'astra', 'gem', 'muse', 'pickle', 'grok', 'dot', 'vooy'];
const STATE = () => { const t = new Date().toISOString(); return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: Object.fromEntries(ids.map(k => [k, { state: 'work', kind: 'code', task: '시험', since: t, last: t, project: '시험' }])) }; };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 3 }), errs = []; p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.route(/open-meteo/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ current: { temperature_2m: 2, weather_code: 0 } }) }));
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) })); await p.route(/\/api\/radar\/me/, r => r.fulfill({ contentType: 'application/json', body: '{"unlocked":true}' }));
  await p.route(/^https:\/\/cdn\.jsdelivr/, r => r.abort());
  await p.route(/\/workroom\/wr\.js/, async r => { const q = await r.fetch(), t = await q.text(); r.fulfill({ response: q, body: t.replace('if (LOCAL) window.WRT = {', 'window.WRT = { draw, makeChar, ISIT, map,') }); });   // 검수용으로 안쪽 함수만 밖에 보이게(배포 코드는 그대로)
  await p.goto(`${BASE}/workroom/?T=2026-12-20T${T}&wx=clear`); await p.waitForFunction(() => document.querySelectorAll('.ch').length > 8, null, { timeout: 30000 }); await p.waitForTimeout(6000);
  await p.evaluate(() => { window.requestAnimationFrame = () => 0; });
  await p.addStyleTag({ content: '.ch .tag,.ch .bub,.ch .hand,.ch .zz,.ch .emo,.map>.tl{display:none!important}' });
  const box = {};
  for (const r of ['meet', 'research', 'dev', 'art', 'lounge', 'waitroom', 'media']) for (const mode of ['on', 'off']) {
    if (mode === 'off' && TAG !== 'before') continue;
    const clip = await p.evaluate(([r, mode]) => { const { chars, draw, makeChar, ISIT, map, RM } = WRT, L = Object.values(chars).filter(c => c.m.sprite !== 'bird' && c.m.sprite !== 'dot' && ISIT.has(c.m.sprite)); let i = 0;
      const q = RM[r].seats.filter(s => s[2] !== 'S'); for (const c of Object.values(chars)) c.el.hidden = true;
      const X = q.map(s => s[0]), Y = q.map(s => s[1]);
      const need = q.length; while (L.length < need) { const m = { ...L[L.length % 7].m, id: 'x' + L.length, clone: 1 }; L.push(makeChar(m)); }
      for (const s of q) { const c = L[i++]; Object.assign(c, { path: [], room: r, x: s[0], y: s[1], face: s[2], cut: s[5] || 0, pull: s[6], lift: s[7], sid: s[8], sitT: 0, pose: 'type', t: 1.6, fun: null, dir: 1 }); c.dest = { ...c }; c.st = { state: 'work' }; c.el.hidden = mode === 'off'; draw(c); c.el.style.transition = 'none'; }
      const M = map.getBoundingClientRect(), z = M.width / map.offsetWidth; return { x: M.left + (Math.min(...X) - 60) * z, y: M.top + (Math.min(...Y) - 80) * z, width: (Math.max(...X) - Math.min(...X) + 120) * z, height: (Math.max(...Y) - Math.min(...Y) + 125) * z }; }, [r, mode]);
    await p.waitForTimeout(900); await p.screenshot({ path: path.join(OUT, `${TAG}-${r}${mode === 'off' ? '-빈자리' : ''}-${T.slice(0, 2)}.png`), clip }); }
  console.log('오류', errs.length, errs.slice(0, 3).join('\n')); await b.close();
})();
