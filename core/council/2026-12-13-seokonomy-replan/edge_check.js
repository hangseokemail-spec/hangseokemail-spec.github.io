// 석코노미 v2 견본 — 탭 여섯의 본문·상자·표 좌우 끝이 같은지 재고 스크린샷을 찍는다(결정 8).
// node edge_check.js <포트> <글꼴 폴더(pretendard package) 또는 -> <스크린샷 폴더>
const {chromium} = require('playwright'); const fs = require('fs'), path = require('path');
const [port, fontDir, out] = process.argv.slice(2);
const SIZES = {'13인치가로': [1376, 1032], '11인치가로': [1194, 834]};
const TABS = ['week', 'depth', 'calls', 'port', 'next', 'study'];
(async () => {
  const b = await chromium.launch(); let bad = 0;
  for (const [nm, [w, h]] of Object.entries(SIZES)) {
    const pg = await b.newPage({viewport: {width: w, height: h}, deviceScaleFactor: 1});
    if (fontDir && fontDir !== '-') await pg.route(/cdn\.jsdelivr\.net\/gh\/orioncactus\/pretendard.*/, async r => {
      const u = r.request().url(), rel = u.split('/dist/')[1].replace('.min.css', '.css');
      const f = path.join(fontDir, 'dist', rel); if (fs.existsSync(f)) return r.fulfill({path: f}); return r.abort(); });
    await pg.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
    for (const t of TABS) {
      await pg.goto(`http://127.0.0.1:${port}/seokonomy-v2/#${t}`); await pg.waitForTimeout(1800);
      const r = await pg.evaluate(() => { const v = document.querySelector('.view.on'), res = {L: new Set(), R: new Set(), H: document.documentElement.scrollHeight};
        v.querySelectorAll(':scope > *, .sk-box, .sk-contra, .sk-see, .sk-two, table.sk-tbl, details.sk-fold, .sk-fact').forEach(e => { const q = e.getBoundingClientRect(); if (!q.width || e.closest('.sk-two') && e !== e.closest('.sk-two') && !e.matches('.sk-two')) return;
          if (e.parentElement.closest('.sk-box,.sk-two,.sk-contra,.sk-see,details')) return; res.L.add(Math.round(q.left)); res.R.add(Math.round(q.right)); });
        return {L: [...res.L], R: [...res.R], H: res.H}; });
      const ok = r.L.length === 1 && r.R.length === 1; if (!ok) bad++;
      console.log(`${nm} #${t}: 왼쪽 ${r.L.join(',')} · 오른쪽 ${r.R.join(',')} · 높이 ${r.H}px(${(r.H / h).toFixed(1)}화면) ${ok ? '맞음' : '어긋남'}`);
      if (out) await pg.screenshot({path: path.join(out, `${nm}-${t}.png`), fullPage: true});
    }
    await pg.close();
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
