// 자리 캡처(12/19 B): 방마다 모든 구성원을 그 방 일로 놓고 처음부터 앉힌 화면(가까이 보기)을 한 장씩 — 의자 위에 떠 있는 자리 찾기.
// 쓰는 법: (저장소 맨 위) npx http-server -p 8765 -s . &  →  node core/b/results/20261220/workroom-walk/seattest.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = path.join(__dirname, 'seats'), ROOT = path.resolve(__dirname, '../../../../..');
fs.mkdirSync(OUT, { recursive: true });
const CASES = { meet: { state: 'meet', kind: 'meet' }, research: { state: 'work', kind: 'research' }, dev: { state: 'work', kind: 'code' }, lounge: { state: 'rest', kind: '' }, waitroom: { state: 'wait', kind: 'code' }, art: { state: 'work', kind: 'art' }, post: { state: 'work', kind: 'post' }, media: { state: 'work', kind: 'media' }, lead: { state: 'work', kind: 'lead' } };
(async () => {
  const base = JSON.parse(fs.readFileSync(path.join(ROOT, 'core/workroom/state.json'), 'utf8'));
  const b = await chromium.launch(); const errs = [];
  for (const [room, st] of Object.entries(CASES)) {
    const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 }); p.on('pageerror', e => errs.push(String(e)));
    const s = JSON.parse(JSON.stringify(base)); const tasks = room === 'media' ? ['피아노 작곡', '영상 편집', '카메라 촬영', '보컬 녹음'] : ['시험'];
    Object.keys(s.members).forEach((id, i) => { s.members[id] = { ...st, task: tasks[i % tasks.length] + ' ' + i, project: '시험', since: new Date().toISOString(), last: new Date().toISOString(), why: st.state === 'wait' ? '시험' : '' }; });
    if (room !== 'lounge') s.members.cb.also = [{ state: st.state, kind: st.kind, task: '분신 ' + room, project: '시험', sid: 'cccc3333', since: new Date().toISOString(), last: new Date().toISOString() }];
    s.updated = new Date().toISOString();
    await p.route(/workroom\/state|core\/workroom\/state\.json/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(s) }));
    await p.goto('http://localhost:8765/workroom/', { waitUntil: 'networkidle' }); await p.waitForTimeout(2500);
    await p.evaluate(id => document.querySelector(`.tile[data-room="${id}"]`)?.dispatchEvent(new MouseEvent('click', { bubbles: true })), room);
    await p.waitForTimeout(1800);
    const box = await p.evaluate(() => { const r = document.querySelector('#mapbox').getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; });
    await p.screenshot({ path: path.join(OUT, `${room}.png`), clip: box });
    await p.close();
  }
  console.log('자리 캡처', Object.keys(CASES).length, '장 · 페이지 오류', errs.length, errs.slice(0, 2).join(' | '));
  await b.close();
})();
