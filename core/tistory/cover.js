// 글 맨 위 그림(목록의 작은 그림도 이것)을 1200×800으로 그린다. 숫자와 막대는 브리프 자료 그대로.
// node core/tistory/cover.js <판.json> <나갈폴더>
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [src, out] = process.argv.slice(2), d = JSON.parse(fs.readFileSync(src, 'utf8'));
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const TONE = { 산업: ['#17392f', '#2c6654', '#e7b660'], 경제: ['#1d2f4a', '#35557f', '#f0c27a'], 보안: ['#2b2540', '#514777', '#9fd8c4'], 바이오: ['#143c44', '#28707a', '#f2b8a0'], 우주: ['#171c33', '#38447a', '#f0d48a'], 로봇: ['#33291f', '#6a553d', '#f3a45c'], 자율주행: ['#1d3340', '#37647c', '#c8e06c'] };
function motif(a, c) {               // 오른쪽 배경은 핵심 숫자의 뜻만 그린다: 비중이면 그만큼 채운 고리, 내렸으면 아래 화살표, 올랐으면 위 화살표
  const { show = '', label = '' } = a.big || {}, n = parseFloat(String(show).replace(/[^\d.\-]/g, ''));
  if (/%/.test(show) && n > 0 && n <= 100 && /비중|점유|몫|비율/.test(label)) { const r = 210, L = 2 * Math.PI * r;
    return `<g transform="translate(930 520) rotate(-90)" fill="none" stroke-width="86"><circle r="${r}" stroke="${c[1]}"/><circle r="${r}" stroke="${c[2]}" stroke-dasharray="${L * n / 100} ${L}"/></g>`; }
  const down = n < 0 || /^[-−]/.test(show) || /하락|내린|감소/.test(label), up = !down && /상승|오른|늘어난|증가/.test(label);
  if (down || up) return `<g transform="translate(985 540)${up ? ' scale(1 -1)' : ''}"><circle r="215" fill="${c[1]}"/><path d="M-38 -120H38V20H112L0 134L-112 20H-38Z" fill="${c[2]}"/></g>`;   // 지어낸 주가선은 그리지 않는다
  return [290, 215, 135].map((r, i) => `<circle cx="1010" cy="560" r="${r}" fill="${[c[1], c[1], c[2]][i]}" opacity="${[.35, .7, .9][i]}"/>`).join('');
}
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 800 } }), st = d.front.kind === 'study' ? d.front.study : null;
  for (const a of st ? [{ ...st, rank: 1 }] : d.front.hot) {
    const c = TONE[a.beat] || TONE.산업, big = a.big || {}, show = big.show || '', size = Math.min(184, Math.floor(900 / Math.max(3, [...show].reduce((n, x) => n + (/[\d.,\-% ]/.test(x) ? .62 : 1), 0))));
    await p.setContent(`<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css"><style>body{margin:0;font-family:Pretendard,"Noto Sans CJK KR","Noto Sans KR",sans-serif;word-break:keep-all}.w{position:relative;width:1200px;height:800px;background:${c[0]};color:#fff;overflow:hidden}svg{position:absolute;inset:0}.t{position:absolute;left:72px;right:72px;top:64px}</style>
<div class="w"><svg viewBox="0 0 1200 800">${motif(a, c)}</svg><div class="t"><div style="font-size:30px;font-weight:700;color:${c[2]}">${esc(a.beat || '공부거리')}</div>
<div style="font-size:66px;font-weight:800;line-height:1.24;margin-top:18px;max-width:1000px;text-wrap:balance">${esc(a.title)}</div></div>
<div style="position:absolute;left:72px;bottom:64px"><div style="font-size:${size}px;font-weight:800;line-height:1;letter-spacing:-.03em;color:${c[2]}">${esc(show)}</div><div style="font-size:36px;font-weight:600;margin-top:22px">${esc(big.label || a.line)}</div></div></div>`);
    await p.evaluate(async () => { await Promise.all([600, 700, 800].map(w => document.fonts.load(w + ' 40px Pretendard', document.body.innerText))); await document.fonts.ready; }).catch(() => {});
    await p.screenshot({ path: path.join(out, `${a.rank}.png`) });
  }
  await b.close();
})();
