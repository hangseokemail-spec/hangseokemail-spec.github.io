/* Seoks Daily. 글과 숫자는 이 저장소에 없고 /api/radar/daily가 준다. 읽기는 누구나(1/1 07:16 석스님 "공개해"), 글마다의 답 칸은 비밀번호를 넣은 기기에만 온다. */
(() => {
const $ = s => document.querySelector(s);
const e = s => String(s ?? '').replace(/%(?=[가-힣])/g, '%\u2060').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const day = d => { const [y, m, n] = d.split('-').map(Number); return `${y}년 ${m}월 ${n}일 ${'일월화수목금토'[new Date(y, m - 1, n).getDay()]}요일`; };
const md = d => { if (!/^\d/.test(d) || !d.includes('-')) return d; const p = d.split('-').map(Number); return `${p.at(-2)}월 ${p.at(-1)}일`; };
// 본문 표시: **핵심 문장**, [3]은 src의 세 번째 원문을 여는 작은 번호(읽는 차례대로 다시 매긴다), [이름](/주소)
let REF = null; const rich = t => e(t).replace(/\*\*(.+?)\*\*/g, '<b class="hl">$1</b>').replace(/\[([^\]\d][^\]]*)\]\((\/[^)\s]+)\)|\[(\d+)\]/g,   // 한 번에 바꾼다. 나누면 주소 안의 [1]까지 바뀐다
  (m, label, path, n) => { if (path) return /^\/(?![\/\\])/.test(path) ? `<a class="in" href="${path}">${label}</a>` : label; const s = REF?.src?.[n - 1]; if (!/^(?:https?:\/\/|\/(?![\/\\]))/i.test(s?.u || '')) return ''; if (!REF.no[n]) REF.no[n] = Object.keys(REF.no).length + 1; return `<a class="ref" href="${e(s.u)}" target="_blank" rel="noopener" title="${e(s.t)}" aria-label="출처 ${REF.no[n]}. ${e(s.t)}">${REF.no[n]}</a>`; });
const ps = a => (a || []).map(t => `<p>${rich(t)}</p>`).join('');
const big = n => `<span class="big">${e(n.v)}${n.u ? `<small>${e(n.u)}</small>` : ''}</span>`;
let D = null, SAY = null, OPEN = null, OLD = false, NEW = null;   // OLD: 지난 호를 보는 중, NEW: 가장 새 호
const ASK = window.DAILY ? null : new URLSearchParams(location.search).get('d');   // OPEN이 null이면 서버가 공개 여부를 가르지 않는 때라 단추를 보이지 않는다
/* 글자와 간격의 배율. 넓은 화면은 창에 맞춰 함께 커지고, 내려 읽는 좁은 화면은 1이다(daily.css의 갈림과 같은 조건) */
const fit = () => { const w = innerWidth, h = innerHeight; document.documentElement.style.setProperty('--u', w <= 800 ? 1 : Math.max(.84, Math.min(1.7, w / 1366, h / 905)).toFixed(3)); };
/* 앱이 글자를 키운 아이패드에서 지표가 한 화면을 조금 넘치면 배율을 8%까지만 낮춘다 */
// 네 편인 날 창이 낮으면 그림이 눌린다. 그때는 큰 숫자를 글 안에서만 보인다
// 유동성과 심리의 지도가 눌리면 「다음에 볼 것」을 접고 칸에는 어떻게 할 자리인지만 쓴다
const room = () => { const w = $('.flow'); if (w) { w.classList.remove('low'); w.classList.toggle('low', innerWidth > 800 && w.querySelector('.plane').clientHeight < 240); } const f = $('.front'); if (!f) return; f.classList.remove('low'); if (innerWidth > 1000 && f.children.length > 3 && f.querySelector('.pic').clientHeight < 140) f.classList.add('low'); };
const snug = () => { fit(); room(); if (innerWidth < 1001 || !$('.ind')) return; const r = document.documentElement, u = +r.style.getPropertyValue('--u'), over = () => r.scrollHeight > innerHeight; if (!over()) return;
  for (let k = .985; k > .915; k -= .015) { r.style.setProperty('--u', (u * k).toFixed(3)); if (!over()) return; } fit(); };
fit(); addEventListener('resize', fit);
new ResizeObserver(([h]) => document.documentElement.style.setProperty('--head', h.target.offsetHeight + 'px')).observe($('header'));

/* 그림: 칸 크기를 재어 그 크기대로 그린다(글자가 늘어나거나 눌리지 않게) */
function draw(box) {
  const f = box._f, W = box.clientWidth, H = box.clientHeight; if (!f || W < 40 || H < 30) return; if (f.kind === 'pair') return pair(box, f, W, H);
  const P = f.pts, v = P.map(p => p[1]), mini = f.mini, fs = mini ? 0 : Math.max(14, Math.min(20, H / 14)), top = mini ? 8 : fs * 1.7, bot = mini ? 10 : f.kind === 'bar' ? Math.max(38, fs * 1.9) + (Math.min(...v) < 0 ? fs * 1.3 : 0) : Math.max(38, fs * 1.9);
  const u = f.unit || '', sign = f.kind === 'bar' && Math.min(...v) < 0, say = x => (sign && x > 0 ? '+' : '') + (f.dp != null ? x.toFixed(f.dp) : String(x)).replace('-', '−').replace(/\B(?=(\d{3})+$)/g, ',') + u;
  let lo = Math.min(...v), hi = Math.max(...v); if (f.kind === 'bar') { lo = Math.min(0, lo); hi = Math.max(0, hi); } const low = lo;
  // 큰 선 그림에서 가장 낮은 값이 가장 높은 값의 절반보다 작으면 바닥을 0으로 둔다(차이가 부풀어 보이지 않게)
  if (f.kind !== 'bar' && !mini && lo > 0 && lo < hi / 2) lo = 0;
  if (f.dom) [lo, hi] = f.dom; if (hi === lo) hi = lo + 1;
  const y = x => top + (hi - x) / (hi - lo) * (H - top - bot);
  let s = '';
  if (f.kind === 'bar') {
    const w = W / P.length, wide = t => [...t].reduce((n, c) => n + (c > '~' ? .92 : c === ' ' ? .28 : .62), 0), one = (w - 6) / Math.max(...P.map(p => wide(p[0]))), b = Math.min(w * .62, 90);
    // 이름이 한 줄에 안 들면 띄어쓰기에서 두 줄로 나눈다
    const two = one < 16, ls = two ? Math.max(12, Math.min(14, (w - 4) / Math.max(...P.flatMap(p => p[0].split(' ').map(wide))))) : Math.min(fs, one), txt = (t, x, y) => `<text x="${x}" y="${y}" font-size="${ls}" text-anchor="middle">${e(t)}</text>`;
    // 가장 작은 글자로도 이웃한 이름이 닿으면 하나 걸러 한 줄 올린다
    const near = two && Math.max(...P.flatMap(p => p[0].split(' ').map(wide))) * ls > w - 3;
    const vs = Math.min(fs, (w - 2) / Math.max(...v.map(x => wide(say(x)))));
    const name = (l, x, i) => near && i % 2 && !l.includes(' ') ? txt(l, x, H - 4 - ls * 1.2) : two ? l.split(' ').map((t, k) => txt(t, x, H - 4 - (l.split(' ').length - 1 - k) * ls * 1.2)).join('') : txt(l, x, H - fs * .3);
    P.forEach(([l, x], i) => { const cx = w * (i + .5), on = i === (f.on ?? P.length - 1), y0 = y(Math.max(0, x)), h = Math.max(2, Math.abs(y(0) - y(x)));
      s += `<rect class="bar${on ? ' on' : ''}" x="${cx - b / 2}" y="${y0}" width="${b}" height="${h}"/><text class="${on ? 'end' : ''}" x="${cx}" y="${x < 0 ? y0 + h + fs * 1.05 : y0 - fs * .45}" font-size="${vs}" text-anchor="middle">${e(say(x))}</text>${name(l, cx, i)}`; });
    s = `<line class="base" x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}"/>` + s;
  } else {
    // 끝 숫자는 점 오른쪽 빈 자리에 쓴다. 선이 글자를 지나지 않는다
    const r = mini ? 4 : 6, n = P.length - 1, tw = (t, z) => [...t].reduce((a, c) => a + (/[.,\s]/.test(c) ? .3 : c > '~' ? .92 : .64), 0) * z, Rs = [f.rule || []].flat().filter(q => q.v > lo && q.v < hi), R = Rs[0], room = mini ? 36 : Math.max(tw(say(v[n]), fs), R ? tw(R.t, fs) : 0) + r * 2 + 6, x = i => r + i / n * (W - r - room), z = mini ? 14 : fs;
    const rs = mini ? 14 : fs;
    s = `<line class="base" x1="0" x2="${W}" y1="${H - bot + 4}" y2="${H - bot + 4}"/>`;
    let was = H - bot + 8 + rs * .4;   // 납작한 그림에서도 기준선 이름끼리, 바닥선과 겹치지 않게 위로 민다
    for (const R of Rs) { const ry = y(R.v), ey = y(v[n]), want = !mini && Math.abs(ry - ey) < fs * 1.2 ? (ry <= ey ? ey - fs * 1.2 : ey + fs * 1.2) : ry; const gap = mini ? Math.min(want, was - rs * 1.1) : want; was = gap; s += `<line class="rule" x1="0" x2="${W - room}" y1="${ry}" y2="${ry}"/><text x="${W - room + r + 6}" y="${gap + rs * .36}" font-size="${rs}">${e(R.t)}</text>`; }
    s += `<path class="ln" stroke-width="${mini ? 2 : 3}" d="M${P.map((p, i) => x(i).toFixed(1) + ' ' + y(p[1]).toFixed(1)).join('L')}"/><circle class="dot" cx="${x(n)}" cy="${y(v[n])}" r="${r}"/>`;
    const at = (i, t, yy) => { const w = tw(t, z), q = Math.max(0, Math.min(W - w, x(i) - w / 2)); return `<text x="${q}" y="${yy}" font-size="${z}">${e(t)}</text>`; };
    if (!mini) {   // 작은 그림의 최고와 최저는 그림 아래 한 줄에 쓴다. 안에 쓰면 선이 눌린다
      if (n - v.indexOf(hi) > n * .08) s += at(v.indexOf(hi), say(hi), Math.max(fs, y(hi) - fs * .6));
      s += `<text class="end" x="${x(n) + r + 6}" y="${y(v[n]) + fs * .36}" font-size="${fs}">${e(say(v[n]))}</text><text x="0" y="${H - fs * .2}" font-size="${fs}">${e(P[0][0])}</text><text x="${x(n) + r}" y="${H - fs * .2}" font-size="${fs}" text-anchor="end">${e(P[n][0])}</text>`;
    }
  }
  box.innerHTML = `<svg class="fig" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${e(f.t || '')}">${s}</svg>`;
}
/* 짝 막대: 이름마다 두 값을 나란히(옅은 것, 짙은 것). 막대보다 넓은 숫자는 바깥쪽으로 뻗어 짝끼리 겹치지 않는다. 이름은 바닥에, 값은 막대 끝에 */
const wide = t => [...t].reduce((n, c) => n + (c > '~' ? .92 : c === ' ' ? .28 : .62), 0);
function pair(box, f, W, H) {
  const ok = x => typeof x === 'number' && isFinite(x), P = f.pts.map(p => [p[0], ...[p[1], p[2]].map(x => ok(x) && !+x.toFixed(f.dp ?? 0) ? 0 : x)]), v = P.flatMap(p => [p[1], p[2]]), nums = v.filter(ok), w = W / P.length, b = Math.min(w * .3, 62), min = W < 420 ? 11 : 13, neg = Math.min(0, ...nums) < 0; let unit = f.unit || '', dp = f.dp ?? 0;
  const say = x => { if (!ok(x)) return '없음'; const n = Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp }), z = !/[1-9]/.test(n); return (z ? '' : x < 0 ? '−' : neg ? '+' : '') + n + unit; };
  const tw = (x, z) => wide(say(x)) * z * 1.12, most = z => Math.max(...v.map(x => tw(x, z))), tight = () => 2 * most(min) + 10 > w;
  /* 가장 작은 글자로도 옆 짝과 부딪히면 단위를 숫자에서 떼어 그림 제목 뒤에 한 번만 적는다 */
  const ft = box.parentNode.querySelector('.ft'); if (ft) delete ft.dataset.u; if (unit && ft && tight()) { ft.dataset.u = ` (${unit})`; unit = ''; }
  /* 그래도 부딪히면 두 숫자를 위아래로 쌓는다(옅은 것이 위). 그래도 넓으면 소수점 아래를 뗀다 */
  const pile = tight(), twin = s => pile && P.some(p => [p[1], p[2]].every(x => (ok(x) && x < 0) === s)); if (pile && most(min) + 4 > w) dp = 0;
  const fs = Math.max(min, Math.min(18, H / 13, pile ? (w - 4) / most(1) : Math.min((b * 1.2) / Math.max(...v.map(x => wide(say(x)))), (w - 10) / 2 / most(1)))), lh = fs * 1.3, two = P.some(p => p[0].includes(' ')), ls = Math.max(12, Math.min(17, (w - 4) / Math.max(...P.flatMap(p => p[0].split(' ').map(wide))))), bot = ls * (two ? 2.5 : 1.5) + (neg ? lh * (twin(true) ? 2 : 1) : 0), top = fs * 1.5 + (twin(false) ? lh : 0);
  const lo = Math.min(0, ...nums), hi = Math.max(0, ...nums), y = x => top + (hi - x) / (hi - lo || 1) * (H - top - bot);
  box.innerHTML = `<svg class="fig" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${e(f.t || '')}"><line class="base" x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}"/>${P.map((p, i) => { const c = w * (i + .5), L = p[0].split(' '), dn = k => ok(p[k]) && p[k] < 0, same = dn(1) === dn(2);
    return [1, 2].map(k => { const x = ok(p[k]) ? p[k] : 0, h = Math.max(2, Math.abs(y(0) - y(x))), X = c + (k === 1 ? -b - 2 : 2), Y = y(Math.max(0, x)), out = !pile && tw(p[k], fs) > b, far = pile && same ? (x < 0 ? y(Math.min(p[1], p[2])) : y(Math.max(0, p[1] || 0, p[2] || 0))) : x < 0 ? Y + h : Y, up = pile && same ? (x < 0 ? (k - 1) * lh : (k - 2) * lh) : 0;
      return `${ok(p[k]) ? `<rect class="bar${k === 2 ? ' on' : ''}" x="${X}" y="${Y}" width="${b}" height="${h}"/>` : ''}<text class="${k === 2 ? 'end' : ''}" x="${pile ? c : out ? (k === 1 ? X + b : X) : X + b / 2}" y="${(x < 0 ? far + fs * 1.05 : far - fs * .4) + up}" font-size="${fs}" text-anchor="${out ? (k === 1 ? 'end' : 'start') : 'middle'}">${e(say(p[k]))}</text>`; }).join('') + L.map((t, k) => `<text x="${c}" y="${H - 4 - (L.length - 1 - k) * ls * 1.2}" font-size="${ls}" text-anchor="middle">${e(t)}</text>`).join(''); }).join('')}</svg>`;
}
/* 돈의 흐름: 가운데 한 회사, 위와 아래에 하나씩, 왼쪽과 오른쪽에 둘씩. 그 글이 걱정하는 곳(risk)에 글의 색을 칠한다. 좁은 화면에서는 한 줄씩 읽는 목록으로 바뀐다 */
const WAY = { money: '돈', vow: '약속(보증, 대출 한도)', chip: '물건' };
function flowmap(f) {
  if (!Array.isArray(f.edges) || !f.edges.every(x => Array.isArray(x) && typeof x[2] === 'string' && Object.hasOwn(WAY, x[2]))) return '<p>그림을 표시할 수 없습니다.</p>';   // 선의 종류는 화면 글에 그대로 들어간다
  const box = { top: [265, 0, 170, 46], c: [265, 104, 170, 212], bot: [245, 368, 210, 66], lt: [0, 104, 156, 74], lb: [0, 242, 156, 74], rt: [544, 104, 156, 74], rb: [544, 242, 156, 74] }, [c1, ...c2] = f.core, mid = k => k[1] + k[3] / 2, t = (x, y, s, a = 'middle', c = '') => s ? `<text x="${x}" y="${y}" font-size="15" text-anchor="${a}" class="${c}">${e(s)}</text>` : '';
  const node = (k, n) => { const [x, y, w, h] = box[k]; return `<rect class="nd${(f.risk || []).includes(k) ? ' risk' : ''}" x="${x}" y="${y}" width="${w}" height="${h}" rx="8"/>${t(x + w / 2, y + h / 2 + (n[1] ? -4 : 6), n[0], 'middle', 'nm')}${t(x + w / 2, y + h / 2 + 20, n[1])}`; };
  const par = {}; const line = ([a, b, k, l1, l2]) => { const A = box[a], B = box[b], side = a[0] === b[0] && a !== 'c' && b !== 'c';
    if (a === 'top' || b === 'bot') { const x = A[0] + A[2] / 2, m = a === 'top' ? 0 : B[1] - 104; return `<path class="${k}" marker-end="url(#m-${k})" d="M${x} ${A[1] + A[3] + 2}V${B[1] - 5}"/>${t(x + 12, m + 72, l1, 'start')}${t(x + 12, m + 91, l2, 'start', 'nb')}`; }
    if (side) { const n = par[a[0]] = (par[a[0]] || 0) + 1, L = a[0] === 'l', out = n === 2, x = A[0] + (L ? (out ? 40 : 66) : (out ? 116 : 90)), dn = A[1] < B[1], y1 = dn ? A[1] + A[3] + 2 : A[1] - 2, y2 = dn ? B[1] - 5 : B[1] + B[3] + 5, lx = x + (L === out ? -10 : 10), an = L === out ? 'end' : 'start', my = (box[a[0] + 't'][1] + 74 + box[a[0] + 'b'][1]) / 2; return `<path class="${k}" marker-end="url(#m-${k})" d="M${x} ${y1}V${y2}"/>${t(lx, my + (l2 ? -4 : 5), l1, an)}${t(lx, my + 15, l2, an, 'nb')}`; }
    const S = a === 'c' ? B : A, y = mid(S), R = (a === 'c') === (B[0] > A[0]) ? a === 'c' : a !== 'c' && B[0] > A[0], x1 = B[0] > A[0] ? A[0] + A[2] + 2 : A[0] - 2, x2 = B[0] > A[0] ? B[0] - 5 : B[0] + B[2] + 5, x = (x1 + x2) / 2; return `<path class="${k}" marker-end="url(#m-${k})" d="M${x1} ${y}H${x2}"/>${t(x, y - 10, l1)}${t(x, y + 22, l2, 'middle', 'nb')}`; };
  const C = box.c, name = k => k === 'c' ? c1 : f.nodes[k][0], used = [...new Set(f.edges.map(x => x[2]))];
  return `<div class="ring no-fit"><p class="key2">${used.map(k => `<span class="${k}">${WAY[k]}</span>`).join('')}${f.risk ? '<span class="risk">이 글이 빚을 걱정하는 곳</span>' : ''}</p><svg viewBox="-1 -1 702 ${f.nodes.bot ? 437 : 319}" role="img" aria-label="${e(f.t)}"><defs>${used.map(k => `<marker id="m-${k}" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path class="h ${k}" d="M0 0L10 5L0 10Z"/></marker>`).join('')}</defs>${Object.keys(f.nodes).map(k => node(k, f.nodes[k])).join('')}<rect class="nd core" x="${C[0]}" y="${C[1]}" width="${C[2]}" height="${C[3]}" rx="8"/><text class="nm big2" x="350" y="${C[1] + C[3] / 2 - 12}" font-size="28" text-anchor="middle">${e(c1)}</text>${c2.map((x, i) => t(350, C[1] + C[3] / 2 + 20 + i * 21, x, 'middle', 'incore')).join('')}${f.edges.map(line).join('')}</svg>
    <ul>${f.edges.map(([a, b, k, l1, l2]) => `<li class="${k}"><b>${e(name(a))} → ${e(name(b))}</b><span>${e([l1, l2].filter(Boolean).join(' '))}</span></li>`).join('')}</ul></div>`;
}
const table = f => `<table class="tb"><thead><tr>${f.head.map(h => `<th scope="col">${e(h)}</th>`).join('')}</tr></thead><tbody>${f.rows.map((r, i) => `<tr${i === f.on ? ' class="on"' : ''}>${r.map((c, k) => k ? `<td>${e(c)}</td>` : `<th scope="row">${e(c)}</th>`).join('')}</tr>`).join('')}</tbody></table>`;
/* 본문 속 그림: 제목, 그림, 출처 차례 */
const inset = f => f ? `<figure class="inset"><figcaption class="ft">${e(f.t)}</figcaption>${f.kind === 'flow' ? flowmap(f) : f.kind === 'table' ? table(f) : by(f) + pic(f)}${f.src || floor(f) ? `<p class="cap">${e([floor(f), f.src].filter(Boolean).join('. '))}</p>` : ''}</figure>` : '';
const by = f => f.by ? `<p class="by no-fit"><span>${e(f.by[0])}</span><span class="on">${e(f.by[1])}</span></p>` : '';
const seen = new ResizeObserver(L => L.forEach(x => draw(x.target)));
let figs = [];
const pic = f => { if (!f || !f.pts || f.pts.length < 2) return '<div class="pic"></div>'; figs.push(f); return `<div class="pic no-fit" data-f="${figs.length - 1}"></div>`; };
// 바닥이 0이 아닌 선 그림은 그 사실을 밝힌다
const floor = f => { if (!f.pts || f.kind === 'pair') return ''; const v = f.pts.map(p => p[1]), a = Math.min(...v); return f.kind !== 'bar' && a > 0 && a >= Math.max(...v) / 2 ? `세로 눈금은 ${f.dp != null ? a.toFixed(f.dp) : a}${f.unit || ''}부터` : ''; };
const key = n => n ? `<div class="key">${big(n)}<p class="cap">${e(n.l)}</p></div>` : '<div></div>';

/* 긴 글 한 편(1/1 석스님 피드백 3, 8, 11, 12, 21). 왼쪽 색 판은 모든 글에서 같은 높이이고 맨 아래에 핵심 그래프가 온다. 오른쪽 글은 그 높이만큼만 보이고 안에서 내려가며, 더 있으면 오른쪽 아래에 화살표가 뜬다 */
const story = (a, c, id, hop) => { REF = { src: a.src, no: {} }; const f = a.fig; return `<article class="story ${c}"><div class="l"><p class="kick">${e(a.kick)}</p><h1>${e(a.h)}</h1><p class="ans">${e(a.ans)}</p><ol class="toc no-fit">${a.body.map((s, i) => `<li><button type="button" data-to="${i}" aria-label="${e(s.h)}">${e(s.s || s.h)}</button></li>`).join('')}</ol>${f ? `<figure class="keyfig"><figcaption class="ft">${e(f.t)}</figcaption>${by(f)}${pic(f)}<p class="cap">${e([floor(f), f.src].filter(Boolean).join('. '))}</p></figure>` : ''}</div>
    <div class="read"><div class="text" tabindex="0" aria-label="본문">${a.body.map((s, i) => { const k = s.fig?.after != null ? s.fig.after + 1 : s.p.length; return `<section class="b" id="s${i}"><h2>${e(s.h)}</h2>${ps(s.p.slice(0, k))}${inset(s.fig)}${ps(s.p.slice(k))}</section>`; }).join('')}
    ${a.checks?.length ? `<section class="checks"><h2>숫자와 주장을 따로 확인했습니다</h2>${[['ok', '확인됨'], ['mix', '엇갈림'], ['no', '확인 못 함']].map(([k, t]) => { const L = a.checks.filter(c => c.k === k); return L.length ? `<div class="${k}"><h3>${t}</h3><ul>${L.map(c => `<li>${e(c.t)}</li>`).join('')}</ul></div>` : ''; }).join('')}</section>` : ''}
    ${a.con ? `<section class="con"><h2>이 답이 틀릴 수 있는 이유</h2>${ps([a.con].flat())}</section>` : ''}
    ${a.next?.length ? `<section><h2>다음에 볼 날</h2><ul class="days">${a.next.map(x => `<li><b>${e(md(x.d))}</b><span>${e(x.t)}</span></li>`).join('')}</ul></section>` : ''}${SAY ? `<section class="say" data-id="${id}"${SAY[id]?.ok ? ' data-ok' : ''}>${said(id)}</section>` : ''}${hop}</div><div class="foot"><span class="pg no-fit" role="status"></span><button type="button" class="pgup" aria-label="앞쪽으로">↑</button><button type="button" class="pgdn" aria-label="다음 쪽으로">↓</button></div></div></article>`; };

/* 글마다 석스님의 답(12/31 "내가 오케이 할 때 등록하면 됨.. 각 글별로"). 기사는 올리기와 고칠 곳, 리서치는 고칠 곳만 */
// 적던 글은 보낼 때까지 이 기기에 둔다. 다른 글에 다녀오거나 다시 열어도 남는다
const keep = { k: id => `seoks-daily-fix|${D.date}|${id}`, get(id) { try { return localStorage.getItem(this.k(id)) || ''; } catch { return ''; } }, set(id, t) { try { t ? localStorage.setItem(this.k(id), t) : localStorage.removeItem(this.k(id)); } catch { /* 저장이 막힌 기기 */ } } };
const state = id => { const s = SAY?.[id]; return !s ? '' : s.ok ? '올리기로 함' : s.fix.length ? '고치는 중' : s.again ? '고친 글' : ''; };
const said = id => { const s = SAY[id] || { ok: false, fix: [] }, a = id[0] === 'a', old = keep.get(id);
  return `<h2>${s.fix.length ? '고쳐서 다시 보여 드립니다' : a ? s.ok ? '올리기로 하셨습니다' : s.again ? '고친 글을 올릴까요?' : '이 글을 올릴까요?' : '고칠 곳이 있나요?'}</h2>${a && (s.ok || s.fix.length) ? `<p class="how">${s.ok ? '홈페이지에 나가기 전까지 취소할 수 있습니다.' : '고친 글을 보시고 「올리기」를 누르셔야 올립니다.'}</p>` : ''}${s.fix.length ? `<ul>${s.fix.map(t => `<li>${e(t)}</li>`).join('')}</ul>` : ''}
  <div class="do">${a && !s.fix.length ? `<button type="button" class="${s.ok ? '' : 'go'}" data-op="${s.ok ? 'undo' : 'ok'}">${s.ok ? '올리기 취소' : '올리기'}</button>` : ''}<button type="button" data-op="open">${s.fix.length ? '고칠 곳 더 적기' : '고칠 곳 적기'}</button></div>
  <form ${old ? '' : 'hidden'}><label for="fix-${id}">고칠 곳</label><textarea id="fix-${id}" rows="4" maxlength="3000">${e(old)}</textarea><button class="go">보내기</button></form><p class="told" role="status"></p>`; };
let writing = 0, sends = 0; const write = f => async (...a) => { writing++; sends++; try { return await f(...a); } finally { writing--; } };   // 답이나 공개를 보내는 동안과 그 앞에 시작한 새로 받기는 버린다
const tell = write(async (box, op, text) => {
  const sent = D;
  const id = box.dataset.id, B = [...box.querySelectorAll('button')], say = (t, bad) => { const p = box.querySelector('.told'); p.textContent = t; p.classList.toggle('bad', !!bad); }; if (box._t > Date.now()) return; B.forEach(b => { b.disabled = true; }); say('보내는 중입니다.');
  let r, j; if (window.DAILY) { const s = SAY[id] ||= { ok: false, fix: [] }; if (op === 'fix') { s.fix.push(text); s.ok = false; } else s.ok = op === 'ok'; r = { ok: true }; j = { say: SAY }; }   // 시안에서는 보내지 않고 모양만
  else try { r = await fetch('/api/radar/daily/say', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ date: D.date, id, op, text, h: (id[0] === 'r' ? D.res : D.articles)[id[1] - 1].h }), signal: AbortSignal.timeout(20000) }); j = await r.json(); } catch { /* 아래에서 알린다 */ }
  if (D !== sent || OLD) return;   // 보내는 사이 다른 호를 열었으면 그 화면을 건드리지 않는다
  if (r?.ok && j?.say) { SAY = j.say; if (op === 'fix') keep.set(id, ''); box.toggleAttribute('data-ok', !!SAY[id]?.ok); box.innerHTML = said(id); box._t = Date.now() + 700; box.querySelector('.told').textContent = op === 'fix' ? '받았습니다.' : keep.get(id) ? '적으신 고칠 곳은 아직 보내지 않았습니다.' : ''; return; }   // 두 번 연달아 눌러도 바로 취소되지 않게
  B.forEach(b => { b.disabled = false; }); say(r?.status === 401 ? '전하지 못했습니다. 화면을 새로 열어 비밀번호를 넣어 주세요. 적으신 글은 이 기기에 남아 있습니다.' : r?.status === 400 && j?.error ? j.error : { ok: '아직 올리기로 되지 않았습니다. 다시 눌러 주세요.', undo: '아직 취소되지 않았습니다. 다시 눌러 주세요.' }[op] || '아직 보내지 못했습니다. 적으신 글은 이 기기에 남아 있습니다. 다시 눌러 주세요.', true);
});

/* 새 호는 석스님께 먼저(1/1 "비공개 판으로 내게 먼저 보여줘"). 이 칸은 잠금이 풀린 기기에만 나온다 */
function pub(msg) { const b = $('#pub'); b.hidden = OLD || OPEN === null; if (b.hidden) return;
  b.innerHTML = !SAY ? '<a href="#login">새 호 먼저 보기</a>' : `<button type="button" class="${OPEN ? '' : 'go'}">${msg || (OPEN ? '공개 되돌리기' : '공개하기')}</button>`; }
$('#pub').addEventListener('click', write(async v => { const b = v.target.closest('button'); if (!b || b.disabled) return; b.disabled = true; const op = OPEN ? 'shut' : 'open', sent = D; let r, j;
  if (window.DAILY) { r = { ok: true }; j = { open: !OPEN }; }   // 시안에서는 보내지 않고 모양만
  else try { r = await fetch('/api/radar/daily/say', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ date: D.date, id: 'ed', op }), signal: AbortSignal.timeout(20000) }); j = await r.json(); } catch { /* 아래에서 알린다 */ }
  if (D !== sent || OLD) return;
  if (r?.ok && typeof j?.open === 'boolean') { OPEN = j.open; pub(); const n = $('#pub button'); n.disabled = true; setTimeout(() => { n.disabled = false; }, 700); return; }   // 두 번 연달아 눌러도 바로 되돌아가지 않게
  pub(r?.status === 401 ? '비밀번호 다시 넣기' : r?.status === 400 && j?.error ? '새 호가 나옴, 다시 열기' : '안 됐습니다. 다시 누르기'); }));

/* 글마다 제 색: 기사 c1~c3, 리서치 cr */
const tint = (k, i) => k === 'r' ? 'cr' : 'c' + (i + 1);
const leads = (L, k) => `<div class="front" style="--n:${L.length}">${L.map((a, i) => `<a class="lead ${tint(k, i)}" href="#${k}${i + 1}"><p class="kick">${e(a.kick)}</p><h2>${e(a.h)}</h2><p class="dek">${e(a.dek)}</p>${key(a.num)}<div class="gf">${a.fig?.t ? `<p class="ft">${e(a.fig.t)}</p>` : ''}${a.fig ? by(a.fig) : ''}${pic(a.fig)}</div><span class="more">${state(k + (i + 1)) ? `<i>${state(k + (i + 1))}</i>` : ''}이어서 읽기 →</span></a>`).join('')}</div>`;

const V = {
  front: () => leads(D.articles, 'a'),
  res: () => leads(D.res, 'r'),
  read(L, i, k) {
    const alone = L.length === 1 && k === 'r', q = alone ? 'a' : k;   // 리서치가 한 편인 날은 글 끝에서 그날 기사로 잇는다
    const o = (alone ? D.articles : L).map((a, n) => !alone && n === i ? '' : `<a class="${tint(q, n)}" href="#${q}${n + 1}"><span class="kick" data-textfit="off">${state(q + (n + 1)) ? `<i>${state(q + (n + 1))}</i>` : ''}${e(a.kick)}</span><b>${e(a.h)}</b></a>`).join('');
    return story(L[i], tint(k, i), k + (i + 1), o ? `<div class="hop">${o}</div>` : '');
  },
  flow: () => window.DailyFlow(D.flow),
  ind() {
    const x = D.ind, d = c => c.chg == null ? '' : `<span class="${c.chg > 0 ? 'up' : c.chg < 0 ? 'down' : ''}">${c.chg > 0 ? '▲ ' : c.chg < 0 ? '▼ ' : ''}${Math.abs(c.chg).toFixed(c.dp ?? 2).replace(/\B(?=(\d{3})+(?!\d))/g, ',')}${e(c.cu || '')}</span>`;
    const hl = c => { const v = c.hist.map(p => p[1]), f = x => x.toFixed(c.dp ?? 2).replace('-', '−').replace(/\B(?<!\.\d*)(?=(\d{3})+(?!\d))/g, ','); return `최저 ${f(Math.min(...v))} 최고 ${f(Math.max(...v))}`; };
    // 그림이 언제부터인가. 다달이 나오는 것은 해와 달로
    const from = c => { const t = c.hist[0][0]; return c.per === '달' || c.per === '분기' ? `${t.slice(0, 4)}년 ${+t.slice(5, 7)}월부터` : `${md(t)}부터`; };
    // 이름표: 나누는 기준은 core/daily/indic.py의 side()에 있다
    const tag = [['부담', '주식에 부담', 'bad'], ['가운데', '가운데', ''], ['안심', '한숨 돌림', '']].map(([k, t, c]) => { const L = x.cards.filter(v => v.side === k); return L.length ? `<div class="${c}"><b>${t}</b><p>${L.map(v => `<span>${e(v.n)}</span>`).join('')}</p></div>` : ''; }).join('');
    return `<div class="ind"><div class="sum"><div><h1>${e(x.h)}</h1><div class="tag">${tag}</div></div><dl>${x.sum.map(o => `<div><dt>${e(o.k)}</dt><dd><p>${e(o.t)}</p></dd></div>`).join('')}</dl></div>
    <div class="cards">${x.cards.map(c => `<div class="card"><div class="val"><h2>${e(c.n)}</h2><p class="amt" data-textfit="off">${big(c)}${d(c)}</p><p class="cap" data-textfit="off">${e(c.dl || md(c.date))}</p></div><div class="g">${pic({ pts: c.hist, mini: 1, rule: c.rule, dom: c.id === 'fg' ? [0, 100] : null, dp: c.dp, t: `${c.n}, ${from(c)}` })}<p class="cap" data-textfit="off"><span>${e(from(c))}<i>${e(c.by || '')}</i></span><span>${e(hl(c))}</span></p></div><div class="mean"><h3 data-textfit="off">${c.pick ? `<b>${e(c.pick)}</b>` : ''}<span>${e(c.now)}</span></h3><p>${e(c.why)}</p></div></div>`).join('')}</div>
    <div class="rows"><div><h2>방금 나온 숫자</h2>${x.out.length ? `<ul class="days">${x.out.map(o => `<li><b>${e(md(o.d))}</b><span>${e(o.t)}</span></li>`).join('')}</ul>` : `<p>${e(x.none || '오늘은 새로 나온 큰 지표가 없다.')}</p>`}</div><div><h2>곧 나올 숫자</h2><ul class="days two">${x.ahead.map(o => `<li><b>${e(md(o.d))}</b><span>${e(o.t)}</span></li>`).join('')}</ul></div></div></div>`;
  },
};
// 차례를 누르면 그 소제목으로 가고, 읽고 있는 소제목을 짙게 한다. 넓은 화면은 글 칸 안에서, 좁은 화면은 화면 전체가 내려간다
const inner = () => innerWidth > 1000 ? $('.story .text') : null, calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth';
/* 쪽 나누기: 문단이나 그림이 칸 바닥에서 잘리지 않게, 넘치는 덩이 앞에 빈칸을 넣어 다음 쪽 첫머리로 보낸다. 그래서 한 쪽에는 늘 온전한 문단만 보인다 */
let PG = [0], CUT = {}, pick = null, later = 0, spot = 0, wide0 = 0, hand = false;   // hand: 마지막으로 쪽을 옮긴 것이 손인가. 기기를 돌려 저절로 옮겨진 자리는 기억하지 않는다
['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(k => addEventListener(k, () => { hand = true; }, { passive: true, capture: true }));
// 읽던 자리: 지금 칸 위쪽에 걸린 덩이의 번호. 기기를 돌리거나 글꼴이 늦게 와 쪽이 다시 나뉘어도 그 문단이 있는 쪽을 연다
const bits = () => [...document.querySelectorAll('.story .text>section>:not(.pb)')], top0 = () => { const t = inner(), y = t ? t.getBoundingClientRect().top : innerHeight * .15, L = bits(), i = L.findIndex(x => x.getBoundingClientRect().bottom > y + 6); return i < 0 ? L.length : t && L[i + 1] && L[i].getBoundingClientRect().top < y - 6 ? i + 1 : i; };   // 앞쪽에서 이어진 문단이면 그다음 덩이를 기억한다
function pages() {
  const t = inner(); PG = [0]; CUT = {}; if (t) t.style.clipPath = ''; document.querySelectorAll('.pb').forEach(x => x.remove()); document.querySelectorAll('.inset').forEach(x => { if (x._p) { x._p.before(x); x._p = null; } }); if (!t) return;
  const H = t.clientHeight, keep = t.scrollTop, T = () => t.getBoundingClientRect().top - t.scrollTop, put = (x, y) => { const d = document.createElement('div'); d.className = 'pb'; x.before(d); x.dataset.pg = ''; for (let n = 0, v = 0; n < 3; n++) { v += y - (x.getBoundingClientRect().top - T()); d.style.height = Math.max(0, v) + 'px'; d.style.marginTop = Math.min(0, v) + 'px'; } PG.push(y); };
  const L = [...t.querySelectorAll(':scope>section>*,:scope>.hop')]; t.querySelectorAll('[data-pg]').forEach(x => delete x.dataset.pg); let y0 = 0;
  for (let i = 0; i < L.length; i++) {
    const x = L[i], r = x.getBoundingClientRect(), b = r.bottom - T(); if (b <= y0 + H + 1 || !r.height) continue;
    const q = L[i + 1]; if (x.matches('.inset') && !x._p && q?.matches('p') && q.parentNode === x.parentNode && r.top - T() + q.getBoundingClientRect().height <= y0 + H && r.top - T() > y0 + 1) { x._p = q; q.after(x); L[i] = q; L[i + 1] = x; i--; continue; }   // 그림이 안 들어가면 다음 문단을 먼저 당겨 쪽 끝을 채운다
    // 문단이 안 들어가면 두 줄 넘게 남기고 넘길 수 있을 때 줄 사이에서 나눈다. 다음 쪽은 그 줄에서 시작하고, 이 쪽에 반쯤 걸린 줄은 mark가 가린다
    if (x.matches('section>p:not(.cap):not(.how)') && !x.closest('.say')) { const lh = parseFloat(getComputedStyle(x).lineHeight), a = r.top - T(), n = Math.round(r.height / lh), m = Math.min(n - 2, Math.floor((y0 + H - a + 1) / lh)), y = a + m * lh; if (m >= 2 && y > y0 + H * .5) { CUT[PG.length - 1] = Math.max(0, y0 + H - y); const d = document.createElement('div'); d.className = 'pb at'; d.style.top = y + 'px'; t.append(d); y0 = y; PG.push(y); i--; continue; } }
    let k = i; while (k > 0 && /^H[23]$/.test(L[k - 1].tagName) && L[k - 1].parentNode === L[k].parentNode) k--;
    const P = L[k].parentNode, X = P.tagName === 'SECTION' && P.firstElementChild === L[k] ? P : L[k], top = X.getBoundingClientRect().top - T();
    if (top <= y0 + 1) { while (b > y0 + H + 1) { y0 += H; PG.push(y0); } continue; } y0 += H; put(X, y0);
  }
  const end = document.createElement('div'); end.className = 'pb'; t.append(end); end.style.height = Math.max(0, y0 + H - t.scrollHeight) + 'px';
  t.scrollTop = PG.reduce((a, p) => Math.abs(p - keep) < Math.abs(a - keep) ? p : a, 0);
}
// 기억한 덩이가 있는 쪽으로
const hold = () => { const x = bits()[spot], t = inner(); if (x && t) t.scrollTop = PG.filter(p => p <= x.getBoundingClientRect().top - t.getBoundingClientRect().top + t.scrollTop + 2).at(-1) || 0; else if (x) x.scrollIntoView({ block: 'start' }); };
const size = new ResizeObserver(() => { clearTimeout(later); later = setTimeout(() => { if (!$('.say form:not([hidden])')) { pages(); if (spot && !hand && inner()) hold(); } mark(); }, 60); });
const turn = y => { const t = inner(); t.scrollTo({ top: y, behavior: calm() }); };
$('#page').addEventListener('click', v => { const b = v.target.closest('[data-to]'); if (!b) return; const x = $('#s' + b.dataset.to), t = inner(); if (!t) return x.scrollIntoView({ block: 'start', behavior: calm() }); const y = x.querySelector('h2').getBoundingClientRect().top - t.getBoundingClientRect().top + t.scrollTop; pick = +b.dataset.to; turn(PG.filter(p => p <= y + 2).at(-1)); mark(); });
const step = d => { const t = inner(); if (!t) return; const y = d > 0 ? PG.find(p => p > t.scrollTop + 8) : PG.filter(p => p < t.scrollTop - 8).at(-1); pick = null; if (y != null) turn(y); };
$('#page').addEventListener('click', v => { const b = v.target.closest('.pgdn,.pgup'); if (b) step(b.className === 'pgdn' ? 1 : -1); });
addEventListener('keydown', v => { const d = { ArrowRight: 1, PageDown: 1, ArrowLeft: -1, PageUp: -1 }[v.key]; if (!d || v.altKey || v.ctrlKey || v.metaKey || v.target.closest('textarea,input,[role=tab]') || !inner()) return; v.preventDefault(); step(d); });
$('#page').addEventListener('wheel', v => { const t = inner(); if (!t) return; pick = null; if (v.target.closest('.l')) t.scrollTop += v.deltaY; }, { passive: true });
$('#page').addEventListener('scroll', () => mark(), { passive: true, capture: true });
$('#page').addEventListener('click', v => { const b = v.target.closest('.say [data-op]'); if (!b) return; const box = b.closest('.say'); if (b.dataset.op !== 'open') return tell(box, b.dataset.op); const f = box.querySelector('form'); f.hidden = !f.hidden; if (!f.hidden) { f.querySelector('textarea').focus({ preventScroll: true }); f.scrollIntoView({ block: 'nearest' }); } });
$('#page').addEventListener('input', v => { const b = v.target.closest('.say'); if (b) keep.set(b.dataset.id, v.target.value); });
$('#page').addEventListener('submit', v => { v.preventDefault(); const t = v.target.querySelector('textarea').value.trim(); if (t) tell(v.target.closest('.say'), 'fix', t); });
const mark = () => { const L = [...document.querySelectorAll('.toc button')]; if (!L.length) return; const t = inner(), y = t ? t.getBoundingClientRect().top + t.clientHeight * .4 : innerHeight * .4; let k = 0; L.forEach((b, i) => { if ($('#s' + i).querySelector('h2').getBoundingClientRect().top < y) k = i; }); if (t && pick != null) k = pick; L.forEach((b, i) => b.toggleAttribute('data-on', i === k)); if (t) { const c = CUT[PG.findIndex(p => Math.abs(p - t.scrollTop) < 2)]; t.style.clipPath = c ? `inset(0 0 ${c}px 0)` : ''; const n = PG.filter(p => p <= t.scrollTop + t.clientHeight * .5).length; $('.pgdn').disabled = n >= PG.length; $('.pgup').disabled = n < 2; $('.foot').toggleAttribute('data-one', PG.length < 2); if (innerWidth === wide0 && hand) spot = top0(); $('.pg').textContent = PG.length > 1 ? `${n} / ${PG.length}` : ''; } };
addEventListener('scroll', mark, { passive: true });
let at = null, wait = 0; const again = () => { clearTimeout(wait); wait = setTimeout(go, 200); };
addEventListener('resize', again); document.fonts?.addEventListener('loadingdone', again);   // 글꼴이 늦게 오면 줄 수가 달라진다
// 리서치가 한 편인 날은 목록을 거치지 않고 바로 글을 연다
const at0 = () => { const h = location.hash.slice(1); if (D.week) return /^a[1-9]$/.test(h) ? h : 'front'; return h === 'res' && D.res?.length === 1 ? 'r1' : h; };
function go() {
  if (!D) return;
  if ($('.say form:not([hidden])') && at === at0()) return;   // 적는 중에 화면을 새로 그려 글을 잃지 않게
  const h = at0(), L = h[0] === 'r' ? D.res || [] : D.articles, i = /^[ar][1-9]$/.test(h) && L[h[1] - 1] ? h[1] - 1 : -1, t = h === 'flow' && D.flow && window.DailyFlow ? 'flow' : h === 'ind' && D.ind ? 'ind' : D.res?.length && (h === 'res' || i >= 0 && h[0] === 'r') ? 'res' : 'front';
  if (at !== h) spot = 0; const back = spot; hand = false; wide0 = 0; figs = []; size.disconnect(); if (at !== h) pick = null; seen.disconnect(); document.documentElement.classList.toggle('long', i >= 0); document.documentElement.toggleAttribute('data-read', i >= 0);   // 좁은 화면의 긴 글은 화면 전체를 내려 읽는다
  $('#page').innerHTML = i >= 0 ? V.read(L, i, h[0]) : V[t]();
  snug();
  document.querySelectorAll('.pic[data-f]').forEach(b => { b._f = figs[+b.dataset.f]; draw(b); seen.observe(b); });
  document.querySelectorAll('#tabs a').forEach(a => a.setAttribute('aria-selected', a.hash === '#' + t));
  if (at !== h) scrollTo(0, 0); pages(); if (back && i >= 0) hold(); wide0 = innerWidth; if (i >= 0) { size.observe($('.text')); document.querySelectorAll('.text>section>*:not(.pic)').forEach(x => size.observe(x)); } at = h; mark();
}
function show(o) { D = o; $('#gate').hidden = true; $('#app').hidden = false; $('#date').textContent = day(o.date) + (o.sample ? ', 견본' : ''); $('#date').dateTime = o.date; pub();
  // 미국 장이 쉰 다음 날은 Weekly다(1/2 06:46 석스님). 짜임은 같고 심층 기사 탭만 있다
  $('#day b').textContent = (OLD ? '지난 ' : '') + (o.week ? 'Weekly' : 'Daily'); document.documentElement.toggleAttribute('data-week', !!o.week); $('.name').href = OLD && !window.DAILY ? '/daily/' : '#front';
  $('#tabs a[href="#ind"]').hidden = !!o.week || !o.ind; $('#tabs a[href="#flow"]').hidden = !!o.week || !o.flow; $('#tabs a[href="#res"]').hidden = !!o.week || !o.res?.length; go(); count(); }
/* 지난 호(1/2 06:50 석스님 "daily, weekly 각각 과월호 보기 버튼"). 목록은 서버가 공개한 호만 준다. 고르면 그 호가 낸 날 그대로 열린다 */
const pane = $('#pane'), shut = () => { pane.hidden = true; document.querySelectorAll('#past button').forEach(b => b.setAttribute('aria-expanded', 'false')); };
async function issues() { if (window.DAILY) return (window.DAILY_PAST || []).map(x => ({ date: x.date, week: !!x.week, h: x.articles.map(a => a.h) }));
  try { const r = await fetch('/api/radar/daily/past', { cache: 'no-store', signal: AbortSignal.timeout(20000) }); return r.ok && (await r.json()).issues; } catch { return null; } }
const older = (L, w) => L.filter(x => x.week === w && x.date !== D.date && (!NEW || x.date !== NEW.date));
/* 단추에 지난 호가 몇 개 있는지 적는다(1/2 10:47 석스님 "데일리 우리 지난호 있잖아. 그거 잘 표시해주고") */
async function count() { const was = D, L = await issues(); if (!L || was !== D) return; document.querySelectorAll('#past button').forEach(b => { const n = older(L, !!b.dataset.w).length; b.querySelector('i')?.remove(); if (n) b.insertAdjacentHTML('beforeend', `<i aria-label="${n}개">${n}</i>`); b.toggleAttribute('data-has', !!n || OLD); }); }
async function past(b) {
  const open = b.getAttribute('aria-expanded') === 'true'; shut(); if (open) return; const w = !!b.dataset.w, name = w ? 'Weekly' : 'Daily'; b.setAttribute('aria-expanded', 'true'); pane.hidden = false; pane.innerHTML = '<p>불러오는 중입니다.</p>';
  const L = await issues();
  if (b.getAttribute('aria-expanded') !== 'true') return;
  const back = OLD ? `<a class="now" href="/daily/" data-d="">새 호로 돌아가기</a>` : '', P = L && older(L, w);
  pane.innerHTML = back + (!L ? '<p>목록을 불러오지 못했습니다. 다시 눌러 주세요.</p>' : P.length ? `<ul>${P.map(x => `<li><a href="/daily/?d=${e(x.date)}" data-d="${e(x.date)}"><b>${e(day(x.date))}</b>${x.h.map(t => `<span>${e(t)}</span>`).join('')}</a></li>`).join('')}</ul>` : `<p>${OLD && !!D.week === w ? `지난 ${name}는 지금 보시는 한 호뿐입니다.` : `지난 ${name}가 아직 없습니다. 다음 호가 나오면 여기에 쌓입니다.`}</p>`);
}
let held = null;   // 시안에서 지난 호를 보는 동안 새 호의 답을 맡아 둔다
$('#past').addEventListener('click', v => { const b = v.target.closest('button'), a = v.target.closest('a[data-d]'); if (b) return past(b); if (!a || !window.DAILY) return; v.preventDefault(); const d = a.dataset.d, o = d ? window.DAILY_PAST.find(x => x.date === d) : NEW; if (!o) return;
  if (d && !OLD) { held = [SAY, OPEN]; SAY = OPEN = null; } else if (!d && OLD) [SAY, OPEN] = held;
  OLD = !!d; shut(); at = null; if (location.hash && location.hash !== '#front') history.replaceState(null, '', '#front'); show(o); });
document.addEventListener('click', v => { if (pane.hidden || v.target.closest('#pane, #past button')) return; v.preventDefault(); v.stopPropagation(); shut(); }, true); document.addEventListener('keydown', v => { if (v.key === 'Escape') shut(); }); addEventListener('hashchange', shut);
const door = window.SeoksDoor.keep({ open: () => load(), paint(s, say, busy) {
  $('#app').hidden = true; $('#gate').hidden = false; $('#gate label').hidden = $('#pw').hidden = !!busy; $('#pw').required = !busy;
  $('#how').innerHTML = busy; $('#how').hidden = !busy; $('#gate button').textContent = busy ? '지금 다시 열기' : '열기'; $('#gmsg').textContent = say;
  if (s === 'soon') { $('#gate label').hidden = $('#pw').hidden = $('#gate button').hidden = true; $('#how').hidden = false; $('#how').textContent = '첫 호를 만들고 있습니다. 1월 1일 아침 7시에 열립니다.'; }
} });
async function load() {
  if (window.DAILY) { if (!window.DAILY_READ) { SAY = {}; OPEN = false; } NEW = window.DAILY; return show(NEW); }   // DAILY_READ는 읽기만 하는 한 장(preview.py --one)
  if (ASK) { try { const r = await fetch('/api/radar/daily/past/' + encodeURIComponent(ASK), { cache: 'no-store', signal: AbortSignal.timeout(20000) }), j = r.ok ? await r.json() : null; if (j?.daily?.date === ASK) { OLD = true; SAY = OPEN = null; return show(j.daily); } } catch { if (navigator.onLine === false) return door.at('net'); }
    return location.replace('/daily/'); }   // 없는 날짜이거나 서버가 지난 호를 못 주면 새 호로
  let r; try { r = await fetch('/api/radar/daily', { cache: 'no-store', signal: AbortSignal.timeout(20000) }); } catch { return door.at(navigator.onLine === false ? 'net' : 'busy'); }
  if (r.status === 401) return door.at('lock');   // 서버가 옛 코드일 때
  const j = await r.json().catch(() => null);
  if (j?.soon) return door.at('soon');
  if (!r.ok || !j?.daily) return door.at('busy');
  $('#pw').value = ''; SAY = j.say || (j.mine ? {} : null); OPEN = j.open ?? null; NEW = j.daily; show(NEW);
  if (location.hash === '#login' && !SAY) door.at('lock');
}
$('#gate').addEventListener('submit', async x => { x.preventDefault(); const b = $('#gate button'); b.disabled = true; await door.push($('#pw').value); b.disabled = false; });
addEventListener('hashchange', () => location.hash === '#login' && !SAY && D ? door.at('lock') : ($('#app').hidden && D && ($('#gate').hidden = true, $('#app').hidden = false), go()));
load();
/* 열어 둔 채 다음 날이 되면 새 판을 저절로 받는다 */
const busy = () => writing > 0 || !!$('.say form:not([hidden])') || !!$('.say textarea')?.value;   // 고칠 곳을 적는 중에는 판을 바꾸지 않는다
document.addEventListener('visibilitychange', async () => { if (document.hidden || !D || OLD || window.DAILY || busy() || !$('#gate').hidden) return; const was0 = D, sends0 = sends; try { const r = await fetch('/api/radar/daily', { cache: 'no-store' }); if (!r.ok) return; const j = await r.json(); if (!j?.daily || D !== was0 || sends !== sends0 || OLD || busy() || !$('#gate').hidden) return; const say = j.say || (j.mine ? {} : null), open = j.open ?? null; if (JSON.stringify([j.daily, say, open]) === JSON.stringify([D, SAY, OPEN])) return; if (j.daily.date !== D.date) at = null; SAY = say; OPEN = open; NEW = j.daily; show(NEW); } catch { /* 다음에 볼 때 다시 */ } });
})();
