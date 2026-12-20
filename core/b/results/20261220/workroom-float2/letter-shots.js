// 편지 든 배달원·친구 사진: python3 -m http.server 8765 → node core/b/results/20261220/workroom-float2/letter-shots.js <꼬리>
const { chromium } = require('playwright'), path = require('path');
const TAG = process.argv[2] || 'after';
const P = { ca: ['rest', 'rest', '쉼'], astra: ['rest', 'rest', '쉼'], gem: ['rest', 'rest', '쉼'] };
let n = 0;
const STATE = () => { n++; const t = new Date().toISOString(), m = Object.fromEntries(Object.entries(P).map(([k, [state, kind, task]]) => [k, { state, kind, task, since: t, last: t, project: '시험' }]));
  if (n > 1) m.astra = { state: 'work', kind: 'research', task: '자료 찾기 새 일', since: t, last: t, project: '시험' };
  return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: m }; };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 3 });
  await p.route(/open-meteo|met\.no|jsdelivr/, r => r.abort());
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) }));
  await p.goto('http://localhost:8765/workroom/?T=2026-12-20T15:30&wx=clear'); await p.waitForFunction(() => window.WRT && Object.keys(WRT.chars).length > 8);
  const shot = async (sel, nm) => { const r = await p.evaluate(sel); if (!r) return console.log('없음', nm);
    await p.screenshot({ path: path.join(__dirname, 'before-after', `${nm}-${TAG}.jpg`), type: 'jpeg', quality: 85, clip: { x: r.x - 50, y: r.y - 45, width: 140, height: 110 } }); };
  await p.waitForFunction(() => WRT.courier && !WRT.courier.el.hidden && WRT.courier.path.length > 2 && WRT.PAPERS.some(q => q.st === 'bag'), null, { timeout: 40000, polling: 100 });
  await p.waitForTimeout(300);
  await shot(() => { const r = WRT.courier.el.getBoundingClientRect(); return { x: r.x, y: r.y }; }, '배달원-편지');
  await p.waitForFunction(() => WRT.PAPERS.some(q => q.st === 'hand' && q.owner.path.length > 3), null, { timeout: 60000, polling: 100 });
  await p.waitForTimeout(600);
  await shot(() => { const q = WRT.PAPERS.find(q => q.st === 'hand'); const r = q.owner.el.getBoundingClientRect(); return { x: r.x, y: r.y }; }, '친구-편지');
  console.log('찍음'); await b.close();
})();
