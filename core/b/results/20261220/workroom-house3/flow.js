/* 편지 종이 흐름 4컷 — 저장소 맨 위에서 python3 -m http.server 8765 → node core/b/results/20261220/workroom-house3/flow.js
   세 친구가 동시에 바깥 일(시킨 동료 없음)을 받음 → 배달원이 종이를 들고 북문으로 → 분류 책상에 쌓임 → 주인이 집어 자기 방 책상에 → 일 끝나면 접혀 서랍으로 */
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, 'shots'); fs.mkdirSync(OUT, { recursive: true });
let phase = 0; const ids = ['ca', 'bd', 'cb', 'astra', 'gem', 'muse', 'pickle', 'grok', 'dot', 'vooy'];
const W = { cb: ['code', '화면 고치기'], astra: ['research', '자료 찾기'], muse: ['art', '표지 그리기'] };
const STATE = () => { const t = new Date().toISOString(); const M = {};
  for (const id of ids) M[id] = phase === 1 && W[id] ? { state: 'work', kind: W[id][0], task: W[id][1] } : { state: 'rest', kind: 'rest', task: '쉼' };
  for (const id in M) Object.assign(M[id], { since: t, last: t, project: '시험' });
  return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: M }; };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) }));
  await p.route(/open-meteo|jsdelivr/, r => r.abort());
  await p.goto('http://localhost:8765/workroom/?T=2026-12-20T15:00&wx=clear'); await p.waitForFunction(() => window.WRT && Object.keys(WRT.chars).length > 8); await p.waitForTimeout(4000);
  phase = 1; await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  const log = async n => console.log(n, JSON.stringify(await p.evaluate(() => WRT.PAPERS.map(q => q.owner.m.name + ':' + q.st)).catch(() => [])));
  const clip = { x: 520, y: 230, width: 560, height: 330 };
  for (let i = 0; i < 60; i++) { await p.waitForTimeout(1000); const st = await p.evaluate(() => WRT.PAPERS.map(q => q.st).join(','));
    if (i % 3 === 0) await log(i);
    if (!fs.existsSync(OUT + '/flow-1.jpg') && /bag/.test(st) && await p.evaluate(() => WRT.courier && WRT.toF(WRT.courier.x, WRT.courier.y)[1] > 160)) await p.screenshot({ path: OUT + '/flow-1.jpg', type: 'jpeg', quality: 88, clip });
    if (!fs.existsSync(OUT + '/flow-2.jpg') && /desk/.test(st)) await p.screenshot({ path: OUT + '/flow-2.jpg', type: 'jpeg', quality: 88, clip });
    if (!fs.existsSync(OUT + '/flow-3.jpg') && /hand/.test(st)) await p.screenshot({ path: OUT + '/flow-3.jpg', type: 'jpeg', quality: 88, clip });
    if (!fs.existsSync(OUT + '/flow-4.jpg') && (st.match(/work/g) || []).length >= 2) { await p.waitForTimeout(800); await p.screenshot({ path: OUT + '/flow-4.jpg', type: 'jpeg', quality: 88 }); }
    if (fs.existsSync(OUT + '/flow-4.jpg') && i > 30 && phase === 1) { phase = 2; console.log('일 끝 신호'); }
    if (phase === 2 && !st) break; }
  await log('끝'); console.log('서랍', JSON.stringify(await p.evaluate(() => WRT.FILED)), '오류', errs.length, errs.slice(0, 3)); await b.close();
})();
