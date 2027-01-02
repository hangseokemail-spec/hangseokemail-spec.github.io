// 글 맨 위 첫 그림(목록과 공유 그림도 이것) 1200×630. 제목이 묻는 것에 답하는 그림만 그린다. 색 네모에 숫자만 두지 않는다.
// node core/tistory/cover.js <viz.json> <나갈폴더>   그날 설계의 cover를 읽는다
//   {kind:"ruler", title, sub, from, to, items:[{x, at, t, on}], foot}   긴 기간 위의 날짜들
//   {kind:"updown", rows:[{label, v, show, on}], foot}                   0을 가운데 둔 등락 막대(2~4개)
//   {kind:"file", path, alt, caption}                                    사진이나 움직이는 그림. 그대로 쓰므로 여기서는 그리지 않는다
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [src, out] = process.argv.slice(2), plan = JSON.parse(fs.readFileSync(src, 'utf8'));
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const INK = '#17202a', SUB = '#55606b', UP = '#c8402f', DOWN = '#2456a8';
const box = (css, s = '') => `<div class="a" style="${css}">${s}</div>`;
const DRAW = {
  ruler(c) {
    const x = v => 90 + (v - c.from) * 1020 / (c.to - c.from);
    return box('left:80px;top:58px;font-size:60px;font-weight:800;letter-spacing:-.03em', esc(c.title)) + box(`left:82px;top:146px;font-size:34px;color:${SUB}`, esc(c.sub)) +
      box('left:90px;width:1020px;top:392px;height:10px;background:#d8d3c6') +
      c.items.map((d, i) => { const low = i % 2, col = d.on ? UP : INK; return box(`left:${x(d.x) - 4}px;top:${low ? 402 : 300}px;width:8px;height:${low ? 92 : 102}px;background:${col}`) +
        box(`left:${x(d.x) + 18}px;top:${low ? 430 : 290}px;font-size:${d.on ? 44 : 36}px;font-weight:800;color:${col}`, `${esc(d.at)}<div style="font-size:32px;font-weight:600;color:${INK}">${esc(d.t)}</div>`); }).join('') +
      box(`left:90px;top:548px;font-size:32px;color:${SUB}`, esc(c.foot));
  },
  updown(c) {
    const up = Math.max(0, ...c.rows.map(r => r.v)), dn = Math.max(0, ...c.rows.map(r => -r.v)), k = Math.min(230 / (up || 1e-9), 200 / (dn || 1e-9), 400 / (up + dn)), Z = Math.round(90 + up * k + (dn ? 0 : 60)), step = 1040 / c.rows.length;
    return box(`left:80px;right:80px;top:${Z}px;height:4px;background:${INK}`) + c.rows.map((r, i) => {
      const l = 90 + i * step, u = r.v >= 0, h = Math.abs(r.v) * k, col = u ? UP : DOWN, n = r.on ? 84 : 44;
      return box(`left:${l}px;width:220px;height:${h}px;background:${col};${u ? `bottom:${630 - Z}px` : `top:${Z + 4}px`}`) +
        box(`left:${l}px;font-size:${n}px;line-height:1.15;font-weight:800;color:${col};${u ? `bottom:${630 - Z + h + 8}px` : `top:${Z + h + 14}px`}`, (u ? '▲ ' : '▼ ') + esc(r.show)) +
        box(`left:${l}px;font-size:34px;font-weight:700;${u ? `top:${Z + 16}px` : `top:${Z - 56}px`}`, esc(r.label)); }).join('') + box(`right:80px;top:560px;font-size:30px;color:${SUB}`, esc(c.foot));
  },
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 630 } });
  for (const [rank, a] of Object.entries(plan)) {
    if (!DRAW[a.cover?.kind]) continue;
    await p.setContent(`<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css"><style>*{margin:0;box-sizing:border-box}body{width:1200px;height:630px;background:#fff;font-family:Pretendard,'Noto Sans CJK KR';color:${INK};overflow:hidden;position:relative;font-variant-numeric:tabular-nums}.a{position:absolute;white-space:nowrap}</style>${DRAW[a.cover.kind](a.cover)}`);
    await p.evaluate(async () => { await Promise.all([400, 600, 700, 800].map(w => document.fonts.load(w + ' 40px Pretendard', document.body.innerText))); await document.fonts.ready; }).catch(() => {});
    const over = await p.evaluate(() => [...document.querySelectorAll('.a')].filter(e => { const r = e.getBoundingClientRect(); return r.right > 1180 || r.bottom > 625 || r.top < 5; }).map(e => e.textContent));
    if (over.length) console.log(`${rank}번 첫 그림 가장자리에 닿음:`, over.join(' | '));
    await p.screenshot({ path: path.join(out, `${rank}.png`) });
  }
  await b.close();
})();
