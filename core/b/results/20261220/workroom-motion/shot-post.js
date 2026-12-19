// 우편실 가까이 보기 — 모두 우편(post) 일로 꾸며 우편실 자리 셋을 채움. 쓰는 법: (맨 위에서) python3 -m http.server 8765 & → node 이 파일 [출력.png] [방]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../../../../..'), OUT = process.argv[2] || path.join(__dirname, 'post-now.png'), ROOM = process.argv[3] || 'post';
const KIND = { post: 'post', dev: 'code', research: 'research', meet: 'meet', art: 'art', media: 'media', lead: 'lead', lounge: '', waitroom: '' }[ROOM];
(async () => {
  const st = JSON.parse(fs.readFileSync(path.join(ROOT, 'core/workroom/state.json'), 'utf8'));
  const ids = Object.keys(st.members);
  ids.forEach((id, i) => { st.members[id] = ROOM === 'lounge' ? { state: 'rest', task: '쉬기' } : ROOM === 'waitroom' ? { state: 'wait', task: '답 기다림' } : ROOM === 'meet' ? { state: 'meet', kind: 'meet', task: '시험 회의' } : { state: 'work', kind: KIND, task: '시험 ' + KIND, project: '시험' }; });
  st.updated = new Date().toISOString(); st.source = '시험';
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/workroom\/state|core\/workroom\/state\.json/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(st) }));
  await p.route(/\/api\//, r => r.fulfill({ contentType: 'application/json', body: '{"ok":true,"user":"t"}' }));
  await p.goto('http://localhost:8765/workroom/?T=12:00', { waitUntil: 'networkidle' });
  await p.waitForTimeout(Number(process.env.WAIT || 22000));
  await p.evaluate(id => document.querySelector(`.tile[data-room="${id}"]`)?.dispatchEvent(new MouseEvent('click', { bubbles: true })), ROOM);
  await p.waitForTimeout(2500);
  await p.screenshot({ path: OUT });
  console.log('오류', errs.length, errs.slice(0, 3).join(' | '));
  await b.close();
})();
