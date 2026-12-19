// 1차(명세 전) 시험 화면: 새벽·낮·노을·밤(불 켜진 방)·비 + 방 전등 수
// 쓰는 법: (저장소 맨 위에서) npx http-server -p 8765 -s . &  →  node core/b/results/20261220/workroom-house/shots.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = __dirname;
const SHOTS = [['1-dawn', 'T=2026-12-20T07:20'], ['2-noon', 'T=2026-12-20T12:30'], ['3-dusk', 'T=2026-12-20T17:05'], ['4-night-lamp', 'T=2026-12-20T21:00'], ['5-rain', 'T=2026-12-20T14:00&wx=rain']];
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/open-meteo/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ current: { temperature_2m: 2, weather_code: 0, is_day: 1 }, daily: { sunrise: ['2026-12-20T07:38'], sunset: ['2026-12-20T17:13'] } }) }));
  const rows = [];
  for (const [n, q] of SHOTS) {
    await p.goto('http://localhost:8765/workroom/?' + q, { waitUntil: 'networkidle' });
    await p.waitForTimeout(5000);
    await p.screenshot({ path: path.join(OUT, n + '.png') });
    rows.push(n + '  ' + await p.evaluate(() => {
      const t = [...document.querySelectorAll('.tile')], nm = e => (e.querySelector('.tl')?.textContent || e.dataset.room || '?').replace(/\d+명/, '').trim();
      return document.querySelector('#mapbox').title + ' · 불 켜진 방 ' + t.filter(e => e.classList.contains('lit')).length + '(' + t.filter(e => e.classList.contains('lit')).map(nm).join(',') + ') · 은은한 거실 ' + t.filter(e => e.classList.contains('cozy')).length + ' · 사람 있는 방 ' + t.filter(e => /\d+명/.test(e.querySelector('.tl')?.textContent || '')).length;
    }));
  }
  fs.writeFileSync(path.join(OUT, 'shots.txt'), rows.join('\n') + '\n');
  console.log(rows.join('\n')); console.log('페이지 오류', errs.length, errs.slice(0, 3).join(' | '));
  await b.close();
})();
