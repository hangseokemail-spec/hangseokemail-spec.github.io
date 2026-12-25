{
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)], main = $('#main'), deep = $('#deep');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const usd = v => v == null ? '' : '$' + (v < 1000 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US')), num = v => Math.round(v).toLocaleString('en-US');
const pct = (v, d = 1) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v * 100).toFixed(d) + '%', pt = v => Math.round(v), day = s => { const [, m, d] = s.split('-'); return `${+m}월 ${+d}일` };
const json = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(u + ' ' + r.status); return r.json() });
const SAY = {buy: '사세요', wait: '기다리세요', avoid: '사지 마세요', sell: '파세요', trim: '일부만 파세요', hold: '계속 가져가세요', check: '확인 중'};
const CO = {buy: '사세요', wait: '기다리세요', avoid: '사지 마세요', hold: '그대로 두세요', trim: '일부 파세요', sell: '파세요', check: '확인 중'}, CH = {buy: '사도 됨', wait: '기다리기', avoid: '사지 않기', hold: '보유', trim: '일부 팔기', sell: '팔 때'}, V = ['buy', 'wait', 'avoid'];
const SEG = {up: '#c4261d', bottom: '#e59a3f', hold: '#9b958c', deadcat: '#7fb0e0', down: '#1d4f9f'}, SN = {up: '상승', bottom: '바닥', hold: '보류', deadcat: '헛반등', down: '하락'};
let J, Q = {}, at = 0;                                     // 장중 재료(live.json), 받은 시세, 시세의 시각(초). 계산은 live.js
let B, M, X, by, own = false, S = {sort: {k: 'v', d: 1}, set: 'all', cell: null, tab: null, p: 0}, eyes = [];

/* 사파리는 여는 따옴표와 괄호 뒤, 소수점 앞뒤에서도 줄을 바꾼다("를 통과하면 " / 사세요"로"). 그런 낱말은 한 덩어리로 묶는다. 넣자마자 묶어야 글자 맞춤(textfit)이 묶인 채로 줄을 나눈다 */
const GLUE = /\S*(?:[("]\S|\S[)"]|\d\.\d|\d%[가-힣])\S*/g, glue = root => {
  const w = document.createTreeWalker(root, 4), N = []; while (w.nextNode()) N.push(w.currentNode);
  for (const n of N) {
    if (n.data.search(GLUE) < 0 || n.parentElement?.closest('.nb,.nw,tf-l,svg,script,style,.tabs,.skc,.lead h1') || /flex|grid/.test(getComputedStyle(n.parentElement).display)) continue;   // 나란히 놓는 칸에 묶음이 끼면 자리가 하나 더 생긴다
    const f = document.createDocumentFragment(); let at = 0;
    for (const m of n.data.matchAll(GLUE)) for (const [s, i] of m[0].length < 17 ? [[m[0], m.index]] : [...m[0].matchAll(/[("]\S{1,8}/g)].map(q => [q[0], m.index + q.index])) {
      const b = document.createElement('tf-n'); b.className = 'nb'; b.textContent = s; f.append(n.data.slice(at, i), b); at = i + s.length }
    f.append(n.data.slice(at)); n.replaceWith(f);
  }
};
new MutationObserver(L => { for (const m of L) for (const e of m.addedNodes) if (e.nodeType === 1 && e.isConnected && !/^TF-/.test(e.tagName) && !e.classList.contains('nb')) glue(e) }).observe(main, {childList: true, subtree: true});

/* 들어갈 만큼만 보이고 나머지는 쪽 넘김 */
const watch = (el, f) => { const o = new ResizeObserver(f); o.observe(el); eyes.push([el, o]) }, sweep = () => { eyes = eyes.filter(([e, o]) => e.isConnected || o.disconnect()) };
const pages = (box, items, h, tail) => {   // tail: 짧은 목록 아래 남는 줄을 채울 것. 줄 수를 받아 그만큼 돌려준다. 어느 탭이든 같은 자리에서 끝나게 줄 높이를 고르게 늘린다
  let p = S.p, was = '';
  const lay = () => {
    const H = box.clientHeight, all = Math.floor(H / h) >= items.length, per = Math.max(1, Math.floor((all ? H : H - 50) / h)), n = Math.max(1, Math.ceil(items.length / per)); p = Math.min(p, n - 1);
    S.p = p; const key = [per, p, Math.round(H)].join(); if (key === was) return; was = key;
    const spare = all && tail ? per - items.length : 0, L = spare > 1 ? [...items, ...tail(spare)] : items.slice(p * per, (p + 1) * per);
    box.innerHTML = `<div class="pg" style="grid-auto-rows:${n > 1 || L.length >= per - 1 ? Math.min((n > 1 ? H - 50 : H) / (n > 1 ? per : L.length), h * 1.5) : h}px">${L.join('')}</div>${n > 1 ? `<div class="pn"><button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span>${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button></div>` : ''}`;
    $$('.pn button', box).forEach(b => b.onclick = () => { p += +b.dataset.g; lay() });
  };
  watch(box, lay);
};

/* 가장 가까운 두 선이 하루 마감으로 바뀌나, 이틀을 이어야 하나 */
const twice = () => { const s = d => [...M.flips].filter(f => f.side === d).sort((a, b) => Math.abs(a.price - M.price.close) - Math.abs(b.price - M.price.close))[0]?.days; const u = s('위'), l = s('아래'); return u === 2 && l === 2 ? '이틀 연속 마감할 때' : u === 2 ? '위는 이틀 연속 마감할 때' : l === 2 ? '아래는 이틀 연속 마감할 때' : '하루 마감으로도' };
/* 시장의 자: 어느 값에서 답이 바뀌나 */
const ruler = (svg, small) => {
  const draw = () => {
    const w = svg.clientWidth, P = M.price, L = [...M.flips].sort((a, b) => a.price - b.price), lo = Math.min(P.trough, L[0].price) * .985, hi = P.peak * 1.012, x = v => (v - lo) / (hi - lo) * w, y = small ? 42 : 34;
    const dn = L.filter(f => f.side === '아래'), up = L.filter(f => f.side === '위'), cut = [lo, ...L.map(f => f.price), hi], id = [...dn.map(f => f.id), M.id, ...up.map(f => f.id)];
    let h = id.map((k, i) => { const a = x(cut[i]), b = x(cut[i + 1]); return `<rect x="${a}" y="${y}" width="${b - a}" height="28" fill="${SEG[k]}"/>${b - a > 44 && k !== M.id ? `<text x="${(a + b) / 2}" y="${y + 19}" text-anchor="middle" style="font-weight:700;fill:${k === 'up' || k === 'down' ? '#fff' : '#121516'}">${SN[k]}</text>` : ''}` }).join('');
    const n = x(P.close), lb = [dn.at(-1), up[0]];
    h += lb.map((f, i) => `<text x="${x(f.price)}" y="${y + 47}" text-anchor="${i ? 'start' : 'end'}" dx="${i ? -8 : 8}">${num(f.price)} <tspan class="d">${pct(f.price / P.close - 1)}</tspan></text>`).join('');
    h += `<path d="M${n} ${y + 31}v-37" stroke="var(--ink)" stroke-width="3"/><text x="${n}" y="${y - 13}" text-anchor="middle" style="font-weight:800;font-size:16px">지금 ${num(P.close)} · ${SN[M.id]}</text>`;
    svg.innerHTML = h;
  };
  watch(svg, draw);
};

/* 첫 화면 */
const PN = {f: '펀더멘털', n: '성장·이익률', t: '기술적 분석', m: '매크로'};
/* 순위는 비중이 있는 점수로만 세운다(12/25부터 펀더멘털과 성장·이익률). 옛 점수판이 남아 있어도 그 비중대로 보인다 */
const WK = () => ['f', 'n', 't', 'm'].filter(k => B.weights[k]), blend = s => Math.floor(WK().reduce((a, k) => a + B.weights[k] * s[k], 0) * 10 + .5 + 1e-9) / 10;
/* 차트는 순위에 들지 않으므로 목록과 표에서는 점수나 '사도 됨' 대신 흐름만 말한다 */
const FL = {buy: '상승세', wait: '확인 중', avoid: '꺾임', hold: '유지', sell: '꺾임'};
const app = (k, a, p, v) => `<span class="ap ${k} ${a}" title="${PN[k]}: ${(k === 'f' ? CO : CH)[a] ?? '답 없음'}"><em>${k === 't' ? `<s>차트</s> ${FL[a] ?? ''}` : `<s>${PN[k]}</s> ${pt(p)}점`}</em><b>${v}</b></span>`;
const yr1 = v => v == null ? '모름' : pct(v), yr = v => v == null ? '모름' : pct(v, 0), fall = v => v == null ? '모름' : pt(v * 100) + '%';
const wild = r => X[r.t].dr > M.base;
const risky = r => r.buy.a === 'buy' && r.c === 'avoid';
/* 차트는 답도 순위도 바꾸지 않고 어떻게 옮길지만 정한다(core/pb/council.py how와 같은 규칙, 같은 말. 근거는 core/pb/BLEND.md) */
const split = r => r.c === 'avoid' && wild(r), HOW = {once: '한 번에 사도 됩니다', split: '두 번에 나눠 사세요', now: '미루지 말고 파세요', cut: '미루지 말고 줄이세요'}, REST = '그때 "사지 마세요"이거나 회사가 나빠졌거나 시장이 막으면 멈춥니다. 조금 올라 "기다리세요"가 된 것은 괜찮습니다.', TRIM = '회사 판단은 일부만입니다. 다만 남는 몫이 계좌의 10%가 안 되면 비중 원칙에 따라 모두 파세요.', FULL = '다 샀을 때 계좌의 10% 이상';
/* 줄 세우기: 머리를 누르면 그 값으로, 한 번 더 누르면 거꾸로 */
const KEYS = [['n', '회사 이름', '회사', -1], ['er', '기대 연수익', '기대', 1], ['dr', '급락 비율', '급락', 1], ['chg', '하루 등락', '등락', 1], ['v', '종합 점수', '점수', 1]];
const val = (k, side) => r => k === 'er' || k === 'dr' ? X[r.t][k] : k === 'v' ? r[side].v : k === 'n' ? r.n : k === 'gap' ? gap(r) : r.chg;
const order = (L, side) => { const {k, d} = S.sort, f = val(k, side); return [...L].sort((x, y) => { const a = f(x), b = f(y); return a == null || b == null ? (a == null) - (b == null) : (k === 'n' ? a.localeCompare(b, 'ko') * -d : k === 'v' ? (x[side].rank - y[side].rank) * d : (b - a) * d) || x[side].rank - y[side].rank }) };
/* "기다리세요"는 무엇을 기다리는지로 나눠 말한다(12/24 아스트라와 협의, call/wait/). 판정의 선은 그대로이고 말만 다르다.
   이유는 펀더멘털의 why: price 가격, moat 두 AI의 어닝콜 확인, quality 매출·이익률·현금 항목 */
const WAITS = {price: ['가격을 기다리세요', '가격 기다림'], moat: ['어닝콜을 기다리세요', '어닝콜 기다림'], quality: ['실적을 기다리세요', '실적 기다림']};
const why = r => r.buy.a === 'wait' && WAITS[r.w] ? r.w : null, word = (r, side) => side === 'buy' && why(r) ? WAITS[why(r)][0] : SAY[r[side].a];
const gap = r => r.odd || !X[r.t].at ? null : X[r.t].at / r.px - 1, less = r => `${(-gap(r) * 100).toFixed(1)}%`;
/* 다음 실적 발표: 회사가 확정하지 않은 날은 '2월 초쯤'으로만 적는다(펀더멘털 스레드) */
const report = r => { const o = (r.buy.next || []).find(q => q.by); if (!o) return '다음 실적 발표'; const [, m, d] = o.by.split('-').map(Number); return /예상/.test(o.what) ? `${m}월 ${d <= 10 ? '초' : d <= 20 ? '중순' : '말'}쯤 나올 실적` : `${m}월 ${d}일 실적` };
/* 기대 수익이 이쯤이던 '기다리세요'가 1년 안에 한 번이라도 '사세요'가 된 비율과 건수. 2012~2023년 판정 기록에서 답의 바뀜만 셈(call/wait/turn.py). 두 AI의 확인은 그때 없었다 */
const TURN = [[.07, 4, 1552], [.075, 8, 1570], [.08, 14, 1240], [.085, 26, 975], [.09, 41, 731]];
const snag = r => { const s = X[r.t].gd[4][1]; return /고점/.test(s) ? '이익률이 고점일 수 있음' : /일회성/.test(s) ? '일회성 손익이 섞임' : /이익률/.test(s) ? '이익률이 떨어짐' : /매출/.test(s) ? '매출이 줄어듦' : /빚|갚/.test(s) ? '빚 갚을 돈이 모자람' : /현금/.test(s) ? '현금이 덜 들어옴' : '실적 확인 필요' };
const unread = r => ['none', 'old'].includes(r.mk);
const row = (side, far, need) => (r, i) => { const x = r[side], e = X[r.t]; return `<a class="row ${x.a}" href="#${esc(r.t)}"><i class="rk">${i + 1}</i><span class="nm"><b>${esc(r.n)}</b><small class="${need ? 'need' : side === 'buy' && r.buy.a === 'buy' && (wild(r) || risky(r)) ? 'r' : ''}">${need ? esc(need) : x.soon ? `마감하면 ${SAY[x.soon]}` : side === 'sell' ? `${esc(r.t)} · ${SAY[x.a]}` : r.buy.a === 'buy' && split(r) ? '나눠 사기' : r.buy.a === 'buy' && wild(r) ? '급락 위험 높은 편' : risky(r) ? '차트가 꺾임' : r.mt ? esc(r.ms || '더 확인') : why(r) === 'quality' ? esc(snag(r)) : esc(r.t)}${r.est ? ' · 추정' : ''}${r.nq ? ' · 앞 분기' : ''}</small></span>${app('f', side === 'buy' ? e.fe : e.fh, x.s.f, yr1(e.er))}${app('t', side === 'buy' ? r.c : e.th, x.s.t, fall(e.dr))}<span class="pr">${far ? `${gap(r) == null ? '확인 중' : less(r) + ' 내려야'}<small>${gap(r) == null ? '살 가격' : usd(X[r.t].at)}</small>` : `${usd(r.px)}<small class="${r.chg > 0 ? 'up' : 'dn'}">${r.chg == null ? '' : pct(r.chg)}</small>`}</span><b class="sc">${pt(x.v)}</b></a>` };
/* 짧은 목록 아래 남는 줄을 제목 하나와 회사로 채운다 */
const more = (head, note, L, f) => n => L.length ? [`<h3 class="nx">${head}<small>${note}</small></h3>`, ...L.slice(0, n - 1).map(f)] : [];
/* "사세요" 아래 남는 자리: 순위가 앞선 "기다리세요"와 무엇이 채워져야 사는지 */
const lack = r => why(r) === 'price' ? `${usd(X[r.t].at)}까지 내려와야 함` : why(r) === 'moat' ? r.ms || '두 AI가 아직 읽지 않음' : snag(r);
const nextUp = R => { const L = R.filter(r => r.buy.a === 'wait' && why(r) && !(why(r) === 'price' && gap(r) == null)).sort((x, y) => x.buy.rank - y.buy.rank); return more('다음 차례', '아직 사지 마세요. 이름 아래가 아직 모자란 점입니다', L, (r, i) => row('buy', false, lack(r))(r, i)) };
const odds = p => p < .01 ? '1% 미만' : pt(p * 100) + '%';
const trig = (o, name = '') => `${name}<span class="w"><b>${o.by ? day(o.by) : esc(o.what)}</b><small>${o.by ? esc(o.what) : o.gap == null ? '' : `지금에서 ${pct(o.gap)}`}</small></span><span class="pb">${o.p == null ? '' : `<em>${odds(o.p)}</em><u><i style="width:${o.p * 100}%"></i></u>`}</span><p>${esc(o.then)}</p>`;
const flip = r => (r.buy.next || []).find(o => o.p >= .5 && (o.k === 'answer' || o.k === 'risk' && r.buy.a === 'buy'));
const share = () => WK().map(k => `<span class="${k}" style="flex:${B.weights[k]}">${PN[k]}<b>${pt(B.weights[k] * 100)}%</b></span>`).join('');
const sum1 = r => `${esc(r.n)} <b>${pt(r.buy.v)}점</b> = ${WK().map(k => `${pt(r.buy.s[k])}×${pt(B.weights[k] * 100)}%`).join(' + ')}`;
const home = () => {
  document.title = '석스 콜';
  const R0 = B.rows, F = [['all', 'S&P 500'], ['ndx100', '나스닥100'], ['top200', '시총 200위'], ['top50', '시총 50위']]; let back = true;   // 회사를 보고 돌아오면 보던 쪽 그대로
  const draw = () => {
    const ok = B.sets[S.set] && new Set(B.sets[S.set]), R = R0.filter(r => !ok || ok.has(r.t)), buy = R.filter(r => r.buy.a === 'buy'), risk = buy.filter(wild).length, near = R.filter(r => r.mt && r.buy.a === 'wait').sort((x, y) => x.buy.rank - y.buy.rank), unseen = near.filter(unread), failed = near.filter(r => !unread(r));
    const cells = V.map(f => V.map(c => R.filter(r => X[r.t].fe === f && r.c === c)));
    main.innerHTML = `<section class="call"><div class="lead"><h1 class="buy">사세요 ${buy.length}곳${risk ? `, <span class="avoid"><button type="button" id="risk">그중 ${risk}곳은 급락 위험이 높습니다</button></span>` : near.length ? `, <span class="wait"><button type="button" id="near">${unseen.length ? `아직 읽지 않음 ${unseen.length}곳` : `통과 못 함 ${failed.length}곳`}</button></span>` : ''}</h1>
      <p><b>${M.entry === 'wait' ? buy.length ? '시장은 기다릴 때지만 답은 그대로입니다.' : '시장 전체로는 기다릴 때입니다.' : M.entry === 'buy' ? '시장 전체로도 사도 될 때입니다.' : '시장 전체로는 사지 않을 때입니다.'}</b> 사세요는 가격이 맞고 두 AI가 어닝콜을 읽고 탄탄하다고 본 회사입니다. <button type="button" data-trust>믿어도 되나</button> <span class="wd">이미 가진 주식은 <button type="button" id="mine">팔 때인 ${R.filter(r => ['sell', 'trim'].includes(r.sell.a)).length}곳</button>만 확인하세요.</span></p></div>
      <div class="two"><div class="left"><div><h2>시장은 어디서 바뀌나 <small class="tw">${twice()}</small><a href="#market">매크로 화면 ›</a></h2><svg class="rul" role="img" aria-label="S&P 500 ${num(M.price.close)}"></svg></div>
        <div class="mix"><h2>${B.weights.n ? '순위를 정하는 두 점수' : '종합 점수 = 세 점수의 평균'} <button type="button" data-trust>비율의 근거 ›</button></h2><div class="bar">${share()}</div><p>${B.weights.n ? '차트는 <b>나눠 살지</b>, 매크로는 <b>큰 하락장에 멈출지</b>를 정합니다.' : sum1(buy[0] ?? R[0] ?? R0[0])}</p></div>
        <div class="map"><h2>펀더멘털과 차트를 겹쳐 보면 <small class="nw">눌러서 보기</small></h2><div class="grid"><span class="band top">기술적 분석</span><span class="band side">펀더멘털</span><span class="gap"></span>${V.map((c, j) => `<span class="h ${c}" style="grid-area:2/${j + 3}">${FL[c]}</span>`).join('')}${V.map((f, i) => `<span class="h v ${f}" style="grid-area:${i + 3}/2">${CO[f]}</span>` + V.map((c, j) => `<button type="button" style="grid-area:${i + 3}/${j + 3}" data-c="${f},${c}" aria-pressed="${S.cell === f + ',' + c}" aria-label="펀더멘털 ${CO[f]}, 차트 ${FL[c]}: ${cells[i][j].length}곳"><b>${cells[i][j].length}</b><span class="dots">${cells[i][j].map(r => `<i class="${r.buy.a}"></i>`).join('')}</span></button>`).join('')).join('')}</div></div></div>
      <div class="right"><div class="tabs" role="tablist"></div><div class="filt" role="group" aria-label="범위"></div><div class="sorts" role="group" aria-label="줄 세우기" hidden></div><div class="fill"></div></div></div></section>`;
    ruler($('.rul')); $('#mine').onclick = () => { S.cell = null; S.tab = T.length - 1; draw() }; $('#near')?.addEventListener('click', () => { S.cell = null; S.tab = 2; draw() });
    const most = Math.max(1, ...cells.flat().map(a => a.length)); watch($('.grid'), () => { const d = $('.dots'), w = d.clientWidth, h = d.clientHeight; let z = 16; const g = () => z < 8 ? 1.5 : 3; while (z > 2 && Math.floor((w + g()) / (z + g())) * Math.floor((h + g()) / (z + g())) < most) z -= .5; $('.grid').style.setProperty('--z', z + 'px'); $('.grid').style.setProperty('--g', g() + 'px') });
    const by1 = (side, ...a) => R.filter(r => a.includes(r[side].a)).sort((x, y) => x[side].rank - y[side].rank), soon = R.flatMap(r => { const o = flip(r); return o ? [[o, r]] : [] }).sort((a, b) => b[0].p - a[0].p);
    const by2 = k => by1('buy', 'wait').filter(r => why(r) === k), rest = by1('buy', 'wait').filter(r => !why(r));
    let T = [['사세요', by1('buy', 'buy'), 'buy', row('buy')], ...['price', 'moat', 'quality'].map(k => [WAITS[k][1], by2(k), 'buy', row('buy', k === 'price'), 62, k === 'price']), ...(rest.length ? [['기다리세요', rest, 'buy', row('buy')]] : []), ['사지 마세요', by1('buy', 'avoid'), 'buy', row('buy', true), 62, true], ['팔 때', by1('sell', 'sell', 'trim'), 'sell', row('sell')]];
    /* 좁은 범위에서 목록이 짧을 때 이어 보일 S&P 500의 같은 답 */
    const all = (name, side) => R0.filter(r => side === 'sell' ? ['sell', 'trim'].includes(r.sell.a) : name === SAY.avoid ? r.buy.a === 'avoid' : name === WAITS[why(r)]?.[1]);
    if (S.cell === 'wild') T = [['사세요, 급락 위험 높은 편', by1('buy', 'buy').filter(wild), 'buy', row('buy')]];
    else if (S.cell) { const [f, c] = S.cell.split(','); T = [[`펀더멘털 ${CO[f]}, 차트 ${FL[c]}`, cells[V.indexOf(f)][V.indexOf(c)].sort((x, y) => x.buy.rank - y.buy.rank), 'buy', row('buy')]] }
    const open = i => {
      if (!back) S.p = 0; back = false;
      if (!S.cell) S.tab = i; const [, L0, note, f, h = 62, far] = T[i], side = L0 && (note === 'buy' || note === 'sell') && note; if (far && S.sort.k === 'v') S.sort = {k: 'gap', d: 1}; else if (!far && S.sort.k === 'gap') S.sort = {k: 'v', d: 1}; const L = side ? order(L0, side) : L0;
      $('.tabs').innerHTML = T.map(([n, l], j) => `<button type="button" role="tab" aria-selected="${j === i}" data-i="${j}">${n === '사지 마세요' || / 기다림$/.test(n) ? `<span class="wd">${n}</span><span class="sh">${n === '사지 마세요' ? '사지 마요' : n.replace(' 기다림', '')}</span>` : n}${l ? `<small>${l.length}</small>` : ''}</button>`).join('');
      $('.filt').innerHTML = F.map(([k, n]) => `<button type="button" data-f="${k}" aria-pressed="${k === S.set}">${n}</button>`).join('') + (S.cell ? '<button type="button" class="x" id="clear" aria-label="전체로"><span class="wd">전체로 </span>✕</button>' : '') + `<p>${side ? '제목을 누르면 순서가 바뀝니다' : note ?? ''}</p>`;
      const so = $('.sorts'); $('.right').classList.toggle('far', !!far); so.hidden = !side || !L.length; so.innerHTML = '<i></i>' + KEYS.map(q => far && q[0] === 'chg' ? ['gap', '살 가격까지', '살 가격', 1] : q).map(([k, n, m]) => { const on = S.sort.k === k; return `<button type="button" data-k="${k}" aria-pressed="${on}" aria-label="${n}, ${on ? (S.sort.d > 0 ? '내림차순' : '오름차순') : '눌러서 줄 세우기'}"><span class="wd">${n}</span><span class="sh">${m}</span><u>${on ? (S.sort.d > 0 ? '▼' : '▲') : '↕'}</u></button>` }).join('');
      $$('.sorts button').forEach(b => b.onclick = () => { const k = b.dataset.k; S.sort = {k, d: S.sort.k === k ? -S.sort.d : (KEYS.find(q => q[0] === k) ?? [, , , 1])[3]}; open(i) });
      $$('.tabs button').forEach(b => b.onclick = () => open(+b.dataset.i)); $$('.filt [data-f]').forEach(b => b.onclick = () => { S.set = b.dataset.f; draw() }); $('#clear') && ($('#clear').onclick = () => { S.cell = null; draw() });
      const old = $('.fill'), box = old.cloneNode(false); old.replaceWith(box); sweep();
      const tail = S.cell ? null : i === 0 ? nextUp(R) : ok && side ? more(`${F.find(q => q[0] === S.set)[1]} 밖에서는`, `S&P 500의 나머지에서 같은 답을 받은 곳`, order(all(T[i][0], side).filter(r => !ok.has(r.t)), side), f) : null;
      L ? L.length ? pages(box, L.map(f), h, tail) : (box.innerHTML = `<p class="none-yet">${!S.cell && i === 0 && near.length ? `지금은 없습니다. 클로드와 아스트라가 어닝콜을 따로 읽고 둘 다 탄탄하다고 본 회사에만 "사세요"라고 답합니다. 가격이 맞는 ${near.length}곳 가운데 ${unseen.length}곳은 아직 읽지 않았고, ${failed.length}곳은 읽었지만 통과하지 못했습니다.` : '이 범위에는 해당하는 회사가 없습니다.'}</p><div class="rest"></div>`, box.classList.add('mixed'), tail && pages($('.rest', box), [], h, tail)) : box.innerHTML = '<p class="none-yet">답이 바뀐 회사, 차트가 새로 꺾이거나 살아난 회사만 모읍니다. 날마다의 기록이 12월 21일 종가부터라, 다음 종가가 나오면 채워집니다.</p>';
    };
    open(S.cell ? 0 : S.tab ??= buy.length || !near.length ? 0 : 1);
    $$('.grid button').forEach(b => b.onclick = () => { S.cell = S.cell === b.dataset.c ? null : b.dataset.c; draw() }); $('#risk') && ($('#risk').onclick = () => { S.cell = S.cell === 'wild' ? null : 'wild'; draw() });
  };
  draw();
};

/* 회사 한 장: 답, 답이 바뀌는 조건, 세 앱의 답을 나란히 */
const valueFig = (el, t, r, e) => {
  const k = {PBR: 'pb', PSR: 'ps'}[e.tx[3]?.[1].slice(0, 3)] ?? 'pe', N = {pe: 'PER', pb: 'PBR', ps: 'PSR'}[k];
  const short = s => s.replace('매출이 앞으로 5년 해마다', '매출 5년간 해마다').replace(' 늘 것으로 추정', ' 증가(추정)').replace('이 회사의 과거에서', '과거에서').replace(/, \d+개는 자료 없음/, '');
  el.innerHTML = `<p class="at"><span>지금 <b>${usd(r.px)}</b></span>${r.odd ? '<span>살 만한 가격 <b>확인 중</b></span>' : e.at ? `<span>${r.buy.a === 'buy' ? '살 가격' : '가격이 맞는 선'} <b class="${r.px <= e.at ? 'buy' : 'avoid'}">$${num(e.at)} 아래</b></span>` : ''}</p><p class="bn"></p><div class="bd"><svg role="img" aria-label="${N} 밴드 차트"></svg></div><ul>${[...e.tx.slice(1), ['기준', e.up]].map(([a, b]) => `<li><i>${a}</i><span>${esc(short(b))}</span></li>`).join('')}</ul>`;
  json(`/fund/band/${encodeURIComponent(t)}.json`).then(J => {
    if (!el.isConnected) return; const q = J[k], x = v => v >= 100 ? Math.round(v) : v.toFixed(1);
    if (!q) throw 0;
    $('.bn', el).innerHTML = `<b>${N} 밴드</b> 지금 ${q.now ? x(q.now) + '배' : '적자'}${q.med ? `, 과거 가운데 값 ${x(q.med)}배` : ''}`;
    const box = $('.bd', el), svg = $('svg', box); watch(box, () => { const ok = box.clientWidth > 120 && box.clientHeight > 70; svg.style.display = ok ? '' : 'none'; if (ok) Band.draw(svg, box.clientWidth, box.clientHeight, J, k) });   // 자리가 줄면 앞서 크게 그린 그림이 글 위로 넘치지 않게 지운다
  }).catch(() => { if (el.isConnected) $('.bn', el).textContent = `${N} 기록이 짧거나 적자라 밴드를 그리지 못합니다` });
};
/* 회사 화면의 세 단계(12/24 석스님 "전달하려는 메시지가 있고, 받아들일 수 있게 풀어 주고, 믿을 수 있게 논리를 제공하고"):
   왜 이 답인가 → 언제 바뀌나(공개 앱과 같은 코드 turn.js) → 어디까지 믿어도 되나. 시험에서 통과한 것과 통과하지 못한 것을 나란히 둔다 */
const GRADE = {good: '좋음', mid: '보통', bad: '나쁨', mix: '엇갈림'};
const LEAD = {check: r => esc(r.hc), buy: () => '연 9%를 기대할 수 있는 가격이고, 두 AI가 모두 탄탄한 회사로 봤습니다.', hold: () => '미리 정해 둔 파는 조건에 닿지 않았습니다. 아래 등급은 새로 산다고 볼 때의 것입니다.', trim: () => '미리 정해 둔 파는 조건에 닿았습니다. 이 가격에서는 앞으로 벌 것이 너무 적습니다.', sell: () => '미리 정해 둔 파는 조건에 닿았습니다.',
  wait: (r, x) => r.mt ? '가격은 맞지만, 두 AI가 모두 탄탄하다고 볼 때까지 기다립니다.' : X[r.t].er >= .09 ? '가격은 맞지만, 실적에서 걸린 항목이 풀릴 때까지 기다립니다.' : '연 9%를 기대할 수 있는 가격까지 아직 내려오지 않았습니다.', avoid: r => X[r.t].er >= .09 ? '기대 수익은 괜찮지만, 실적이 살 기준에 못 미칩니다.' : '이 가격에 사서는 기준인 연 9%를 벌기 어렵습니다.'};
/* 새 분기 실적이 나왔지만 답은 앞 분기로 낸 회사(board.json의 nq). core/pb/render.py의 late와 같은 말 */
const late = ([d, e]) => `${+d.slice(5, 7)}월 ${+d.slice(8)}일에 새 분기 실적이 나왔지만 이 답에는 아직 들어 있지 않습니다. ${+e.slice(5, 7)}월까지의 실적으로 계산한 답입니다.`;
const whyBox = (r, x, e) => `<section class="wy"><h2>${x.a === 'check' ? '왜 아직 답이 없나요?' : `왜 "${word(r, own ? 'sell' : 'buy')}"인가요?`}</h2><p class="stay">${LEAD[x.a](r, x)}</p><ul>${e.gd.map(([g, a, b]) => `<li><em class="${g}">${GRADE[g]}</em><p><b>${esc(a)}</b><small>${esc(b)}</small></p></li>`).join('')}</ul></section>`;
const n100 = v => (v * 100).toFixed(1) + '%';
const trust3 = (r, x, e) => {
  const R = REC, E = R.entry, low = e.er < .05, zone = `기대 수익이 연 5%도 안 되는 비싼 가격에 사면, 3년 뒤 30% 넘게 잃은 일이 두 배 넘게 잦았습니다(${num(R.low.low.n)}번 시험).`, F = R.forecast.find(f => f.h === 3);
  const grow = `매출이 얼마나 늘지에 대한 추정은 3년 뒤에 보면 보통 해마다 ${F.model}%포인트쯤 빗나갔습니다. 지난 성장이 이어진다고 본 것(${F.naive}%포인트)보다는 정확했습니다.`;
  const bars = `<div class="br"><span class="cp">3년 뒤 30% 넘게 잃은 비율</span><span>비싼 가격에 산 때</span><u><i style="width:${R.low.low.big * 1000}%"></i></u><b>${n100(R.low.low.big)}</b><span>나머지</span><u><i style="width:${R.low.other.big * 1000}%"></i></u><b>${n100(R.low.other.big)}</b></div>`;
  const ok = Turn.odd(r) ? ['얼마면 살 만한지', '연 9%를 기대할 수 있는 가격을 계산하면 지금 주가와 너무 멀게 나옵니다. 다시 확인하는 중이라 가격은 적지 않았습니다.', '']
    : own ? (x.a === 'hold' ? ['파는 조건에 닿지 않았다는 데까지', '조건과 지금 숫자는 옆 칸에 있습니다. 새로 사는 답이 나빠도 그것만으로 팔 이유가 되지는 않습니다.', ''] : low ? ['크게 잃는 일이 잦았던 가격이라는 데까지', zone, bars] : ['파는 조건에 닿았다는 데까지', '조건과 지금 숫자는 옆 칸에 있습니다.', ''])
    : x.a === 'buy' || x.a === 'wait' && e.er >= .09 ? ['비싼 가격이 아니라는 데까지', zone + ' 이 회사는 그런 가격이 아닙니다.', bars]
    : x.a === 'avoid' && low ? ['크게 잃는 일이 잦았던 가격이라는 데까지', zone + ' 그래도 열에 아홉은 크게 잃지 않았습니다.', bars] : ['지금 사면 연 9%를 벌기 어렵다는 계산까지', grow, ''];
  const no = own ? ['계속 갖는 것과 파는 것 중 무엇이 나았는지', x.a === 'hold' ? '가진 사람에게 하는 답은 과거 기록으로 시험한 적이 없습니다. 이 답 하나로 결정하지 마세요.' : x.a === 'check' ? '가진 사람에게 하는 답은 과거 기록으로 시험한 적이 없습니다.' : '파는 것이 계속 갖는 것보다 나았는지는 시험하지 못했습니다.' + (x.a === 'trim' ? ' 몇 퍼센트를 팔지도 정하지 못합니다. 다만 남는 몫이 계좌의 10%가 안 되면 비중 원칙에 따라 모두 파세요.' : '')]
    : x.a === 'buy' ? ['다른 회사보다 더 오를지', `"사세요" ${num(E.buy.n)}번 가운데 다른 회사들의 중간보다 나았던 때는 절반(${n100(E.buy.beat)})입니다. 해마다 평균 ${n100(E.buy.ann)}를 벌어 "기다리세요"(${n100(E.wait.ann)})와 비슷했고, 크게 잃은 비율은 ${n100(E.buy.big)}로 더 높았습니다(${n100(E.wait.big)}). 두 AI의 확인은 12월 24일에 시작해 성적이 없습니다.`]
    : x.a === 'wait' ? why(r) === 'price' ? ['기다리면 살 때가 오는지', (([, n, c]) => `기대 수익이 지금 이 회사만큼이던 회사가 1년 안에 "사세요"로 바뀐 일은 100번 중 ${n}번입니다(${num(c)}번 셈). 기다리지 않고 바로 산 경우도 3년 동안 해마다 평균 ${n100(E.wait.ann)}를 벌어 "사세요"(${n100(E.buy.ann)})와 비슷했습니다. 연 9%는 비싸게 사지 않으려고 정한 기준입니다.`)(TURN.find(q => e.er < q[0]) ?? TURN.at(-1))] : ['기다리면 더 버는지', `이 답이 나온 날 바로 산 경우도 3년 동안 해마다 평균 ${n100(E.wait.ann)}를 벌었습니다. "사세요"(${n100(E.buy.ann)})와 비슷합니다. 연 9%는 비싸게 사지 않으려고 정한 기준이고, 지금 사면 손해라는 뜻은 아닙니다.`] : ['앞으로 떨어질지', `"사지 마세요"였던 회사도 3년 동안 해마다 평균 ${n100(E.avoid.ann)}를 벌었습니다. 셋 가운데 가장 낮지만 오른 회사가 더 많았습니다.${low ? '' : ' 크게 잃는 일이 잦았던 가격에도 들지 않습니다.'}`];
  const up = own ? x.a === 'hold' : x.a === 'buy', G = e.gd.filter(g => g[0] === (up ? 'bad' : 'good')).slice(0, 2), con = !own && r.con && x.a === 'buy';
  const anti = con ? ['가장 걱정되는 점', esc(r.con)] : [own ? (up ? '그래도 팔 이유가 있다면' : '그래도 가질 이유가 있다면') : '그래도 살 이유가 있다면', G.length ? G.map(g => `${esc(g[1])}. ${esc(g[2])}.`).join(' ') : '숫자에서는 뚜렷한 것을 찾지 못했습니다.'];
  return `<section class="tr"><h2>이 답을 어디까지 믿어도 되나요?</h2><div><div class="${Turn.odd(r) ? 'no' : 'ok'}"><h3><i>${Turn.odd(r) ? '아직 믿으면 안 되는 것' : '믿어도 되는 것'}</i>${ok[0]}</h3><p>${ok[1]}</p>${ok[2]}</div><div class="no"><h3><i>${own ? '시험하지 못한 것' : '알 수 없는 것'}</i>${no[0]}</h3><p>${no[1]}</p></div><div class="an"><h3><i>반대편 이야기</i>${anti[0]}</h3><p>${anti[1]}</p></div></div><p class="src">${own && !low ? x.a === 'hold' ? '과거 기록으로 시험한 것은 새로 사는 답뿐입니다.' : '' : `처음 보는 회사 ${R.cos}곳의 2012~2023년 기록으로 한 번 시험한 결과입니다. 지금까지 살아남은 회사들이라 실제보다 좋게 나왔을 수 있습니다.`}</p></section>`;
};
/* 값 눈금은 왼쪽, 날짜는 아래, 뜻이 있는 값은 오른쪽에 적는다 */
const steps = (lo, hi, n) => { const r = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(r)), k = [1, 2, 2.5, 5, 10].map(q => q * p).find(q => q >= r), out = []; for (let v = Math.ceil(lo / k) * k; v <= hi; v += k) out.push(+v.toFixed(6)); return out };
const chartFig = (svg, d) => watch(svg, () => {
  if (svg.clientWidth < 120) return; const c = d.c, L = d.L.filter(a => a[0]), H = svg.clientHeight, h = H - 20, v = [...c, ...L.map(a => a[0])], lo = Math.min(...v), hi = Math.max(...v), G = steps(lo, hi, Math.max(2, Math.min(5, Math.round(h / 45)))), f = q => q.toLocaleString('en-US', {maximumFractionDigits: hi < 20 ? 1 : 0}), x0 = Math.max(...G.map(q => f(q).length)) * 8 + 8, w = svg.clientWidth - 92, y = q => 8 + (1 - (q - lo) / (hi - lo)) * (h - 16), x = i => x0 + i / (c.length - 1) * (w - x0);
  if (L[1] && L[0][0] === L[1][0]) L.shift();
  const T = [...L, [c.at(-1), '지금', 'var(--ink)']].map(a => [...a, y(a[0])]).sort((a, b) => a[3] - b[3]); for (let k = 0; k < 9; k++) T.forEach((a, i) => { const p = T[i - 1]; if (p && a[3] - p[3] < 17) { const m = (17 - a[3] + p[3]) / 2; p[3] -= m; a[3] += m } }); const over = Math.max(0, T.at(-1)[3] - h + 5); T.forEach(a => a[3] -= over);
  const E = d.t.map((q, i) => [x(i), +q.slice(5, 7), i]).filter(([, m, i]) => i && d.t[i].slice(0, 7) !== d.t[i - 1].slice(0, 7)), D = E.filter(([a, m], j) => (E.length < 2 || (E.at(-1)[0] - E[0][0]) / (E.length - 1) > 46 || j % 2 === 0) && a < w - 14).map(([a, m]) => [a, m + '월']);
  svg.innerHTML = G.map(q => `<path d="M${x0} ${y(q)}H${w}" stroke="var(--line)"/><text class="d" x="${x0 - 8}" y="${y(q) + 5}" text-anchor="end">${f(q)}</text>`).join('') + D.map(([a, t]) => `<path d="M${a} ${h - 2}v5" stroke="var(--soft)"/><text class="d" x="${a}" y="${H - 2}" text-anchor="middle">${t}</text>`).join('') + L.map(([q, , k]) => `<path d="M${x0} ${y(q)}H${w}" stroke="${k}" stroke-width="2" stroke-dasharray="5 4"/>`).join('') + `<path d="M${c.map((q, i) => x(i).toFixed(1) + ' ' + y(q).toFixed(1)).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2"/><circle cx="${w}" cy="${y(c.at(-1))}" r="4.5" fill="var(--ink)"/>` + T.map(([q, t, k, yy]) => `<text x="${w + 9}" y="${yy + 5}" style="fill:${k};font-weight:700">${t} ${num(q)}</text>`).join('');
});
let pro, side1, spy0, shown; const spy = () => spy0 ??= json('/ta/data/t/SPY.json');
/* 휴대폰의 회사 화면: 줄 가운데가 화면 끝에 걸려 글자가 잘리지 않게, 넘치면 덜 급한 것부터 한 단계씩 줄인다(12/24 석스님 "조심하자 글자 깨지는데") */
let REC; const fit = () => { const c = $('.co'); if (!c) return; c.dataset.k = 0; c.dataset.z = 0; delete c.dataset.tall; const e = $('.wh'); if (innerWidth < 761) return; if (S.pt < 4) for (const k of [1, 2, 3, 0]) { if (!k) { delete c.dataset.tall; break } c.dataset.tall = k; if (e.clientHeight && e.scrollHeight <= e.clientHeight + 1) break } if (c.dataset.tall || !e.clientHeight) return; for (let z = 1; z < 4 && e.scrollHeight > e.clientHeight + 1; z++) c.dataset.z = z };   // 휴대폰에서는 한 쪽을 밀어 읽는다. tall은 세로로 긴 창의 빈 가운데를 채우는 단계다. 1 세 분석의 그림을 글 아래에 모두, 2 그림과 숫자만, 3 그림이 못 들어가면 글을 크게
const stock = (t, tick) => {                               // tick: 시세만 바뀌었을 때. 그림과 고른 탭은 두고 값과 조건만 바꾼다
  const r = by.get(t), e = X[t]; document.title = `${r?.n ?? t} · 석스 콜`;
  if (!r?.buy) { main.innerHTML = `<div class="msg"><h2>${r ? `${esc(r.n)}: 지금은 답을 미룹니다` : `${esc(t)}: 순위에 없는 종목입니다`}</h2><p>${r ? esc(r.later) : 'S&P 500 회사만 순위에 담습니다.'}</p><p><a class="open" style="padding:0 20px;margin-top:16px" href="#chart-${esc(t)}">기술적 분석만 보기</a></p></div>`; return }
  const w0 = B.weights, side = own ? 'sell' : 'buy', x = r[side], fa = own ? held(r, e.fh) : e.fe, ta = own ? e.th : r.c, ma = own ? M.holder : M.entry, warn = !own && r.buy.a === 'buy' && (wild(r) || risky(r));
  const quiet = own ? x.a === 'hold' && ta === 'sell' : ['wait', 'avoid'].includes(x.a) && ta === 'buy';   // 차트의 말과 답이 반대일 때
  const w2 = !own && r.mt ? [unread(r) ? '가격은 맞고 아직 읽지 않은 회사' : '가격은 맞고 더 확인할 회사', esc(r.mt) + (X[r.t].ru ? ` 다시 읽을 때: ${esc(X[r.t].ru)}.` : '')] : warn ? [wild(r) ? '급락 위험 높은 편' : '차트는 꺾였습니다', `이만큼 출렁이는 회사가 석 달 안에 20% 넘게 빠진 비율은 ${fall(e.dr)}, S&P 500 전체는 ${fall(M.base)}입니다.${wild(r) && risky(r) ? ' 차트도 꺾여 있습니다.' : ''}`] : r.est ? ['답과 가격은 추정', '주식 수가 자료마다 달라 추정한 값으로 계산했습니다.'] : quiet ? [own ? '기술적 분석만 보면 팔 때' : '기술적 분석만 보면 살 때', x.why[0]] : null;
  /* 맨 위 오른쪽: 할 일 한 문장과, 답과 반대로 보이는 차트나 위험을 왜 답에 넣지 않았는지 한 줄. 제목을 답과 부딪히는 말로 달지 않는다 */
  const rush = own && ['sell', 'trim'].includes(x.a) && e.fh === 'sell' && r.c === 'avoid', T3 = Turn.turns(r, x), P0 = T3.px[0], go = x.a === 'buy' ? HOW[split(r) ? 'split' : 'once'] : x.a === 'wait' ? '오늘은 사지 마세요' : x.a === 'avoid' ? '살 목록에서 빼 두세요' : x.a === 'hold' ? '팔지 말고 그대로 두세요' : x.a === 'check' ? '팔아야 하는지 다시 확인하고 있습니다' : x.a === 'sell' ? (rush ? HOW.now : '가진 주식을 파세요') : rush ? HOW.cut : '가진 주식의 일부를 줄이세요';
  const dv = e.dr == null ? '' : `이만큼 출렁이던 회사는 석 달 안에 20% 넘게 떨어진 일이 100번 중 ${pt(e.dr * 100)}번이었습니다(큰 회사 전체 ${pt(M.base * 100)}번).`;
  const K = why(r), est = (r.nq ? ` ${late(r.nq)}` : '') + (r.est ? ' 주식 수가 자료마다 달라 추정한 값입니다.' : ''), short = gap(r) < 0 ? `${usd(e.at)}까지 ${less(r)} 더 내려야 살 만한 가격입니다.` : '';
  const todo = K === 'price' ? `${short} 그 가격이 되고 두 AI의 어닝콜 확인을 통과하면 "사세요"로 바뀝니다.${est}` : K === 'moat' ? `가격은 맞습니다. ${esc(r.mt)} ${unread(r) ? '언제 끝날지는 정해지지 않았습니다.' : r.nq ? '새 실적이 들어오면 어닝콜을 다시 읽습니다.' : `${{MO: '임페리얼 인수 조건', NRG: '12월 31일이 기한인 계약 결과'}[r.t] ?? report(r)}이 나온 뒤 어닝콜을 다시 읽습니다.`.replace('실적이 나온', '실적 발표가 나온').replace('나올 실적 발표가 나온', '나올 실적을 본').replace('결과이', '결과가')}${est}` : K === 'quality' ? `${esc(e.gd[4][1])}. ${r.nq ? '' : `${report(r)}에서 다시 봅니다.`}${short ? ` 가격도 ${less(r)} 더 내려야 합니다.` : ''}${est}` : x.a === 'avoid' ? `${r.odd ? '살 만한 가격은 다시 확인하고 있습니다.' : short} 조건이 좋아지면 이 앱이 다시 올립니다.${ta === 'buy' ? ' 차트는 오름세지만, 차트만 보고 사지는 않습니다.' : ''}${est}` : null;
  /* 얼마나, 어떻게: 한 종목은 다 샀을 때 계좌의 10% 이상(12/25 석스님). 나눠 살 때 처음 절반이 그보다 작아 보이는 이유를 같은 줄에 적는다 */
  const lot = split(r) ? `<b>${FULL}</b>급락 위험이 평균보다 높고(100번 중 ${pt(e.dr * 100)}번, 전체 ${pt(M.base * 100)}번) 차트도 꺾여 나눕니다. 10%라면 지금 5%, 두 달 뒤 5%입니다. ${REST}`
    : wild(r) ? `<b>계좌의 10% 이상</b>먼저 확인하세요. ${dv} 큰 하락을 버틸 수 있으면, 차트는 꺾이지 않아 한 번에 사도 됩니다.`
    : `<b>계좌의 10% 이상</b>${P0 && P0.gap > 0 ? `${usd(P0.v)}까지는 "사세요"가 그대로입니다. ` : ''}${risky(r) ? '차트는 하락세지만 기다리지 않습니다. 과거에 차트가 좋아지길 기다린 사람은 1년 뒤 8.9%포인트 덜 벌었습니다.' : dv}`;
  const sold = `${rush ? '실적이 나빠졌고 차트도 꺾였습니다. 과거에 이렇던 43번 중 15번은 석 달 안에 20% 넘게 떨어졌습니다. 횟수가 적어 참고만 하세요. ' : ''}${x.a === 'trim' ? TRIM : ''}`;
  const by1 = !own && todo ? todo : x.a === 'buy' ? lot + est : x.a === 'trim' || x.a === 'sell' ? sold + est : r.est ? '주식 수가 자료마다 달라 추정한 값으로 계산했습니다.' + (r.nq ? ` ${late(r.nq)}` : '') : !own && r.mt ? esc(r.mt) + est : quiet ? (own ? '차트는 하락세지만, 차트만 나쁘다고 팔지는 않습니다.' : '차트는 오름세지만, 비싼 회사를 차트만 보고 사지는 않습니다.') + est : own ? est.trim() : dv + est;
  const ask = (o, l, a) => `<button type="button" data-o="${o ? 1 : ''}" aria-pressed="${own === o}" class="${a}"><span>${l}</span><b>${word(r, o ? 'sell' : 'buy')}${r.est ? '<small> 추정</small>' : ''}</b></button>`;
  S.pt = Math.min(S.pt ?? 0, 4); const sum = `종합 <b>${pt(x.v)}점</b> = ${WK().map(k => `${PN[k]} ${pt(x.s[k])}×${pt(w0[k] * 100)}%`).join(' + ')}${x.a === 'check' ? '' : ` · ${x.a === 'wait' ? '기다리는' : `"${SAY[x.a]}"`} ${B.rows.filter(q => q[side].a === x.a).length}곳 중 ${x.rank}번째`}. 점수는 순서를 매기는 데만 쓰고, 높다고 더 오른다는 뜻은 아닙니다.`;
  const now = {'.id p': `${esc(r.t)} · ${usd(r.px)} ${r.chg == null ? '' : pct(r.chg)}<span class="wt">${r.wd || day(B.asof) + ' 종가'}</span>`,
    '.risk': `<b>${go}</b><span>${x.soon ? `${r.live} "${SAY[x.soon]}"로 바뀝니다. 지금 답은 ${day(J.asof)} 종가로 낸 것입니다.` : by1}</span>`,
    '.wn': `<h2>${x.a === 'check' ? '답은 언제 나오나요?' : `"${word(r, side)}"는 언제 바뀌나요?`}</h2>${Turn.turn(r, x, side)}`};
  if (tick && shown?.t === t && shown.own === own && $('.co')) {
    for (const k in now) if (now[k] !== shown[k] && !$(k + ' details[open]')) { $(k).innerHTML = now[k]; glue($(k)) }
    Object.assign(shown, now); const p = $('#f1 .at b'); if (p) p.textContent = usd(r.px); if (shown.d) { today1(shown.d); pro?.set(shown.d); side1?.set(shown.d) } fit(); return;
  }
  shown = {...now, t, own};
  main.innerHTML = `<section class="co v2" data-p="${S.pt}"><div class="ans ${x.a}"><div class="id"><h1>${esc(r.n)}</h1><p>${now['.id p']}</p></div>
      <div class="who" role="group" aria-label="두 경우의 답">${ask(false, '새로 산다면', r.buy.a)}${ask(true, '이미 갖고 있다면', r.sell.a)}</div><div class="risk">${now['.risk']}</div></div>
    <div class="pt" role="tablist" aria-label="이 회사의 답과 근거">${['<span class="wd">답과 근거</span><span class="sh">왜</span>', '언제 바뀌나', '믿어도 되나', '<span class="wd">세 분석의 </span>그림', '다른 앱<span class="wd">은 이렇게 봅니다</span>'].map((n, i) => `<button type="button" role="tab" aria-selected="${i === S.pt}">${n}</button>`).join('')}</div>
    <div class="wh">${whyBox(r, x, e)}<div class="wr"><section class="wn">${now['.wn']}</section><div class="wf"><h2>최근 주가</h2><div id="f4"></div></div></div>${trust3(r, x, e)}</div>
    <div class="apps"><section class="${fa}"><div class="t"><h2>펀더멘털 <small>${pt(x.s.f)}점<span class="wd"> · 값이 맞나</span></small></h2><span class="pill">${CO[fa]}</span></div><p class="n"><b>${yr(e.er)}</b>해마다 기대되는 수익(추정)</p><div class="fig"><div class="f vf" id="f1"></div></div><p class="ln">${esc(r.say[0])}</p><a class="open" href="#company-${esc(t)}"><span class="wd">이 회사의&nbsp;</span>펀더멘털<span class="wd">&nbsp;자세히</span></a></section>
      <section class="${ta}"><div class="t"><h2>기술적 분석 <small>${pt(x.s.t)}점<span class="wd"> · 나눠 살까</span></small></h2><span class="pill">${FL[ta]}</span></div><p class="n"><b>${fall(e.dr)}</b>석 달 안에 급락한 비율(전체 ${fall(M.base)})</p><div class="fig"><div class="f" id="f2"></div></div><p class="ln">${esc(r.say[1])}</p><a class="open" href="#chart-${esc(t)}"><span class="wd">이 회사의&nbsp;</span>기술적 분석<span class="wd">&nbsp;자세히</span></a></section>
      <section class="${ma}"><div class="t"><h2>매크로 <small>${pt(x.s.m)}점<span class="wd"> · 모든 회사에 같음</span></small></h2><span class="pill">${CH[ma]}</span></div><p class="n"><b>${M.alarm[0]}개</b>경고 ${M.alarm[1]}개 가운데 켜진 수(셋부터 위험)</p><div class="fig"><svg class="f" id="f3"></svg></div><p class="ln">${esc(B.macro.line.replace('데드캣', '헛반등'))}</p><a class="open" href="#market-${esc(t)}">매크로<span class="wd">&nbsp;(시장 전체) 보기</span></a></section><p class="sumline">${sum}</p></div><div class="oth"></div></section>`;
  $$('.who button').forEach(b => b.onclick = () => { own = !!b.dataset.o; stock(t); sweep() });
  valueFig($('#f1'), t, r, e); chartFig($('#f3'), {c: M.chart, t: M.days, L: M.flips.filter((f, i, a) => a.findIndex(g => g.side === f.side) === i).map(f => [f.price, SN[f.id], f.side === '위' ? 'var(--up)' : 'var(--down)'])});
  /* 차트는 두 자리: 세 분석의 그림 안(#f2)과, 오른쪽 칸 아래가 넉넉히 비었을 때 그 자리(#f4) */
  const draw = () => {
    const f2 = $('#f2'), f4 = $('#f4'); $('.wf').classList.toggle('on', innerWidth > 760 && $('.wf').clientHeight >= 210); const on4 = $('.wf.on');
    if (!f2.clientWidth && !on4) return; Promise.all([json(`/ta/data/t/${t}.json`), spy()]).then(([d, S]) => { if (!f2.isConnected) return; pro?.destroy(); side1?.destroy(); pro = side1 = null; today1(d); const v = Q.SPY; if (v && J && L.kind(J, [S.chart.c.at(-1)], v) === 'today') S.chart.today = bar(v); const mk = b => seoksChart(b, d, {size: 'mini', spy: S.chart}); if (f2.clientWidth) pro = mk(f2); if (on4) side1 = mk(f4); if (shown?.t === t) shown.d = d }).catch(e => console.error(e));
  };
  const other = () => { const o = $('.oth'); if (S.pt === 4 && !o.firstChild) Others.show(o, 'pb', t).then(ok => { if (!ok) o.innerHTML = '<p class="none-yet">이 회사를 다룬 다른 앱이 없습니다.</p>' }) };
  draw(); other(); $$('.pt button').forEach((b, i) => b.onclick = () => { S.pt = i; $('.co').dataset.p = i; $$('.pt button').forEach((q, j) => q.setAttribute('aria-selected', j === i)); fit(); draw(); other() });
  document.fonts?.ready.then(fit);
  watch($('.co'), () => { const st = () => [$('.co').dataset.tall, $('.wf').clientHeight >= 210], was = st(); fit(); if (st().join() !== was.join() || $('.wf.on') == null === st()[1]) draw() });
};

/* 미래(시험 중. core/pb/future.py가 날마다 셈한다): 지금 "사세요"를 나쁜 미래에 넣어 보고, 가설과 확률이 있는 회사는 그것까지 섞은 답을 나란히 둔다. 가설이 없는 회사는 없다고 적는다 */
let FU, fp = null, ft = 0;
const future = async () => {
  document.title = '미래 · 석스 콜'; FU ??= await json('future.json'); if (location.hash !== '#future') return;
  const near5 = L => { const S = [...L].sort((a, b) => b.er - a.er), out = []; while (S.length) { const n = S.findIndex(x => S[0].er - x.er > .005); out.push(...S.splice(0, n < 0 ? S.length : n).sort((a, b) => (a.short ?? 0) - (b.short ?? 0))) } return out };   // 기대 수익이 앞, 차이가 0.5%포인트 안이면 미달폭이 작은 쪽(아스트라 Q4)
  const Q = FU.rows.map(x => ({...x, r: by.get(x.t)})).filter(x => x.r?.buy), flip = near5(Q.filter(x => x.entry === 'buy' && x.future)), look = Q.filter(x => x.entry !== 'buy').sort((a, b) => b.er - a.er), R = near5(Q.filter(x => x.entry === 'buy')), ok = R.filter(x => x.er10 >= .09).length;
  const T = [['<span class="wd">AI에 </span>밀릴까', flip], ['회사', R.filter(x => x.kind !== 'bank')], ['은행·보험', R.filter(x => x.kind === 'bank')], ['지켜볼 곳', look]], lo = .03, hi = Math.max(...Q.map(x => x.er)) + .01, X1 = v => (v - lo) / (hi - lo) * 100, p0 = v => (v * 100).toFixed(1) + '%';
  main.innerHTML = `<section class="call fu"><div class="lead"></div>
    <div class="two"><div class="left one1"></div><div class="right"><div class="tabs" role="tablist"></div><div class="fk"></div><div class="fh"><i></i><span>회사</span><span><span class="wd">해마다 기대되는 수익, </span>점선은 9%</span><span class="hv"></span></div><div class="fill"></div></div></div></section>`;
  const when = FU.asof === B.asof ? '' : ` 이 화면의 계산은 ${+FU.asof.slice(5, 7)}월 ${+FU.asof.slice(8)}일 종가 기준입니다.`, TRY = '<b>시험 중이며 기준은 처음 정해 본 숫자입니다.</b>' + when, TWO = '<b>아직 시험 중입니다.</b>' + when, D = v => pt(v) + '달러', BAD = [`가격이 맞는 ${R.length}곳 가운데 <span class="buy"><b>${ok}곳</b></span>만 나쁜 미래에도 버팁니다`, `과거 5년 전망 열 번에 한 번은 매출 성장이 해마다 ${(-FU.bad10.g * 100).toFixed(1)}%포인트 낮고 이익률은 ${pt(-FU.bad10.m * 100)}% 줄었습니다. 그래도 해마다 9%를 버는지 계산했습니다. ${TRY}`];
  const HEAD = [[`AI에 밀릴지 따져 본 ${flip.length}곳은 값은 맞지만 "기다리세요"입니다`, `해자를 가진 회사를 먼저 고르고 그다음 값을 봅니다. 두 AI가 어닝콜을 읽고 모두 더 확인해야 한다고 봤습니다. 2~6월 실적에서 조건을 채우면 바로 사지 않고 두 AI가 다시 읽습니다. 이 기준이 수익을 높인다는 증거는 아직 없습니다. ${TWO}`], BAD, BAD, [`가설을 세우고 지켜볼 ${look.length}곳입니다`, `나쁜 경우까지 대비한 가격도 함께 적었지만 과거에 확인되지 않은 기준이라 참고로만 봅니다. ${TWO}`]];
  const day = d => `${+d.slice(5, 7)}월 ${+d.slice(8)}일`, li = (k, h, a, c, s) => `<li class="${c}"><i>${k}</i><h3>${h}</h3><b>${a}</b><p>${s}</p></li>`;
  const told = x => {   // 가설이 있는 회사: 답이 왜 그대로거나 바뀌는지
    const h = x.h, f = x.future || {a: x.entry}, was = {buy: '사세요', wait: '기다리세요', avoid: '사지 마세요'}, buy = x.entry === 'buy';
    return `<div class="lim two2"><p>${h.w ? '석스 콜 "기다리세요", 가격은 맞음' : `펀더멘털의 답은 "${was[x.entry]}"`}</p><b>${!x.future ? '가격이 맞는 선 없음' : `${x.r.buy.a === 'buy' ? '살 가격' : '가격이 맞는 선'} ${D(f.at)}`}</b><p>${x.future ? `지금 주가는 ${D(x.r.px)}. 나쁜 경우까지 대비하면 <span class="nw">${D(f.px)}(${pt(f.lo)}~${pt(f.hi)})</span>, 아직 시험 중` : '지금처럼 빨리 크는 회사와 닮은 과거가 없습니다'}</p></div>
      <ol class="st">${li(1, '와 있는 미래', `확률 ${pt(h.p * 100)}%`, 'q', esc(h.claim.replace(/\.$/, '')) + (h.past ? `. 비슷한 회사는 과거 100번 중 ${pt(h.past * 100)}번 그랬습니다` : ''))}
      ${li(2, '그렇게 보는 근거', h.pro.date ? day(h.pro.date) : '', '', `${esc(h.pro.text)} ${h.pro.url ? `<a href="${esc(h.pro.url)}" target="_blank" rel="noopener">(${esc(h.pro.src)})</a>` : `(${esc(h.pro.src)})`}`)}
      ${li(3, '가장 걱정되는 점', '', '', esc(h.con))}
      ${h.w ? li(4, '값으로는 살 만하지만 해자는 확인 중', h.w.on ? '경고 켜짐' : '경고 꺼짐', h.w.on ? 'r' : 'q', esc(h.w.now) + '. 아스트라 집계') : li(4, '그때도 남을 해자', h.moat.length ? '있음' : '찾지 못함', h.moat.length ? 'y' : 'q', h.moat.length ? esc(h.moat.join(', ')) : x.t === 'MU' ? '품귀가 만든 이익은 해자로 보지 않았습니다' : 'AI가 대신하지 못할 이유를 아직 적지 못했습니다')}
      ${h.w ? li(5, '다음에 확인할 일', h.w.soon, '', `${esc(h.w.cond)}. 이렇게 되면 두 AI가 다시 읽습니다`) : li(5, '다음에 확인할 일', h.sig ? `${day(h.sig.by)}까지` : '', '', h.sig ? esc(h.sig.what) : '')}</ol>`;
  };
  const one = x => {
    fp = x.t; $$('.fr').forEach(e => e.setAttribute('aria-pressed', e.dataset.t === x.t)); const L = x.limit, e = X[x.t], n = x.need, step = li;
    $('.one1').innerHTML = `<div class="fn"><h2>${esc(x.r.n)}</h2><a href="#${esc(x.t)}">지금 화면 보기 ›</a></div>` + (x.h ? told(x) : `<div class="lim"><p>${L == null ? '스무 번에 한 번 있던 나쁜 미래가 와도' : '아주 나쁜 미래가 올 가능성이'}</p><b>${L == null ? '답이 그대로입니다' : `${L < .01 ? '1%' : pt(L * 100) + '%'}를 넘으면`}</b><p>${L == null ? `해마다 ${p0(x.er20)}를 벌 것으로 계산됩니다` : `가격이 맞지 않게 됩니다. 과거에는 스무 번에 한 번(5%) 있었습니다`}</p></div>
      <ol class="st">${step(1, '와 있는 미래', x.small ? '영향이 작아 보임' : '아직 모름', 'q', x.small ? '하는 사업만 보고 나눈 것이고 회사 자료는 아직 확인하지 않았습니다' : esc(x.w))}
      ${step(2, '그때도 남을 해자', x.r.ms ? esc(x.r.ms) : x.r.buy.a === 'buy' ? '두 AI 모두 탄탄' : '더 확인', x.r.buy.a === 'buy' ? 'y' : 'q', X[x.t].ru ? `다시 읽을 때: ${esc(X[x.t].ru)}` : x.r.buy.a === 'buy' ? '클로드와 아스트라가 어닝콜을 따로 읽었습니다' : '값을 올리면 손님이 어디로 가고, 옮길 때 무엇을 잃는지 봅니다')}
      ${step(3, '지금 펀더멘털', '통과', 'y', '성장, 이익률, 현금 점검에서 크게 걸린 것이 없습니다')}
      ${step(4, '지금 가격', `연 ${p0(x.er)}`, 'y', n == null ? '은행과 보험은 자기자본이익률만 낮춰 보아, 다른 회사보다 덜 나빠지게 나옵니다' : `이익률이 전망대로면 매출이 5년 동안 해마다 ${n < 0 ? p0(-n) + ' 줄어도' : p0(n) + '만 늘어도'} 9%를 법니다. 우리 전망은 ${p0(x.g).replace('-', '−')}입니다`)}
      ${step(5, '언제 살까', x.r.buy.a !== 'buy' ? word(x.r, 'buy') : split(x.r) ? '두 번에 나눠서' : '한 번에', '', `석 달 안에 20% 넘게 빠진 비율 ${fall(e.dr)}, 전체는 ${fall(M.base)}. 순위에는 넣지 않습니다`)}</ol>`);
    snug();
  };
  /* 왼쪽 칸: 글이 넘치면 글자와 간격을 한 단계씩 줄이고, 그래도 넘치면 밀어 읽는다. 줄을 겹치게 두지 않는다 */
  const snug = () => { const e = $('.one1'); if (!e || !e.clientHeight) return; e.dataset.s = 0; for (let k = 1; k < 4 && e.scrollHeight > e.clientHeight + 1; k++) e.dataset.s = k; if (e.scrollHeight > e.clientHeight + 1) e.dataset.s = 0 };
  const why = x => { if (!x.future) return '닮은 과거가 없어 가격이 맞는 선을 내지 않습니다'; return `지금 ${D(x.r.px)}. 나쁜 경우까지 대비한 가격은 <span class="nw">${D(x.future.px)}(${pt(x.future.lo)}~${pt(x.future.hi)})</span>, 아직 시험 중입니다` };
  const row = (L, hy) => (x, i) => {
    const v = hy ? x.future ? x.future.low : x.er : x.er10, a = Math.min(v, x.er, hy ? 1 : x.er20), z = Math.max(v, x.er), sub = hy ? x.h.w ? `해자 경고 ${x.h.w.on ? '켜짐' : '꺼짐'}` : `${x.future ? '못 돌아올 확률' : '가설 확률'} ${pt(x.h.p * 100)}%` : x.r.ms && !/아직/.test(x.r.ms) ? esc(x.r.ms) : x.short >= .004 ? '주의: 나쁘면 크게 모자람' : `지금 석스 콜 ${x.r.buy.rank}위`;
    return `<button type="button" class="fr" data-t="${esc(x.t)}" aria-pressed="${fp === x.t}"><i class="rk">${i + 1}</i><span class="nm"><b>${esc(x.r.n)}</b><small>${sub}</small></span><span class="db"><u style="left:${X1(a)}%;right:${100 - X1(z)}%"></u><s style="left:${X1(.09)}%"></s>${hy ? '' : `<i class="k2" style="left:${X1(x.er20)}%"></i>`}${hy && !x.future ? '' : `<i class="k1" style="left:${X1(v)}%"></i>`}<i class="k0" style="left:${X1(x.er)}%"></i></span><b class="v ${v >= .09 && !hy ? 'buy' : 'wait'}">${hy ? x.future ? '$' + pt(x.future.at) : '없음' : p0(v)}</b>${hy ? `<em>${why(x)}</em>` : ''}</button>`;
  };
  const open = i => {
    ft = i; S.p = 0; const L = T[i][1], hy = i === 0 || i === 3; $('.lead').innerHTML = `<h1>${HEAD[i][0]}</h1><p>${HEAD[i][1]}</p>`; $('.hv').textContent = hy ? '가격이 맞는 선' : '나쁠 때';
    $('.fk').innerHTML = '<span class="k0"><i></i>지금 전망</span>' + (hy ? '<span class="k1"><i></i>열에 한 번 나쁠 때</span>' : '<span class="k1"><i></i>열에 한 번<span class="wd"> 나쁠 때</span></span><span class="k2"><i></i>스무 번에 한 번<span class="wd"> 나쁠 때</span></span>') + '<span class="wd">지금 전망이 높은 순</span>'; $('.tabs').innerHTML = T.map(([n, l], j) => `<button type="button" role="tab" aria-selected="${j === i}">${n}<small>${l.length}</small></button>`).join(''); $$('.tabs button').forEach((b, j) => b.onclick = () => open(j));
    const old = $('.fill'), box = old.cloneNode(false); old.replaceWith(box); sweep();
    box.onclick = e => { const b = e.target.closest('.fr'); if (!b) return; if (innerWidth < 761) location.hash = b.dataset.t; else one(L.find(x => x.t === b.dataset.t)) };
    if (!L.some(x => x.t === fp)) fp = L[0].t; box.classList.toggle('tall', hy); $('.two').classList.toggle('even', hy); pages(box, L.map(row(L, hy)), hy ? Math.max(innerWidth < 761 ? 104 : 84, Math.min(230, Math.floor(box.clientHeight / L.length))) : 56); one(L.find(x => x.t === fp));
  };
  open(ft); watch($('.one1'), snug); document.fonts?.ready.then(snug);
};

/* 깊은 화면: 세 앱을 그대로 이 자리에. 단추를 누를 때 처음 불러온다. 같은 주소(seoks.app)라 안의 머리줄만 가리고 판단과 자료는 손대지 않는다 */
const DEEP = {market: ['매크로', '/regime/'], chart: ['기술적 분석', '/ta/'], company: ['펀더멘털', '/fund/']}, frames = {}, HOME = {regime: 'market', ta: 'chart', fund: 'company', pb: ''};
/* 사파리는 괄호, 따옴표, 쉼표, % 옆에서도 줄을 바꾼다. 깊은 화면의 문단에서 그런 기호가 든 짧은 마디는 통째로 묶는다 */
const TIE = /[^\s]*["'()%,.“”‘’][^\s]*/g, tie = root => {
  const d = root.ownerDocument, W = d.createTreeWalker(root, 4), N = []; for (let n; n = W.nextNode();) if (/["'()%,.“”‘’]/.test(n.data) && n.parentElement.closest('p,li,h1,h2,h3,label') && !n.parentElement.closest('tf-n,svg,button,input') && !n.parentElement.closest('.board li')) N.push(n);
  for (const n of N) {
    if (/flex|grid/.test(d.defaultView.getComputedStyle(n.parentElement).display)) { if (n.parentElement.childNodes.length > 1) continue; const box = d.createElement('tf-b'); n.replaceWith(box); box.append(n) }   // 칸으로 나뉜 줄은 글 전체를 한 칸으로 둔 채 그 안에서만 묶는다
    const hit = [...n.data.matchAll(TIE)].filter(m => m[0].length > 1 && m[0].replace(/\u2060/g, '').length <= 14); for (const m of hit.reverse()) { const b = d.createElement('tf-n'); if (n.length > m.index + m[0].length) n.splitText(m.index + m[0].length); const t = m.index ? n.splitText(m.index) : n; t.replaceWith(b); b.append(t) } }
};
const HIDE = {market: '@media(max-width:700px) and (max-height:560px){#map{flex:none!important;height:170px!important}}',
  chart: '.home,.logo,#find{display:none!important}header{padding-block:4px!important}#asof{margin-left:0!important}nav{margin-left:auto}header:not(:has(nav [aria-current])){height:0;min-height:0;padding:0!important;border:0;overflow:hidden}',
  company: '.edge,header{display:none!important}.row .n1{white-space:nowrap}@media(max-width:760px){body[data-v=co]{grid-template-rows:0 1fr auto!important}body[data-v=co] main{grid-row:2}nav a,nav button{white-space:nowrap}}nav{grid-area:1/1/2/-1!important;padding:4px var(--px) 0!important;border-bottom:1px solid var(--rule)}@media(min-width:761px){body[data-v=co]{grid-template-rows:0 minmax(0,1fr) auto!important}body[data-v=co] main{grid-row:2}}body[data-v=co] nav{height:0;min-height:0;padding:0!important;border:0!important;overflow:hidden;visibility:hidden}@media(max-height:900px){.rk li p{display:none}}@media(max-height:700px){.rk .hr0{margin-top:4px;line-height:1.5}.rk .rgo{margin-top:8px}}'};
const inside = (k, f) => {
  const w = f.contentWindow, d = f.contentDocument; if (!d?.body) return;
  d.head.insertAdjacentHTML('beforeend', `<style>tf-n{white-space:nowrap}${HIDE[k]}</style>`); tie(d.body); new w.MutationObserver(L => L.forEach(m => m.addedNodes.forEach(n => n.isConnected && (n.nodeType === 1 ? n.nodeName !== 'TF-N' && tie(n) : n.nodeType === 3 && n.parentElement.nodeName !== 'TF-N' && tie(n.parentElement))))).observe(d.body, {childList: true, subtree: true}); w.addEventListener('hashchange', () => moved(k, w.location.hash.slice(1)));
  d.addEventListener('click', e => {                       // 안의 화면에서 다른 앱으로 가는 고리는 이 앱의 단추로 돌린다. 나머지는 바깥에서 연다
    const a = e.target.closest?.('a[href]'); if (!a || a.target === '_blank') return; const u = new URL(a.href, w.location.href), m = u.origin === location.origin && /^\/(regime|ta|fund|pb)\/(?:index\.html)?$/.exec(u.pathname);
    if (m && HOME[m[1]] === k) return; if (!m) { a.target = u.origin === location.origin ? '_top' : '_blank'; return }
    e.preventDefault(); const t = decodeURIComponent(u.hash.slice(1)).toUpperCase(), on = by.has(t) ? t : ''; location.hash = HOME[m[1]] ? HOME[m[1]] + (on && m[1] !== 'regime' ? '-' + on : '') : on || 'call';
  }, true);
  f.classList.remove('cold'); w.dispatchEvent(new w.Event('resize'));
};
const show = (k, t) => {
  const [name, url] = DEEP[k], r = t && by.get(t), co = k !== 'market' && t; document.title = `${co && r ? r.n + ' · ' : ''}${name} · 석스 콜`;
  const bar = $('.ctx'); bar.hidden = co || !r; if (!bar.hidden) bar.innerHTML = `<a href="#${esc(t)}">‹ ${esc(r.n)} 결론으로</a><p>여기는 모든 회사에 똑같이 적용되는 시장 전체의 이야기입니다</p>`;
  const h = !co ? '#' : '#' + (k === 'company' ? t.toLowerCase() : t), at = co || '';
  if (!frames[k]) { const f = frames[k] = document.createElement('iframe'); f.title = name + ' 화면'; f.className = 'cold'; f.src = url + '?in=call' + (co ? h : ''); f.dataset.t = at; f.onload = () => inside(k, f); deep.append(f) }
  else if (frames[k].dataset.t !== at) { frames[k].dataset.t = at; frames[k].contentWindow.location.replace(h) }
  for (const j in frames) frames[j].hidden = j !== k;
};
/* 안의 화면에서 회사를 고르거나 목록으로 나가면 머리도 따라간다 */
const moved = (k, h) => {
  if (k === 'market' || frames[k].hidden || deep.hidden) return;
  const u = decodeURIComponent(h).toUpperCase(), t = by.has(u) ? u : ''; if (frames[k].dataset.t === t) return;
  frames[k].dataset.t = t; history.replaceState(null, '', '#' + k + (t ? '-' + t : '')); route();
};
/* 머리 단추는 둘 중 하나만: 시장 전체를 볼 때의 다섯, 회사 하나를 볼 때의 셋 */
const ALL = [['call', '콜', '#call'], ['future', '미래', '#future'], ['market', '매크로', '#market'], ['company', '펀더멘털', '#company'], ['chart', '기술적 분석', '#chart']];
const head = (v, t) => {
  const r = t && by.get(t), L = r?.fresh ? [['company', '펀더멘털', '#company-' + t]] : t ? [['call', '결론', '#' + t], ['company', '펀더멘털', '#company-' + t], ['chart', '기술적 분석', '#chart-' + t]] : ALL;
  $('header').classList.toggle('one', !!t); $('nav').setAttribute('aria-label', t ? `${r?.n ?? t} 화면` : '시장 전체 화면');
  $('nav').innerHTML = (t ? `<a class="back" href="#call">‹&nbsp;전체</a><p class="who1 ${r?.buy?.a ?? 'none'}"><b>${esc(r?.n ?? t)}</b>${r?.buy && v !== 'call' ? `<span class="pill">${word(r, 'buy')}</span>` : ''}</p>` : '') + L.map(([k, n, h]) => `<a href="${esc(h)}" ${k === v ? 'aria-current="page"' : ''}>${n}</a>`).join('');
};
const route = () => {
  if (!B) return; const old = {'#now': '#call', '#test': '#call', '#why': '#market'}[location.hash]; if (old) history.replaceState(null, '', old);   // 예전 주소도 그대로 열린다
  if (location.hash === '#future') { head('future'); main.hidden = false; deep.hidden = true; sweep(); future(); return }
  const h = decodeURIComponent(location.hash.slice(1)), m = /^(market|chart|company)(?:-(.+))?$/.exec(h), t = m ? m[2] : h && h !== 'call' ? h.toUpperCase() : null;
  if (m?.[1] !== 'company' && by.get(t)?.fresh) { history.replaceState(null, '', '#company-' + t); return route() }   // 아직 점수를 매길 수 없는 새 회사는 펀더멘털 화면만 있다
  head(m ? m[1] : 'call', m?.[1] === 'market' ? null : t);
  main.hidden = !!m; deep.hidden = !m; m ? show(m[1], m[2]) : t ? stock(t) : home(); sweep();
};

/* 찾기 */
const q = $('#q'), hits = $('#hits'), flat = s => String(s).toUpperCase().replace(/\s+/g, ''); let found = [], sel = 0;
const search = s => { s = flat(s); if (!s) return []; const g = r => { const t = r.t, n = flat(r.n), e = flat(r.e || ''); return t === s || n === s ? 0 : t.startsWith(s) ? 1 : n.startsWith(s) || e.startsWith(s) ? 2 : n.includes(s) ? 3 : 9 }; return [...by.values()].map(r => [g(r), r]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, 7).map(x => x[1]) };
const list = () => { hits.hidden = !found.length; hits.innerHTML = found.map((r, i) => `<li role="option" data-t="${esc(r.t)}" aria-selected="${i === sel}" class="${r.buy?.a ?? 'none'}"><i></i><b>${esc(r.t)}</b><span>${esc(r.n)}</span></li>`).join('') };
const go = t => { found = []; list(); q.value = ''; q.blur(); location.hash = t };
q.oninput = () => { if (B) { found = search(q.value); sel = 0; list() } }; q.onblur = () => setTimeout(() => { found = []; list() }, 150);
q.onkeydown = e => { if (/^Arrow(Up|Down)$/.test(e.key)) { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + found.length) % (found.length || 1); list() } };
hits.onpointerdown = e => { const li = e.target.closest('li'); if (li) { e.preventDefault(); go(li.dataset.t) } };
$('#find').onsubmit = e => { e.preventDefault(); const r = found[sel]; if (r) go(r.t) };

addEventListener('hashchange', route);
/* 살 가격이 주가의 3분의 1도 안 되는 회사는 가격을 다시 확인하는 중이라, 문장에서도 그 가격을 적지 않는다 */
/* 펀더멘털이 '팔라'의 근거를 다시 확인하는 회사(hc)는 갖고 있는 사람에게 팔라고 하지 않고 확인 중이라고 말한다. 채점에 쓰는 규칙의 답은 점수판에 그대로 있다 */
const held = (r, a) => r.hc && (a === 'sell' || a === 'trim') ? 'check' : a;
const veil = r => {
  if (r.nq) for (const o of [r.buy, r.sell]) o.next = (o.next || []).filter(q => !(q.by && /예상/.test(q.what)));   // 이미 나온 실적을 "곧 나올 실적"이라고 적지 않는다
  if (held(r, r.sell.a) === 'check') Object.assign(r.sell, {a: 'check', line: r.hc, why: [], rep: [], next: (r.sell.next || []).filter(o => o.by)});
  const re = /기준인 연 9%가 되려면 주가가 ([\d,.]+)달러 아래여야 합니다\./, m = r.say[0].match(re);
  if (!r.odd && !(m && +m[1].replace(/,/g, '') < r.px / 3)) return r;
  const cut = s => s.replace(re, '연 9%를 기대할 수 있는 가격은 지금 주가와 너무 멀게 나와 다시 확인하고 있습니다.');
  r.odd = 1; r.say = r.say.map(cut);
  for (const x of [r.buy, r.sell]) { x.line = cut(x.line); x.why = x.why.map(cut) }
  return r;
};
const rank = side => { const n = {}; [...B.rows].sort((x, y) => y[side].v - x[side].v || y[side].s.f - x[side].s.f || (x.t < y.t ? -1 : 1)).forEach(r => { r[side].rank = n[r[side].a] = (n[r[side].a] || 0) + 1 }) };

/* ── 장중 값 ──
   답, 점수, 순위는 확정된 종가로만 낸다(12/23 05:22 석스님 "매수매도 판단은 미리 해둔게 좋으니"). 지금 값으로는 가격과 선까지의 거리, 그리고 이대로 마감하면 바뀔 답(soon)만 낸다 */
const L = window.PBLive, clock = s => { const [h, m] = new Date(s * 1000).toLocaleTimeString('en-GB', {timeZone: 'Asia/Seoul'}).split(':'); return `${+h}:${m}` };
const kst = () => new Date(Date.now() + 324e5).toISOString().slice(0, 10), won = v => (v < 1000 ? v.toFixed(v < 100 ? 1 : 0) : num(v));
const PRICE = {buy: ['가격이 적당함', '기준인 연 9%를 넘습니다'], wait: ['조금 비쌈', '사는 데 필요한 여유에 못 미칩니다'], avoid: ['비쌈', '최소 기준인 연 6.5%에도 못 미칩니다']}, FLOW = {buy: '상승 흐름이 됐습니다', wait: '아직 확인이 필요한 흐름으로 바뀌었습니다', avoid: '하락 흐름으로 바뀌었습니다'};
const lines = (o, p, vol) => o.next?.map(n => { const m = n.what.match(/(S&P 500이 |\$)([\d,.]*\d)\S* (위|아래)/); if (!m) return n; const ix = m[1] !== '$', now = ix ? Q['^GSPC']?.[0] : p; if (!now) return n;
  const gap = +m[2].replace(/,/g, '') / now - 1, hit = m[3] === '위' ? gap < 0 : gap > 0; return {...n, gap, hit: hit && !/이틀/.test(n.what) && m[3], p: n.p == null || ix ? n.p : L.reach(J, gap, vol)} });
const over = () => !L.open() || L.ny(Date.now()).min >= 960, bar = v => ({t: L.ny(v[2] * 1000).day, o: v[4] ?? v[3], h: v[5], l: v[6], c: v[0], at: v[2], done: over()});
const today1 = d => { const t = d.subject.ticker, v = Q[t]; if (v && J?.q[t] && L.kind(J, J.q[t][0], v) === 'today') d.today = bar(v) };      // 차트에 붙일 오늘 봉
const today = () => {
  const done = over(), T = kst(), newer = J.asof > B.asof; at = 0;
  for (const r of B.rows) {
    const q = J.q[r.t], b = r.base; Object.assign(r, JSON.parse(JSON.stringify(b)), {wd: null}); X[r.t] = {...X[r.t], ...r.x0}; if (!q) continue;
    if (newer) {                                           // 점수판보다 새 종가가 확정돼 있으면 그 종가로 답을 다시 낸다
      const t = L.settled(q[0]), p = q[0][0], f = L.fund(q[1], p), a = L.decide(J, f, t, q[1][6], T), same = f.entry === b.f && t.state === b.c;
      const mt = b.mt && f.entry === 'wait' && f.er >= .09 ? b.mt : null;   // 새 종가로도 가격이 맞을 때만
      const wt = f.entry !== 'wait' ? null : b.w === 'quality' ? b.w : b.w ? (f.er >= .09 ? 'moat' : 'price') : null;
      Object.assign(X[r.t], {fe: f.entry, fh: f.holder, er: f.er, th: t.state === 'avoid' ? 'sell' : 'hold'});
      Object.assign(r, {px: p, chg: p / b.px - 1, w: wt, mt, f: f.entry, c: t.state, wd: `${day(J.asof)} 종가`,
        say: [`주가 ${won(p)}달러에 사면 매년 약 ${(f.er * 100).toFixed(1)}%의 수익을 기대할 수 있다고 추정합니다. ${mt || PRICE[f.entry][1] + '.'}`, t.state === b.c ? b.say[1] : `${day(J.asof)} 종가로 ${FLOW[t.state]}.`]});
      for (const [side, key] of [['buy', 'entry'], ['sell', 'holder']]) { const o = b[side], s = {f: f[side], t: t[side], m: o.s.m, n: o.s.n};
        r[side] = {...o, a: held(r, a[key]), s, v: blend(s), line: held(r, a[key]) === 'check' ? r.hc : r.say[0], why: held(r, a[key]) === 'check' ? [] : same && a[key] === o.a ? o.why : [r.say[1], B.macro.line], next: lines(o, p, q[0][12])} }
    }
    const v = Q[r.t], k = L.kind(J, q[0], v); if (k !== 'today' && k !== 'stale') continue;
    const p = v[0], t = k === 'today' ? L.tech(q[0], p, J.ta) : null, a = t && L.decide(J, L.fund(q[1], p), t, q[1][6], T); at = Math.max(at, v[2]);
    Object.assign(r, {px: p, chg: p / (v[3] || q[0][0]) - 1, wd: done ? `${day(L.ny(v[2] * 1000).day)} 종가` : `${clock(v[2])} 시세`, live: done ? '확정되면' : '이대로 마감하면', say: r.say.map(x => x.replace(/^지금 주가/, '종가'))});
    for (const [side, key] of [['buy', 'entry'], ['sell', 'holder']]) { const o = r[side]; o.line = o.line.replace(/^지금 주가/, '종가'); o.next = lines(o, p, q[0][12]); o.soon = a && held(r, a[key]) !== o.a ? held(r, a[key]) : null }
  }
  if (newer) { rank('buy'); rank('sell') }
  const base = day(newer ? J.asof : B.asof) + ' 종가'; $('#asof').textContent = at ? done ? `${base}로 낸 답` : `${base}로 낸 답, 가격은 ${clock(at)}` : base;
};
let full = 0, busy = false;
const tick = async first => {                              // 열어 둔 회사는 15초, 모든 회사는 1분마다
  if (busy || document.hidden || main.hidden && !first || !first && !L.open()) return; busy = true;
  try {
    const h = decodeURIComponent(location.hash.slice(1)).toUpperCase(), all = first || Date.now() - full > 55e3, one = by.get(h)?.buy && h;
    const got = await L.quotes(all ? ['^GSPC', 'SPY', ...B.rows.map(r => r.t)] : one ? ['^GSPC', 'SPY', one] : []);
    if (all) full = Date.now(); const news = Object.keys(got).filter(t => t[0] !== '^' && (got[t][0] !== Q[t]?.[0] || got[t][2] - (Q[t]?.[2] || 0) > 50)); Object.assign(Q, got); if (!news.length) return; today();
    if (document.activeElement === q || main.hidden || location.hash === '#future') return; if (one) { stock(one, true); return }
    const e = document.activeElement, key = e?.closest?.('#main') && (e.id ? '#' + e.id : e.dataset.i ? `.tabs [data-i="${e.dataset.i}"]` : e.dataset.f ? `.filt [data-f="${e.dataset.f}"]` : e.dataset.c ? `.grid [data-c="${e.dataset.c}"]` : e.dataset.k ? `.sorts [data-k="${e.dataset.k}"]` : null);
    const down = $$('#main,#main *').filter(n => n.scrollTop).map(n => ['.' + [...n.classList].join('.'), n.scrollTop]), y = main.scrollTop; home(); sweep(); main.scrollTop = y; down.forEach(([c, n]) => { if (c.length > 1 && $(c)) $(c).scrollTop = n }); if (key) $(key)?.focus({preventScroll: true});
  } finally { busy = false }
};
const start = async () => {
  if (!L) return; J = await json('live.json').catch(() => null); if (!J || J.policy !== B.policy) return; if (J.asof > B.asof) { today(); route() }
  await tick(true); setInterval(() => tick(), 15e3); document.addEventListener('visibilitychange', () => tick());
};
Promise.all([json('board.json'), json('extra.json')]).then(([b, x]) => {
  const none = b.rows.filter(r => !x.rows[r.t]).map(r => ({t: r.t, n: r.n, later: '차트나 실적 자료가 아직 다 모이지 않았습니다.'}));      // 막 편입돼 차트가 아직 없는 회사
  B = b; M = x.market; X = x.rows; REC = x.rec; b.rows = b.rows.filter(r => X[r.t]); b.later.push(...none); if (none.length) { rank('buy'); rank('sell') } b.rows.forEach(veil); by = new Map([...(x.fresh || []).map(r => ({...r, fresh: 1})), ...b.rows, ...b.later].map(r => [r.t, r]));
  for (const r of b.rows) { r.base = JSON.parse(JSON.stringify(r)); const {fe, fh, er, th} = X[r.t]; r.x0 = {fe, fh, er, th} }
  $('#asof').textContent = `${day(b.asof)} 종가${(Date.now() - Date.parse(b.asof)) / 864e5 > 5 ? ' · 갱신이 늦었습니다' : ''}`; route(); start();
}).catch(e => { console.error(e); main.innerHTML = '<p class="msg">자료를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });

/* 믿어도 되나: 시험 성적을 그대로 */
const trust = $('#trust');
document.addEventListener('click', e => { if (e.target.closest('[data-trust]')) trust.showModal(); else if (e.target === trust || e.target.closest('#trust button')) trust.close() });
}
