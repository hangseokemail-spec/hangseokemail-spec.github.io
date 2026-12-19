// 화면 찍기: 저장소 맨 위에서 python3 -m http.server 8765 → node core/b/results/20261220/workroom-house3/shots.js [이름 …]
const { chromium } = require('playwright'); const path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, 'shots'); fs.mkdirSync(OUT, { recursive: true });
const BASE = process.env.BASE || 'http://localhost:8765';
const ALL = [['1-dawn', 'T=2026-12-20T07:20'], ['2-noon', 'T=2026-12-20T12:30'], ['3-dusk', 'T=2026-12-20T17:05'], ['4-night', 'T=2026-12-20T21:00'], ['5-rain', 'T=2026-12-20T14:00&wx=rain'], ['6-afternoon', 'T=2026-12-20T15:30'], ['7-morning', 'T=2026-12-20T09:00'], ['8-snow', 'T=2026-12-20T11:00&wx=snow'], ['9-night-nomoon', 'T=2026-12-20T05:30']];
// 시험 상태: 방마다 나눠 앉힘(대기실·음악·영상실은 빈 방)
const P = { ca: ['work', 'lead', '다음 일 고르기'], bd: ['work', 'post', '편지 가려 보기'], cb: ['work', 'code', '화면 고치기'], astra: ['work', 'research', '자료 찾기'], gem: ['work', 'research', '긴 글 읽기'], muse: ['work', 'art', '표지 그리기'], pickle: ['meet', 'meet', '순서 정하기'], grok: ['meet', 'meet', '순서 정하기'], dot: ['rest', 'rest', '쉬는 중'], vooy: ['rest', 'rest', '쉬는 중'] };
const STATE = () => { const t = new Date().toISOString(); return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: Object.fromEntries(Object.entries(P).map(([k, [state, kind, task]]) => [k, { state, kind, task, since: t, last: t, project: '시험' }])) }; };
const want = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: +(process.env.DPR || 1) }); const errs = [];
  p.on('pageerror', e => errs.push(String(e.stack || e))); p.on('requestfailed', r => /workroom/.test(r.url()) && errs.push('못 받음 ' + r.url()));
  await p.route(/open-meteo/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ current: { temperature_2m: 2, weather_code: 0 } }) }));
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) })); await p.route(/^https:\/\/(cdn\.jsdelivr)/, r => r.abort());
  for (const [n, q] of ALL) { if (want.length && !want.some(w => n.includes(w))) continue;
    await p.goto(`${BASE}/workroom/?${q}&wx=${/wx=/.test(q) ? '' : 'clear'}`.replace(/&wx=$/, '')); await p.waitForFunction(() => window.WRT && Object.keys(WRT.chars).length > 8); await p.waitForTimeout(700);
    await p.waitForTimeout(2500);
    await p.screenshot({ path: path.join(OUT, n + '.jpg'), type: 'jpeg', quality: 86 });
    if (process.env.ZOOM) await p.screenshot({ path: `/tmp/claude-0/w/z-${n}.png`, clip: { x: 288, y: 280, width: 756, height: 500 } });
    const r = await p.evaluate(() => ({ t: document.querySelector('#mapbox').title, lamp: Object.entries(WRT.LAMP).filter(x => x[1] > 0).map(x => x[0] + ' ' + Math.round(x[1] * 100) + '%').join(', '), occ: WRT.occ, pool: WRT.pool.size }));
    console.log(n, JSON.stringify(r)); }
  if (process.env.ROOMS) {   // 방마다 한 장(낮 15:30 · 밤 21:00)
    for (const T of ['15:30', '21:00']) { await p.goto(`${BASE}/workroom/?T=2026-12-20T${T}&wx=clear`); await p.waitForFunction(() => window.WRT && Object.keys(WRT.chars).length > 8); await p.waitForTimeout(2500);
      for (const r of ['lead', 'meet', 'post', 'research', 'dev', 'art', 'lounge', 'waitroom', 'media']) { await p.evaluate(r => document.querySelector(`.tile[data-room="${r}"]`).click(), r); await p.waitForTimeout(1100);
        await (await p.$('#mapbox')).screenshot({ path: path.join('/tmp/claude-0/w', `room-${T.slice(0, 2)}-${r}.png`) }); await p.evaluate(() => document.querySelector('#zoomx').click()); await p.waitForTimeout(100); } } }
  console.log('페이지 오류', errs.length, errs.slice(0, 4).join('\n')); await b.close();
})();
