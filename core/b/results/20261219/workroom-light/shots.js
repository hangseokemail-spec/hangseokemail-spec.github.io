// 시험 화면: 때마다 1366×1024 한 장(?T= 서울 시각, ?wx= 날씨) + 해·달 표(moon-table.txt)
// 쓰는 법: (저장소 맨 위에서) npx http-server -p 8765 -s . &  →  node core/b/results/20261219/workroom-light/shots.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = __dirname;
const SHOTS = [['1-noon', 'T=2026-12-19T12:00'], ['2-dusk', 'T=2026-12-19T17:10'], ['3-night-moon', 'T=2026-12-19T21:00'], ['4-night-nomoon', 'T=2026-12-20T04:00'], ['5-dawn', 'T=2026-12-20T06:50'], ['6-rain', 'T=2026-12-19T14:00&wx=rain']];
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/open-meteo/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ current: { temperature_2m: 2, weather_code: 0, is_day: 1 }, daily: { sunrise: ['2026-12-19T07:40'], sunset: ['2026-12-19T17:18'] } }) }));
  const rows = [];
  for (const [n, q] of SHOTS) {
    await p.goto('http://localhost:8765/workroom/?' + q, { waitUntil: 'networkidle' });
    await p.waitForTimeout(4500);
    await p.screenshot({ path: path.join(OUT, n + '.png') });
    rows.push(n + '  ' + await p.evaluate(() => document.querySelector('#mapbox').title + ' · ' + document.querySelector('#mapbox').className + ' · 상태 줄 "' + document.querySelector('#bsky').textContent + '"'));
  }
  // 오늘 몇 시각 달 계산 표(페이지 안 moonAt은 감싸여 있어 같은 식을 title에서 읽음)
  for (const t of ['2026-12-19T13:00', '2026-12-19T18:00', '2026-12-19T21:00', '2026-12-20T00:00', '2026-12-20T02:30']) {
    await p.goto('http://localhost:8765/workroom/?T=' + t, { waitUntil: 'networkidle' }); await p.waitForTimeout(1500);
    rows.push('표 ' + t + '  ' + await p.evaluate(() => document.querySelector('#mapbox').title));
  }
  fs.writeFileSync(path.join(OUT, 'moon-table.txt'), rows.join('\n') + '\n');
  console.log(rows.join('\n')); console.log('페이지 오류', errs.length, errs.slice(0, 3).join(' | '));
  await b.close();
})();
