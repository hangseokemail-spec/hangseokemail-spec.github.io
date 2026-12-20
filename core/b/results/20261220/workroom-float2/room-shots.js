// 방 9곳 가까이 보기(아이패드 12.9 가로 1366×1024) — 실화면: BASE=https://seoks.app node core/b/results/20261220/workroom-float2/room-shots.js [이름 꼬리]
// 상태는 house3 shots.js와 같은 시험 상태(방마다 나눠 앉힘), 낮 15:30 · 밤 21:00
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const BASE = process.env.BASE || 'http://localhost:8765', TAG = process.argv[2] || 'after', OUT = path.join(__dirname, 'before-after'); fs.mkdirSync(OUT, { recursive: true });
const P = { ca: ['work', 'lead', '다음 일 고르기'], bd: ['work', 'post', '편지 가려 보기'], cb: ['work', 'code', '화면 고치기'], astra: ['work', 'research', '자료 찾기'], gem: ['work', 'research', '긴 글 읽기'], muse: ['work', 'art', '표지 그리기'], pickle: ['meet', 'meet', '순서 정하기'], grok: ['meet', 'meet', '순서 정하기'], dot: ['rest', 'rest', '쉬는 중'], vooy: ['rest', 'rest', '쉬는 중'] };
const STATE = () => { const t = new Date().toISOString(); return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: Object.fromEntries(Object.entries(P).map(([k, [state, kind, task]]) => [k, { state, kind, task, since: t, last: t, project: '시험' }])) }; };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), errs = [];
  p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.route(/open-meteo/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ current: { temperature_2m: 2, weather_code: 0 } }) }));
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) })); await p.route(/\/api\/radar\/me/, r => r.fulfill({ contentType: 'application/json', body: '{"unlocked":true}' }));   // 잠금 화면만 건너뜀(배포 코드는 그대로)
  await p.route(/^https:\/\/cdn\.jsdelivr/, r => r.abort());
  for (const T of ['15:30', '21:00']) { await p.goto(`${BASE}/workroom/?T=2026-12-20T${T}&wx=clear`); await p.waitForFunction(() => document.querySelectorAll(".ch").length > 8, null, { timeout: 30000 }); await p.waitForTimeout(9000);
    for (const r of ['lead', 'meet', 'post', 'research', 'dev', 'art', 'lounge', 'waitroom', 'media']) { await p.evaluate(r => document.querySelector(`.tile[data-room="${r}"]`).click(), r); await p.waitForTimeout(1100);
      await (await p.$('#mapbox')).screenshot({ path: path.join(OUT, `${TAG}-room-${T.slice(0, 2)}-${r}.jpg`), type: 'jpeg', quality: 85 }); await p.evaluate(() => document.querySelector('#zoomx').click()); await p.waitForTimeout(100); } }
  console.log('주소', BASE, '페이지 오류', errs.length, errs.slice(0, 3).join('\n')); await b.close();
})();
