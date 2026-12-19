// 날씨 자동 연동 검사: 기상청 → 통합 → MET Norway → 저장본 순서, 바뀔 때 서서히, 끊겨도 유지. 쓰기(저장소 맨 위, http.server 8765 켠 뒤): node core/b/results/20261220/workroom-house3/weather-link.js
const { chromium } = require('playwright'); let bad = 0; const ok = (c, m, x) => { if (!c) bad++; console.log(c ? '통과' : '틀림', m, x ?? ''); };
const hr = i => new Date(Math.floor(Date.now() / 3600e3) * 3600e3 + i * 3600e3 + 9 * 3600e3).toISOString().slice(0, 16), H = [-1, 0, 1, 2, 3, 4];
const om = v => ({ hourly: { time: H.map(hr), ...Object.fromEntries(Object.entries(v).map(([k, x]) => [k, H.map(() => x)])) } });
const met = (sym, cl) => ({ properties: { timeseries: H.map(i => ({ time: new Date(Math.floor(Date.now() / 3600e3) * 3600e3 + i * 3600e3).toISOString(), data: { instant: { details: { air_temperature: 5, cloud_area_fraction: cl, cloud_area_fraction_low: cl, cloud_area_fraction_medium: 0, cloud_area_fraction_high: 0, wind_speed: 2, wind_from_direction: 300 } }, next_1_hours: { summary: { symbol_code: sym }, details: { precipitation_amount: 2 } } } })) } });
(async () => {
  const b = await chromium.launch(), cx = await b.newContext({ viewport: { width: 1366, height: 1024 } }), p = await cx.newPage(), errs = []; p.on('pageerror', e => errs.push(String(e)));
  let A = om({ temperature_2m: 3, weather_code: 3, cloud_cover: 100, cloud_cover_low: 5, cloud_cover_mid: 0, cloud_cover_high: 100, wind_speed_10m: 5, wind_direction_10m: 270, snow_depth: 0 }), K = om({ temperature_2m: 1, weather_code: 3, precipitation: 0 }), M = null;
  const J = x => ({ status: x ? 200 : 429, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify(x || { error: true }) });
  await cx.route(/open-meteo/, r => r.fulfill(J(/kma/.test(r.request().url()) ? K : A))); await cx.route(/met\.no/, r => r.fulfill(J(M)));
  const st = () => p.evaluate(() => { const L = WRT.sky(); return { t: document.querySelector('#bsky').textContent, cover: L.cover, pow: L.pow, kind: L.kind, veil: L.L.veil, D: L.L.D }; });
  const go = async () => { await p.goto('http://localhost:8765/workroom/?T=13:00'); await p.waitForFunction(() => window.WRT?.sky?.().L); await p.waitForTimeout(800); };
  await go(); let s = await st(); ok(/1°/.test(s.t) && s.cover > .3 && s.cover < .45, '기상청 기온 + 높은 구름은 얇게', JSON.stringify(s));
  K = om({ temperature_2m: 1, weather_code: 65, precipitation: 8 }); await p.evaluate(() => WRT.loadSky()); await p.waitForTimeout(300); const s1 = await st(); await p.waitForTimeout(6000); const s2 = await st(); await p.waitForTimeout(26000); const s3 = await st();
  ok(s1.veil < s2.veil && s2.veil < s3.veil && s3.kind === 'rain' && s3.pow > .95, '비가 오면 서서히 어두워짐', [s1, s2, s3].map(x => x.veil.toFixed(2)).join(' → '));
  A = K = null; M = met('lightsnow', 90); await p.evaluate(() => WRT.loadSky()); await p.waitForTimeout(2500); s = await st(); ok(/눈/.test(s.t) && s.kind === 'snow', '둘 다 막히면 MET Norway로', s.t);
  M = null; await go(); s = await st(); ok(/5°.*눈/.test(s.t), '모두 막혀도 저장해 둔 시간표로', s.t);
  await p.evaluate(() => { const c = JSON.parse(localStorage['seoks-wr-sky-v1']); c.at -= 7 * 3600e3; localStorage['seoks-wr-sky-v1'] = JSON.stringify(c); }); await go(); s = await st(); ok(!/°|눈/.test(s.t) && s.veil === 0, '6시간 넘게 묵으면 버리고 맑은 하늘', s.t);
  ok(!errs.length, '페이지 오류 0', errs[0]); console.log(bad ? '틀림 ' + bad : '모두 통과'); await b.close(); process.exit(bad ? 1 : 0);
})();
