// 시험 화면: 쉬는 동료 → 맡길 만한 일 칸(1366×1024 아이패드 가로). 상태는 build_state가 지은 것(idle 포함)을 그대로 씀.
// 쓰는 법: (저장소 맨 위에서) python3 core/workroom/build_state.py --out /tmp/st.json --ok-same --detail
//          npx http-server -p 8765 -s . &   →   ST=/tmp/st.json node core/b/results/20261220/workroom-idle/shot.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const st = JSON.parse(fs.readFileSync(process.env.ST, 'utf8'));
  st.updated = new Date().toISOString();
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1366, height: 1024 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/workroom\/state|core\/workroom\/state\.json/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(st) }));
  await p.goto('http://localhost:8765/workroom/', { waitUntil: 'networkidle' });
  await p.waitForTimeout(2500);
  const info = await p.evaluate(() => { const e = document.querySelector('#idle'); return { hidden: e?.hidden, rows: [...(e?.querySelectorAll('.ir') || [])].map(x => x.textContent), h: e?.getBoundingClientRect().height, over: document.documentElement.scrollWidth > innerWidth }; });
  await p.click('#idle .ir').catch(() => {});
  await p.waitForTimeout(300);
  const open = await p.evaluate(() => document.querySelector('#idle .ir.open small')?.textContent || '');
  await p.screenshot({ path: path.join(__dirname, '화면-쉬는동료.png') });
  console.log(JSON.stringify({ ...info, open, errs }, null, 1));
  await b.close();
})();
