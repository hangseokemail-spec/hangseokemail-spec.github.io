// 대장 전화 사진 2장: 저장소 맨 위에서 python3 -m http.server 8765 → node core/b/results/20261220/workroom-call/call-shots.js
const { chromium } = require('playwright'), path = require('path');
const BASE = process.env.BASE || 'http://localhost:8765';
const P = { ca: ['rest', 'rest', '쉬는 중'], cb: ['rest', 'rest', '쉬는 중'], astra: ['rest', 'rest', '쉬는 중'], gem: ['work', 'research', '긴 글 읽기'], muse: ['work', 'art', '표지 그리기'], dot: ['rest', 'rest', '쉬는 중'] };
let n = 0;
const STATE = () => { n++; const t = new Date().toISOString(), m = Object.fromEntries(Object.entries(P).map(([k, [state, kind, task]]) => [k, { state, kind, task, since: t, last: t, project: '시험' }]));
  if (n > 1) m.astra = { state: 'work', kind: 'research', task: '자료 찾기 새 일', asker: '클로드 A', since: t, last: t, project: '시험' };
  return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: m }; };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 2 });
  await p.route(/open-meteo|met\.no/, r => r.abort()); await p.route(/^https:\/\/cdn\.jsdelivr/, r => r.abort());
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) }));
  await p.goto(BASE + '/workroom/?T=2026-12-20T15:30&wx=clear'); await p.waitForFunction(() => window.WRT && Object.keys(WRT.chars).length > 8);
  await p.waitForFunction(() => document.querySelector('.ph.call'), null, { timeout: 30000 }); await p.waitForTimeout(500);
  const box = id => p.evaluate(id => { const r = WRT.chars[id].el.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }, id);
  for (const [id, nm] of [['ca', '1-대장-통화'], ['astra', '2-받는친구-울림']]) { const r = await box(id);
    await p.screenshot({ path: path.join(__dirname, nm + '.jpg'), type: 'jpeg', quality: 88, clip: { x: Math.max(0, r.x - 150), y: Math.max(0, r.y - 110), width: 340, height: 260 } }); }
  console.log('찍음'); await b.close();
})();
