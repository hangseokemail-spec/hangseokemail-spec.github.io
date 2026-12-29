// 글 맨 위 그림(목록의 작은 그림도 이것)을 1200×630으로 그린다. 숫자는 브리프 자료 그대로.
// node core/tistory/cover.js <판.json> <나갈폴더> [viz.json]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [src, out, viz] = process.argv.slice(2), plan = viz ? JSON.parse(fs.readFileSync(viz, 'utf8')) : {}, d = JSON.parse(fs.readFileSync(src, 'utf8'));
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const TONE = { 산업: '#17392f', 경제: '#1d2f4a', 보안: '#2b2540', 바이오: '#143c44', 우주: '#171c33', 로봇: '#4a3018', 자율주행: '#1d3340' };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 630 } }), st = d.front.kind === 'study' ? d.front.study : null;
  for (const a of st ? [{ ...st, rank: 1 }] : d.front.hot) {
    const bg = TONE[a.beat] || TONE.산업, big = plan[a.rank]?.cover || a.big || {}, show = big.show || a.title, len = [...show].reduce((n, x) => n + (/[\d.,\-% ]/.test(x) ? .6 : .95), 0), size = Math.min(400, Math.floor(1040 / len));
    // 숫자 하나만 크게. 제목은 글 목록과 글 머리에 이미 있으니 되풀이하지 않고, 뜻 없는 도형도 그리지 않는다
    await p.setContent(`<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css"><style>body{margin:0;font-family:Pretendard,"Noto Sans CJK KR",sans-serif;word-break:keep-all}</style>
<div style="width:1200px;height:630px;box-sizing:border-box;padding:72px 80px;background:${bg};color:#f7f4ec;display:flex;flex-direction:column;justify-content:space-between"><div style="font-size:${size}px;font-weight:800;line-height:.95;letter-spacing:-.04em">${esc(show)}</div><div style="font-size:50px;font-weight:600;line-height:1.3">${esc(big.label || a.line || '')}</div></div>`);
    await p.evaluate(async () => { await Promise.all([600, 700, 800].map(w => document.fonts.load(w + ' 40px Pretendard', document.body.innerText))); await document.fonts.ready; }).catch(() => {});
    await p.screenshot({ path: path.join(out, `${a.rank}.png`) });
  }
  await b.close();
})();
