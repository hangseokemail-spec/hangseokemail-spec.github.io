/* 「과거 사례」 한 장. 실적 레이더(주가 함께)와 기업 TOP100(공식 자료만)이 이 파일 하나로 그린다. 자료는 /radar/past.json(만드는 곳 core/radar/past/build.py)
   PAST.load() → 자료 / PAST.html(회사, {px:true}) → 글자. 글자색은 부르는 화면의 --ink, --muted, --rule을 따라간다
   1/1 디자인팀: 선은 1년 뒤에서 끊고 표와 같은 숫자를 붙인다. 과거는 회색, 결과가 달랐던 때만 주황 점선. 빨강과 파랑은 주가 칸에만. 네 칸 격자 하나에 모두 맞춘다 */
(() => {
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;'}[c]));
const CSS = `.pa{--k:var(--ink,#14213a);--m:var(--muted,#566176);--l:var(--rule,#e0e6ef);--y:light-dark(#71839a,#8fa0b5);--yt:light-dark(#3d4c5c,#c3cdd9);--n:light-dark(#b4530a,#f0a35a);--pu:light-dark(#c92a3a,#ff7b7b);--pd:light-dark(#1f5fbf,#74a9ff);container-type:inline-size;color:var(--k);font-variant-numeric:tabular-nums}
.pa *{box-sizing:border-box;min-width:0;word-break:keep-all!important;text-align:left!important}.pa h3,.pa h4,.pa p{margin:0}.pa button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
.pa a{color:inherit;text-decoration:underline;text-underline-offset:4px;text-decoration-color:var(--m);display:inline-block;padding:12px 6px;margin:-12px -6px;white-space:nowrap}
.pa-i{display:grid;gap:20px 28px;grid-template-columns:minmax(0,1fr)}
.pa-t h3{font-size:25px;line-height:1.3;font-weight:800;letter-spacing:-.02em;text-wrap:balance}.pa-t p{font-size:17px;line-height:1.5;padding-top:6px;text-wrap:pretty}
.pa-c{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 16px;align-items:center}.pa-c b{font-size:40px;line-height:1;font-weight:800;letter-spacing:-.03em;white-space:nowrap}.pa-c b small{font-size:20px;font-weight:600;color:var(--m);letter-spacing:0}.pa-c p{font-size:16px;line-height:1.5;text-wrap:pretty}
.pa h4{font-size:16px;line-height:1.4;font-weight:700}.pa h4 small{display:block;font-size:14px;font-weight:400;color:var(--m)}
.pa-g svg{display:block;width:100%;height:auto;margin-top:6px}.pa-g text{font-size:14px;fill:var(--m)}.pa-g .e{font-weight:700;fill:var(--yt)}.pa-g .e.n{fill:var(--n)}.pa-g .e.w{fill:var(--k);font-size:15px;font-weight:800}
.pa-g g{transition:opacity .15s}.pa-g .s g[data-i]{opacity:.22}.pa-g .s g.on{opacity:1}.pa-g g.on path{stroke-width:4}
.pa-b{display:flex;flex-direction:column}.pa-r{display:grid;gap:0 14px;grid-template-columns:112px 76px 104px minmax(0,1fr);align-items:center;border-bottom:1px solid var(--l);padding:8px 0;font-size:15.5px;line-height:1.45;cursor:pointer;flex:1 1 auto}.pa-x .pa-r{grid-template-columns:92px 68px 96px minmax(0,1fr) 104px}
.pa-r.h{font-size:14px;color:var(--m);border-bottom-color:var(--k);padding:0 0 7px;align-items:end;line-height:1.35;cursor:default;flex:none}
.pa-r.on{background:var(--hl,#f1f4f9)}.pa-r button{min-height:44px;font-weight:700}.pa-r b{display:block;margin:0;font-weight:700;font-size:17px;line-height:1.3;white-space:nowrap}.pa-r i{display:none;font-style:normal;font-size:14px;color:var(--m)}.pa-r small{display:block;margin:0;font-size:14px;line-height:1.35;color:var(--m)}.pa-r .v small{font-weight:700;color:var(--yt)}.pa-r.n .v small{color:var(--n)}.pa-r .s .u{color:var(--pu)}.pa-r .s .d{color:var(--pd)}
.pa .pa-m{min-height:44px;font-weight:600;text-decoration:underline;text-underline-offset:4px;align-self:start}.pa .hid{display:none}
.pa-d{display:grid;grid-template-columns:minmax(0,1fr);gap:14px 28px;border-top:1px solid var(--k);padding-top:12px}.pa-d p{font-size:15.5px;line-height:1.5;text-wrap:pretty}.pa-d h4 span{font-weight:400;color:var(--m);margin-right:8px}
.pa-f{font-size:14px;line-height:1.5;color:var(--m)}
@container (min-width:820px){.pa-i,.pa-d{grid-template-columns:repeat(4,minmax(0,1fr))}.pa-i{gap:16px 28px}.pa-h,.pa-g{grid-column:1/3}.pa-c,.pa-b{grid-column:3/5}.pa-t{display:contents}.pa-d,.pa-f{grid-column:1/-1}}
@container (min-width:820px) and (max-width:1080px){.pa-r,.pa-x .pa-r{gap:0 10px;grid-template-columns:112px 52px 84px minmax(0,1fr);font-size:15px}.pa-x .pa-r{grid-template-columns:92px 52px 84px minmax(0,1fr) 80px}}
@container (min-width:820px) and (max-width:960px){.pa-r{gap:0 8px;grid-template-columns:92px 50px 82px minmax(0,1fr)}}
@media (min-width:901px) and (max-height:820px){.pa-i{gap:10px 28px}.pa-t h3{font-size:22px}.pa-t p{font-size:15.5px;line-height:1.45;padding-top:2px}.pa-c b{font-size:34px}.pa-r,.pa-d p{font-size:15px;line-height:1.4}.pa-r{padding:3px 0}.pa-d{padding-top:7px}.pa-g svg{margin-top:0}.pa-f{line-height:1.4}}
@container (max-width:600px){.pa-t h3{font-size:22px}.pa-c{margin-top:14px}.pa-r,.pa-x .pa-r{grid-template-columns:minmax(0,1fr) minmax(0,1.5fr);gap:4px 14px;padding:8px 0 12px}.pa-r.h{display:none}.pa-b{border-top:1px solid var(--k)}.pa-r>:first-child{grid-column:1/-1}.pa-r .v i,.pa-r .v b,.pa-r .v small{display:inline}.pa-r .v small{margin-left:6px}.pa-r .w,.pa-r .s{grid-column:1/-1}.pa-r .s b,.pa-r .s small{display:inline;margin-right:6px}.pa-r .s::before{content:"발표 뒤 반년 주가 ";color:var(--m)}}`;
const ym = e => { const [y, m, d] = e.split('-').map(Number), k = d < 8 ? m - 1 : m; return k ? [y, k] : [y - 1, 12]; };      // 11월 1일에 끝난 분기는 10월까지의 석 달
const ko = e => ym(e).join('년 ') + '월', sg = (v, u) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + u;
const KEY = {g:['매출 증가율', '1년 전 같은 분기와 견준 값', v => sg(Math.round(v), '%'), '증가율'], om:['영업이익률', '매출에서 영업이익이 차지하는 몫', v => Math.round(v) + '%', '이익률'], og:['영업이익 증가율', '1년 전 같은 분기와 견준 값', v => sg(Math.round(v), '%'), '증가율']};
// 표에 적는 「실제로 일어난 일」. 뜻은 cases.py RULES와 같다 [그대로 된 때, 달랐던 때]
const OUT = {faster:['두 자릿수로 늚', '꺾임'], slower:['더 느려짐', '되살아남'], stock:['느려짐', '더 빨라짐'], peak:['낮아짐', '높아짐'], thin:['다시 늘어남', '늘지 못함'], drop:['계속 줄어듦', '다시 늘어남'], again:['계속 늘어남', '다시 줄어듦'], build:['낮아짐', '높아짐']};
const CNT = ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열'], cn = n => CNT[n] || n;
const SHOW = 5;      // 표와 그래프에는 최근 다섯 번까지 먼저 보인다. 횟수는 언제나 모두 센다
const some = (k, n) => k && k < n ? `${cn(n)} 번 가운데 ${cn(k)} 번은` : `${cn(n)} 번 모두`;
function chart(x) {
  const nar = innerWidth < 561, mid = !nar && innerWidth < 1200, W = nar ? 362 : mid ? 520 : 640, H = mid ? (innerHeight > innerWidth ? 400 : 268) : innerHeight < 820 ? 250 : nar ? 260 : innerHeight < 960 ? 290 : 330, L = 44, R = nar ? 142 : 144, T = 30, B = 28, f = KEY[x.key][2], cut = p => p.slice(0, 9), now = cut(x.path), all = [now, ...x.cases.map(c => cut(c.path))].flat().filter(v => v != null), lo = Math.min(...all, x.key === 'om' ? Infinity : 0), hi = Math.max(...all);
  const st = [5, 10, 20, 25, 50, 100, 200, 500].find(s => (hi - lo) / s <= 5) || 1000, a = Math.floor(lo / st) * st, z = Math.ceil(hi / st) * st, X = i => L + i * (W - L - R) / 8, Y = v => T + (z - v) / (z - a || 1) * (H - T - B);
  const line = p => { let d = '', pen = false; p.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1); pen = true; }); return d; };
  let s = ''; for (let v = a; v <= z; v += st) s += `<line x1="${L}" x2="${X(8)}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(${v === 0 ? '--y' : '--l'})"/><text x="${L - 8}" y="${Y(v) + 5}" text-anchor="end">${v < 0 ? '−' : ''}${Math.abs(v)}%</text>`;
  s += [4, 8].map(i => `<line x1="${X(i)}" x2="${X(i)}" y1="${T - 8}" y2="${H - B}" stroke="var(--m)" stroke-dasharray="3 4"/>`).join('') + [[0, '1년 전'], [4, '비슷했던 분기'], [8, '1년 뒤']].map(([i, t]) => `<text x="${X(i)}" y="${H - 7}" text-anchor="middle">${t}</text>`).join('');
  const E = x.cases.map((c, i) => ({c, i, v:c.then[x.key], y:Y(c.then[x.key]) + 5})).sort((p, q) => p.y - q.y); E.forEach((e, i) => { if (i && e.y < E[i - 1].y + 17) e.y = E[i - 1].y + 17; }); const over = E.length ? E[E.length - 1].y - (H - B) : 0; if (over > 0) { E[E.length - 1].y -= over; for (let i = E.length - 2; i >= 0; i--) E[i].y = Math.min(E[i].y, E[i + 1].y - 17); }
  E.slice().sort((p, q) => p.c.same - q.c.same).reverse().forEach(({c, i, v, y}) => { const k = c.same ? 'var(--y)' : 'var(--n)'; s += `<g data-i="${i}" ${i < x.cases.length - SHOW ? 'class="hid"' : ''}><path d="${line(cut(c.path))}" fill="none" stroke="${k}" stroke-width="2.2" stroke-linejoin="round" ${c.same ? '' : 'stroke-dasharray="7 5"'}/><circle cx="${X(8)}" cy="${Y(v)}" r="4.5" fill="${k}"/><text class="e ${c.same ? '' : 'n'}" x="${X(8) + 10}" y="${y}">${ko(c.end)} ${f(v)}</text></g>`; });
  const li = now.reduce((m, v, i) => v == null ? m : i, 4);
  s += `<path d="${line(now)}" fill="none" stroke="var(--k)" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${X(li)}" cy="${Y(now[li])}" r="7" fill="var(--k)"/><text class="e w" x="${X(li)}" y="15" text-anchor="middle">지금 ${f(x.now[x.key] ?? now[li])}</text>`;
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${KEY[x.key][0]}, 지금과 비슷했던 때 ${x.cases.length}번을 겹친 선">${s}</svg>`;
}
function html(x, o = {}) {
  if (!document.getElementById('pa-css')) document.head.insertAdjacentHTML('beforeend', `<style id="pa-css">${CSS}</style>`);
  const [nm, sub, f, sh] = KEY[x.key], P = x.cases.filter(c => c.px), px = o.px && P.length, lag = P.filter(c => c.px[1] < 0).length, [bs, bn] = x.px_base || [0, 0], lk = u => u ? ` <a href="${esc(u)}" target="_blank" rel="noopener">보고서</a>` : '', out = c => OUT[x.rule][c.same ? 0 : 1], dif = x.cases.find(c => !c.same);
  const pt = !px ? '' : ` ${lag * 2 > P.length && !/다만/.test(x.so) ? '다만 ' : ''}발표 뒤 반년 동안 주가는 ${lag ? some(lag, P.length) : cn(P.length) + ' 번 모두'} ${esc(x.etf).replace(/(\S+)$/, `<span style="white-space:nowrap">$1${lag ? '에' : '를'}</span>`)} ${lag ? '뒤처졌다' : '앞섰다'}.`;
  return `<div class="pa" data-textfit="off"><div class="pa-i${px ? ' pa-x' : ''}">
<div class="pa-t"><div class="pa-h"><h3>${esc(x.head)}</h3><p>${esc(x.so)}${pt}</p></div><div class="pa-c"><b>${x.same}<small>/${x.of}번</small></b><p>${esc(x.what)}. 전에 그랬던 ${some(x.same, x.of)} ${esc(x.same ? x.yes : x.no)}.</p></div></div>
<div class="pa-g"><h4>비슷했던 때의 ${nm}<small>${sub}. 굵은 선은 지금${dif ? `, 점선은 1년 뒤 ${out(dif)}` : ''}. 사례를 누르면 그 선만 진해진다</small></h4>${chart(x)}</div>
<div class="pa-b"><div class="pa-r h"><span>비슷했던 때</span><span>그때<br>${sh}</span><span>1년 뒤<br>${sh}</span><span>그렇게 된 이유</span>${px ? '<span>발표 뒤<br>반년 주가</span>' : ''}</div>${x.cases.map((c, i) => `<div class="pa-r ${c.same ? 'y' : 'n'}${i < x.cases.length - SHOW ? ' hid' : ''}" data-par="${i}"><span><button type="button" aria-pressed="false" aria-label="${ko(c.end)} 선만 진하게">${ko(c.end)}</button></span><span class="v"><i>그때 </i><b>${f(c[x.key])}</b></span><span class="v"><i>1년 뒤 </i><b>${f(c.then[x.key])}</b><small>${out(c)}</small></span><span class="w">${esc(c.why || '보고서에 까닭이 따로 적혀 있지 않다.')}${lk(c.then.url)}</span>${px ? `<span class="s">${c.px ? `<b class="${c.px[0] < 0 ? 'd' : 'u'}">${sg(c.px[0], '%')}</b><small>업종보다 ${sg(c.px[1], '%p')}</small>` : '<small>자료 없음</small>'}</span>` : ''}</div>`).join('')}${x.cases.length > SHOW ? `<button type="button" class="pa-m" data-pam>나머지 ${x.cases.length - SHOW}번 보기</button>` : ''}</div>
<div class="pa-d">${x.diff.map(d => `<div><h4><span>${d.kind === '닮음' ? '닮은 점' : '다른 점'}</span>${esc(d.t)}</h4><p>${esc(d.x)}</p></div>`).join('')}<div><h4>다음 발표에서 볼 숫자</h4><p>${esc(x.watch)}</p></div></div>
<p class="pa-f">비슷한 때가 ${cn(x.of)} 번뿐이라 참고로만 본다. 이 회사의 나머지 분기에서는 ${x.base[1]}번 가운데 ${x.base[0]}번 ${esc(x.yes)}.${px && bn ? ` 나머지 분기의 발표 뒤 반년 주가는 ${bn}번 가운데 ${bs}번 업종 ETF에 뒤처졌다.` : ''} 숫자는 그때 처음 발표된 값이고, 살아남아 커진 회사의 기록이라 실제보다 좋게 보일 수 있다.</p></div></div>`;
}
// 표의 줄을 누르면 그 선만 진해진다. 다시 누르면 풀린다
document.addEventListener('click', e => { const m = e.target.closest('[data-pam]'); if (m) { m.closest('.pa').querySelectorAll('.hid').forEach(y => y.classList.remove('hid')); m.remove(); return; } const r = e.target.closest('[data-par]'); if (!r || e.target.closest('a')) return; const p = r.closest('.pa'), on = !r.classList.contains('on'), i = r.dataset.par;
  p.querySelectorAll('[data-par]').forEach(y => { const k = on && y === r; y.classList.toggle('on', k); y.querySelector('button').setAttribute('aria-pressed', k); });
  p.querySelector('.pa-g svg').classList.toggle('s', on); p.querySelectorAll('.pa-g g[data-i]').forEach(g => g.classList.toggle('on', on && g.dataset.i === i));
  if (on && innerWidth < 601) p.querySelector('.pa-g').scrollIntoView({block:'center', behavior:matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'}); });
let P = null; const load = () => P = P || fetch('/radar/past.json', {cache:'no-cache'}).then(r => r.ok ? r.json() : null).then(j => j && j.co && Object.keys(j.co).length ? j : null).catch(() => null);
window.PAST = {load, html, ko};
})();
