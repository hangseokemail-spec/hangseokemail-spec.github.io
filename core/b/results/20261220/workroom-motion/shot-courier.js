// 배달원 시험: 모두 쉬는 중으로 열고 → 셋에게 바깥 편지(시킨 동료 없음) 새 일 → 북쪽 문 열림·배달원·우편실 들러 받기를 0.6초마다 찍음
// 쓰는 법: (맨 위에서) python3 -m http.server 8765 & → node 이 파일
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../../../../..'), OUT = __dirname;
(async () => {
  const st = JSON.parse(fs.readFileSync(path.join(ROOT, 'core/workroom/state.json'), 'utf8'));
  const ids = Object.keys(st.members);
  ids.forEach(id => { st.members[id] = { state: 'rest', task: '쉬기' }; });
  st.updated = new Date().toISOString(); st.source = '시험';
  let cur = JSON.stringify(st);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/workroom\/state|core\/workroom\/state\.json/, r => r.fulfill({ contentType: 'application/json', body: cur }));
  await p.route(/\/api\//, r => r.fulfill({ contentType: 'application/json', body: '{"ok":true,"user":"t"}' }));
  await p.goto('http://localhost:8765/workroom/?T=12:00', { waitUntil: 'networkidle' });
  await p.waitForTimeout(4000);
  const kinds = ['code', 'research', 'post'];
  ids.slice(0, 3).forEach((id, i) => { st.members[id] = { state: 'work', kind: kinds[i], task: '바깥 편지 일 ' + i, project: '시험' }; });
  st.updated = new Date().toISOString(); cur = JSON.stringify(st);
  await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await p.evaluate(() => document.querySelector('.tile[data-room="post"]')?.dispatchEvent(new MouseEvent('click', { bubbles: true })));
  const log = [];
  for (let i = 0; i < 16; i++) {
    await p.waitForTimeout(600);
    const s = await p.evaluate(() => { const c = document.querySelector('.ch.courier'); const d = document.querySelector('.ndoor'); return { door: d?.classList.contains('open'), cour: c && !c.hidden ? c.style.transform : '숨음' }; });
    log.push(`${(i + 1) * 0.6}s 문 ${s.door ? '열림' : '닫힘'} 배달원 ${s.cour}`);
    if ([1, 3, 5, 9].includes(i)) await p.screenshot({ path: path.join(OUT, `courier-${i}.png`), clip: { x: 288, y: 58, width: 754, height: 900 } });
  }
  fs.writeFileSync(path.join(OUT, 'courier-log.txt'), log.join('\n') + '\n오류 ' + errs.length + ' ' + errs.join(' | ') + '\n');
  console.log(log.join('\n'), '\n오류', errs.length, errs.slice(0, 3).join(' | '));
  await b.close();
})();
