// 시험 화면(v38): 회의실·리서치실·개발실 가까이 보기(1366×1024) + 걷는 자취(1초마다 위치 기록 → walk-trace.json).
// 상태는 시험용으로 꾸밈 — 일 종류를 코드·조사·회의·그림·방송·나누기로 돌려 왼쪽·오른쪽 방 길을 모두 걷게 함.
// 쓰는 법: (저장소 맨 위에서) npx http-server -p 8765 -s . &  →  node core/b/results/20261219/workroom-side/shots.js
//          → python3 core/b/results/20261219/workroom-side/trace.py (자취 그림 walk-trace.png)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = __dirname, ROOT = path.resolve(__dirname, '../../../../..');
const KINDS = ['code', 'research', 'meet', 'art', 'broadcast', 'lead'];
(async () => {
  const st = JSON.parse(fs.readFileSync(path.join(ROOT, 'core/workroom/state.json'), 'utf8'));
  const ids = Object.keys(st.members);
  ids.forEach((id, i) => { const k = KINDS[i % KINDS.length]; st.members[id] = k === 'meet' ? { state: 'meet', kind: 'meet', task: '시험 회의', project: '시험' } : { state: 'work', kind: k, task: '시험 ' + k, project: '시험' }; });
  st.updated = new Date().toISOString(); st.source = '시험';
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  // 처음엔 모두 쉬는 중(거실)으로 열고 → 3초 뒤 일 상태로 바꿔 다시 읽게(visibilitychange) — 거실에서 각 방으로 걸어가는 길을 기록
  const rest = JSON.parse(JSON.stringify(st)); ids.forEach(id => { rest.members[id] = { state: 'rest', kind: '', task: '시험 쉬기', project: '시험' }; });
  let cur = rest;
  await p.route(/workroom\/state|core\/workroom\/state\.json/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(cur) }));
  await p.goto('http://localhost:8765/workroom/', { waitUntil: 'networkidle' });
  await p.waitForTimeout(3000); cur = st;
  await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  const trace = {};
  for (let s = 0; s < 40; s++) {   // 걸어 들어가 앉을 때까지 1초마다 발끝 좌표(지도 좌표 = translate + SZ/2, + SZ)
    const pos = await p.evaluate(() => [...document.querySelectorAll('#map .ch')].filter(e => !e.hidden).map(e => { const m = e.style.transform.match(/translate\(([-\d.]+)px,\s*([-\d.]+)px\)/); return m && [e.querySelector('.tag')?.textContent || '?', +m[1] + 22, +m[2] + 44]; }).filter(Boolean));
    for (const [n, x, y] of pos) (trace[n] = trace[n] || []).push([Math.round(x), Math.round(y)]);
    await p.waitForTimeout(1000);
  }
  fs.writeFileSync(path.join(OUT, 'walk-trace.json'), JSON.stringify(trace));
  for (const id of ['meet', 'research', 'dev']) {
    await p.evaluate(id => document.querySelector(`.tile[data-room="${id}"]`).dispatchEvent(new MouseEvent('click', { bubbles: true })), id);
    await p.waitForTimeout(2500);
    await p.screenshot({ path: path.join(OUT, `zoom-${id}.png`) });
    await p.evaluate(() => document.querySelector('#zoomx')?.click()); await p.waitForTimeout(800);
  }
  console.log('자취', Object.keys(trace).length, '명 · 페이지 오류', errs.length, errs.slice(0, 3).join(' | '));
  await b.close();
})();
