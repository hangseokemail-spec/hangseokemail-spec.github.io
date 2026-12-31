#!/usr/bin/env node
/* 줄 끝 글자가 칸이나 화면 밖으로 나가는지 글자마다 잰다. 12/31 디자인팀이 기사 오른쪽 단에서 14px 잘림을 찾았는데 화면 검사는 통과로 나왔다.
   node core/daily/edges.js <preview.py가 만든 폴더>   0이면 끝 상태 0 */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), dir = path.resolve(process.argv[2]);
const TY = { '.css': 'text/css', '.js': 'text/javascript', '.html': 'text/html; charset=utf-8' };
const srv = http.createServer((q, r) => { const p = path.join(dir, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!p.startsWith(dir + path.sep) || !fs.existsSync(p)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', TY[path.extname(p)] || 'application/octet-stream'); r.end(fs.readFileSync(p)); });
srv.listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch(), bad = [];
  await Promise.all([[1376, 948], [1376, 1032], [1690, 1000], [1366, 1024], [1180, 820], [834, 1110], [1690, 850], [1440, 900], [390, 740], [320, 568]].map(async ([w, h]) => {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    for (const t of ['front', 'a1', 'a2', 'a3', 'ind', 'res', 'r1', 'r2', 'flow']) {
      await p.goto('about:blank'); await p.goto(`http://127.0.0.1:${srv.address().port}/#${t}`); await p.waitForTimeout(1500);
      bad.push(...(await p.evaluate(() => { const o = [], W = document.createTreeWalker(document.querySelector('#page'), 4), g = document.createRange(); let n;
        while ((n = W.nextNode())) { if (!n.data.trim()) continue; g.selectNodeContents(n); const box = n.parentElement.closest('.text,.card,.lead,.l,.sum>*,.rows>div,.hop>a'); if (!box) continue; const lim = Math.min(innerWidth, box.getBoundingClientRect().right, (box.closest('.text') || box).getBoundingClientRect().right) + Math.max(0, parseFloat(getComputedStyle(n.parentElement).letterSpacing) || 0); // 벌린 글자 사이는 마지막 글자 뒤에도 붙지만 보이지 않는다
          for (const r of g.getClientRects()) if (r.right > lim + 1) { o.push(`${Math.round(r.right - lim)}px 넘침: ${n.data.trim().slice(0, 30)}`); break; } } return o; })).map(x => `${w}×${h} ${t} ${x}`));
    }
  }));
  await b.close(); srv.close(); const u = [...new Set(bad)]; console.log(u.length ? u.join('\n') : '줄 끝 넘침 0'); process.exit(bad.length ? 1 : 0);
});
