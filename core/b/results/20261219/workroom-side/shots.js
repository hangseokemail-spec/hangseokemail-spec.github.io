// 시험 화면: 회의실·리서치실 가까이 보기(1366×1024). 상태는 시험용으로 꾸며 회의·조사 자리를 채움.
// 쓰는 법: (저장소 맨 위에서) npx http-server -p 8765 -s . &  →  node core/b/results/20261219/workroom-side/shots.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = __dirname, ROOT = path.resolve(__dirname, '../../../../..');
(async () => {
  const st = JSON.parse(fs.readFileSync(path.join(ROOT, 'core/workroom/state.json'), 'utf8'));
  const ids = Object.keys(st.members);
  ids.forEach((id, i) => { st.members[id] = i % 2 ? { state: 'meet', kind: 'meet', task: '시험 회의', project: '시험' } : { state: 'work', kind: 'research', task: '시험 조사', project: '시험' }; });
  st.updated = new Date().toISOString(); st.source = '시험';
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/workroom\/state|core\/workroom\/state\.json/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(st) }));
  await p.goto('http://localhost:8765/workroom/', { waitUntil: 'networkidle' });
  await p.waitForTimeout(30000);   // 걸어 들어가 앉을 때까지
  for (const id of ['meet', 'research']) {
    await p.evaluate(id => document.querySelector(`.tile[data-room="${id}"]`).dispatchEvent(new MouseEvent('click', { bubbles: true })), id);
    await p.waitForTimeout(2500);
    await p.screenshot({ path: path.join(OUT, `zoom-${id}.png`) });
    const n = await p.evaluate(() => [...document.querySelectorAll('.ch.seat')].map(e => getComputedStyle(e.querySelector('.sp')).backgroundImage.match(/ch\/([^"]+)\.webp/)?.[1]).join(' '));
    console.log(id, '앉은 캐릭터 아틀라스:', n);
    await p.evaluate(() => document.querySelector('#zoomx')?.click()); await p.waitForTimeout(800);
  }
  console.log('페이지 오류', errs.length, errs.slice(0, 3).join(' | '));
  await b.close();
})();
