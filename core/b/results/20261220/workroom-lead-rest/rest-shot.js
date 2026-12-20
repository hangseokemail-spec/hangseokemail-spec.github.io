/* 쉬는 대장(ca) 자리 확인 — 저장소 맨 위에서 python3 -m http.server 8765 → node core/b/results/20261220/workroom-lead-rest/rest-shot.js
   ca를 rest·deliver·sleep·wait·work(lead)로 바꿔 가며 갈 방(dest.room)과 실제 앉은 방을 찍는다. 사진은 shots/ */
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, 'shots'); fs.mkdirSync(OUT, { recursive: true });
const BASE = process.env.BASE || 'http://localhost:8765';
const CASES = [['rest', 'rest'], ['sleep', 'rest'], ['deliver', 'deliver'], ['wait', 'code'], ['work', 'lead']];
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), errs = [];
  p.on('pageerror', e => errs.push(String(e.stack || e)));
  let cur = CASES[0];
  const STATE = () => { const t = new Date(Date.now() - 60000).toISOString(); return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [],
    members: { ca: { state: cur[0], kind: cur[1], task: cur[0] === 'work' ? '혼자 고르기' : '쉬는 중', since: t, last: t, project: '시험' },
      cb: { state: 'work', kind: 'code', task: '화면 고치기', since: t, last: t, project: '시험' }, dot: { state: 'rest', kind: 'rest', task: '쉬는 중', since: t, last: t } } }; };
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) }));
  await p.route(/open-meteo/, r => r.abort()); await p.route(/^https:\/\/cdn\.jsdelivr/, r => r.abort());
  const res = [];
  for (const c of CASES) { cur = c;
    await p.goto(BASE + '/workroom/?T=2026-12-20T15:30&wx=clear'); await p.waitForFunction(() => window.WRT && WRT.chars && Object.values(WRT.chars).some(c => c.m.id === 'ca'));
    await p.waitForTimeout(9000);
    const r = await p.evaluate(() => { const c = Object.values(WRT.chars).find(c => c.m.id === 'ca' && !c.m.clone); const f = WRT.toF(c.x, c.y);
      return { dest: c.dest && c.dest.room, zone: WRT.HE.zoneAt(...f), walking: c.path.length }; });
    res.push([c[0] + (c[1] === 'lead' ? '(lead)' : ''), r]);
    await p.screenshot({ path: path.join(OUT, 'ca-' + c[0] + '.jpg'), type: 'jpeg', quality: 82 }); }
  for (const r of res) console.log(r[0], JSON.stringify(r[1]));
  console.log('페이지 오류', errs.length, errs.slice(0, 3).join('\n')); await b.close();
})();
