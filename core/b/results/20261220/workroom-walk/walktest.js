// 작업실 걷기 시험(12/19 B): 거실에서 쉬다가 → 바깥 일이 들어와 배달부가 편지를 건네고 → 각 방으로 → 분신 생김·사라짐 → 일 끝(상자 들고 나감).
// 0.25초마다 모든 캐릭터·배달부 발끝을 기록해 도면의 막힌 칸(자리 30px 밖)에 선 적이 있는지 센다. 화면은 이 폴더에.
// 쓰는 법: (저장소 맨 위) npx http-server -p 8765 -s . &  →  node core/b/results/20261220/workroom-walk/walktest.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = __dirname, ROOT = path.resolve(__dirname, '../../../../..');
const W = require(path.join(ROOT, 'workroom/walk.js'));
const G = W.build(JSON.parse(fs.readFileSync(path.join(ROOT, 'workroom/walkmap.json'), 'utf8')));
const js = fs.readFileSync(path.join(ROOT, 'workroom/wr.js'), 'utf8');
const ROOMS = eval(js.match(/const ROOMS = (\[\n[\s\S]+?\n\]);/)[1]);
const SEATS = ROOMS.flatMap(r => r.seats.map(s => [s[0], s[1]]));
const KINDS = ['code', 'research', 'meet', 'art', 'post', 'lead', 'media'];
(async () => {
  const base = JSON.parse(fs.readFileSync(path.join(ROOT, 'core/workroom/state.json'), 'utf8'));
  const ids = Object.keys(base.members);
  const mk = f => { const st = JSON.parse(JSON.stringify(base)); ids.forEach((id, i) => { st.members[id] = f(id, i); }); st.updated = new Date().toISOString(); st.source = '시험'; return st; };
  const rest = mk(() => ({ state: 'rest', kind: '', task: '쉬기', project: '시험' }));
  const work = mk((id, i) => { const k = KINDS[i % KINDS.length]; const m = { state: 'work', kind: k, task: '시험 ' + k + ' ' + i, project: '시험', asker: '텔레그램', since: new Date().toISOString(), last: new Date().toISOString() }; if (id === 'cb') m.also = [{ state: 'work', kind: 'code', task: '분신 일 1', project: '시험', sid: 'aaaa1111', since: m.since, last: m.last }, { state: 'work', kind: 'research', task: '분신 일 2', project: '시험', sid: 'bbbb2222', since: m.since, last: m.last }]; return m; });
  const done = mk(() => ({ state: 'rest', kind: '', task: '쉬기', project: '시험' }));
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  let cur = rest;
  await p.route(/workroom\/state|core\/workroom\/state\.json/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(cur) }));
  await p.goto('http://localhost:8765/workroom/', { waitUntil: 'networkidle' });
  const bad = {}; let samples = 0; const trace = {};
  const snap = async () => {
    const pos = await p.evaluate(() => [...document.querySelectorAll('#map .ch')].filter(e => !e.hidden && !e.classList.contains('bye')).map(e => { const m = e.style.transform.match(/translate\(([-\d.]+)px,\s*([-\d.]+)px\)/); return m && [e.classList.contains('courier') ? '배달부' : (e.querySelector('.tag')?.textContent || '?'), +m[1] + 22, +m[2] + 44, e.classList.contains('seat')]; }).filter(Boolean));
    for (const [n, x, y, seat] of pos) {
      samples++; (trace[n] = trace[n] || []).push([Math.round(x), Math.round(y)]);
      if (![[0, 0], [3, 0], [-3, 0], [0, 3], [0, -3]].some(([a, c]) => W.free(G, [x + a, y + c])) && !seat && !SEATS.some(([a, c]) => Math.hypot(a - x, c - y) < 30)) (bad[n] = bad[n] || []).push([Math.round(x), Math.round(y)]);
    }
  };
  const run = async (sec, shotAt, name) => { for (let i = 0; i < sec * 4; i++) { await snap(); if (shotAt && i === shotAt * 4) await p.screenshot({ path: path.join(OUT, name) }); await p.waitForTimeout(250); } };
  await run(4);
  cur = work; await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await run(40, 6, 'shot-courier.png');
  await p.screenshot({ path: path.join(OUT, 'shot-work.png') });
  // 분신 일 하나 끝 → 본체 곁으로 걸어가 합쳐짐
  cur = JSON.parse(JSON.stringify(work)); cur.members.cb.also = cur.members.cb.also.slice(0, 1); await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await run(14, 3, 'shot-clone-merge.png');
  cur = done; await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await run(40, 8, 'shot-done-box.png');
  await p.screenshot({ path: path.join(OUT, 'shot-rest.png') });
  fs.writeFileSync(path.join(OUT, 'walk-trace.json'), JSON.stringify(trace));
  const nb = Object.values(bad).reduce((a, v) => a + v.length, 0);
  console.log(`자취 ${Object.keys(trace).length}명 · 표본 ${samples} · 막힌 칸(빈 칸에서 3px 넘게)에 선 표본 ${nb} · 배달부 표본 ${(trace['배달부'] || []).length} · 페이지 오류 ${errs.length} ${errs.slice(0, 3).join(' | ')}`);
  for (const [n, v] of Object.entries(bad)) console.log('  ', n, v.length, JSON.stringify(v.slice(0, 6)));
  await b.close();
})();
