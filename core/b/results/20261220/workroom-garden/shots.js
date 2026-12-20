// 계절 정원 사진: 저장소 맨 위에서 python3 -m http.server 8765 → node core/b/results/20261220/workroom-garden/shots.js [이름 …]
const { chromium } = require('playwright'); const path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, 'shots'); fs.mkdirSync(OUT, { recursive: true });
const BASE = process.env.BASE || 'http://localhost:8765';
const D = ['2027-03-25', '2027-04-10', '2027-05-20', '2027-07-15', '2027-09-01', '2027-10-25', '2027-11-15', '2026-12-20', '2027-01-20'];
const ALL = D.map(d => [d.slice(5), `T=${d}T13:00&wx=clear`]).concat([['01-20-snow', 'T=2027-01-20T13:00&wx=snow'], ['04-10-night', 'T=2027-04-10T21:00&wx=clear']]);
const STATE = () => ({ v: 1, source: 'test', updated: new Date().toISOString(), projects: [], events: [], join: [], members: {} });
const want = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: +(process.env.DPR || 1) }); const errs = [];
  p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.route(/open-meteo|api\.met\.no/, r => r.abort());
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) })); await p.route(/^https:\/\/(cdn\.jsdelivr)/, r => r.abort());
  for (const [n, q] of ALL) { if (want.length && !want.some(w => n.includes(w))) continue;
    await p.goto(`${BASE}/workroom/?${q}`); await p.waitForFunction(() => window.WRT && document.querySelector('#garden')); await p.waitForTimeout(2500);
    const box = await (await p.$('#mapbox')).boundingBox();
    await p.screenshot({ path: path.join(OUT, n + '.jpg'), type: 'jpeg', quality: 84, clip: box });
    console.log(n, await p.evaluate(() => document.querySelector('.map').dataset.garden)); }
  console.log('페이지 오류', errs.length, errs.slice(0, 4).join('\n')); await b.close();
})();
