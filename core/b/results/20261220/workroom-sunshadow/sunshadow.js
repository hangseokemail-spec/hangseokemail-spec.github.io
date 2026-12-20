/* 해 공 자리 ↔ 그림자·창빛 방향 맞춤 검수 + 시각별 표 (12/20 석스님 "지금 태양 위치와 그림자 위치가 안 맞아")
   쓰기(저장소 맨 위): python3 -m http.server 8765 & node core/b/results/20261220/workroom-sunshadow/sunshadow.js
   항목 '해-그림자 방향 일치': 집 한가운데 → (해 공 x, 지평선) 방향과 그림자 방향이 정반대(180°±5°) — 해가 남쪽 ±40° 안·고도 3° 넘을 때.
   그리고 해 공 x가 방위에 따라 늘 한쪽으로만 감(단조). 사진 shots/<시각>.jpg */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const BASE = process.env.BASE || 'http://localhost:8765', OUT = path.join(__dirname, 'shots'); fs.mkdirSync(OUT, { recursive: true });
const DAY = process.env.DAY || '2026-12-20', TIMES = ['08:00', '09:44', '10:00', '12:00', '14:00', '16:00', '16:55'];
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/open-meteo|api\.met\.no/, r => r.abort()); await p.route(/^https:\/\/cdn\.jsdelivr/, r => r.abort());
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ v: 1, source: 'test', updated: new Date().toISOString(), projects: [], events: [], join: [], members: {} }) }));
  const rows = []; let bad = 0, mono = 0;
  for (const T of TIMES) {
    await p.goto(`${BASE}/workroom/?T=${DAY}T${T}&wx=clear`); await p.waitForFunction(() => window.WRT && document.querySelector('#mapbox').title); await p.waitForTimeout(1800);
    const r = await p.evaluate(() => {
      const B = document.querySelector('#mapbox'), bR = B.getBoundingClientRect(), mR = document.querySelector('.map').getBoundingClientRect(), s = mR.width / 1152;
      const m = B.title.match(/방위 (\d+)°, 높이 (-?\d+)°/), az = +m[1], el = +m[2], so = document.querySelector('#orbit .sun');
      const sx = parseFloat(so.style.left), sy = parseFloat(so.style.top), hz = parseFloat(getComputedStyle(B).getPropertyValue('--hz')) - 6;
      const cx = mR.left - bR.left + 576 * s, cy = mR.top - bR.top + 432 * s, t = (az - 180) * Math.PI / 180;
      const toSun = Math.atan2(hz - cy, sx - cx) * 180 / Math.PI, shadow = Math.atan2(0.85 * Math.cos(t), -Math.sin(t)) * 180 / Math.PI;   // 화면 각(오른쪽 0°, 아래 +)
      const lightIn = Math.atan2(0.85 * Math.cos(t), -Math.sin(t)) * 180 / Math.PI;   // 창빛이 방 안으로 뻗는 쪽(house.js pools u = −s) — 그림자와 같은 쪽
      const d = 180 - Math.abs(((toSun - shadow) % 360 + 540) % 360 - 180);   // 정반대면 0
      return { az, el, sunX: Math.round(sx), W: Math.round(bR.width), toSun: Math.round(toSun), shadow: Math.round(shadow), lightIn: Math.round(lightIn), off: +d.toFixed(1) };
    });
    r.T = T; r.ok = !(r.el > 3 && Math.abs(r.az - 180) <= 40) || r.off <= 5; if (!r.ok) bad++; rows.push(r);
    await p.screenshot({ path: path.join(OUT, T.replace(':', '') + '.jpg'), type: 'jpeg', quality: 80, clip: await (await p.$('#mapbox')).boundingBox() });
  }
  for (let i = 1; i < rows.length; i++) if (rows[i].el > 0 && rows[i - 1].el > 0 && rows[i].az > rows[i - 1].az && rows[i].sunX < rows[i - 1].sunX) mono++;
  const md = ['| 시각 | 방위 | 고도 | 해 공 x / 폭 | 집→해 방향(화면) | 그림자 방향(화면) | 창빛 방 안 방향 | 정반대에서 벗어남 | 판정 |', '|---|---|---|---|---|---|---|---|---|',
    ...rows.map(r => `| ${r.T} | ${r.az}° | ${r.el}° | ${r.sunX} / ${r.W} | ${r.toSun}° | ${r.shadow}° | ${r.lightIn}° | ${r.off}° | ${r.ok ? '맞음' : '어긋남'} |`)].join('\n');
  fs.writeFileSync(path.join(__dirname, 'table.md'), md + '\n'); console.log(md);
  const R = { sunShadowBad: bad, sunXnotMonotone: mono, err: errs.length }; console.log(JSON.stringify(R)); fs.writeFileSync(path.join(__dirname, 'check-out.json'), JSON.stringify({ rows, ...R }, null, 1)); await b.close();
})();
