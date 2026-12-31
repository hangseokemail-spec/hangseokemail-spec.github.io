/* 값 자: 값이 어디면 무엇을 하는지를 한 줄로 그린다. 목록의 작은 자와 종목 화면의 큰 자가 같은 그림이다(석스님 2026-12-23 06:18).
   색은 셋뿐이다. 초록 BUY, 노랑 HOLD, 빨강 위험(일부는 옅게, 석스님 2026-12-24). 지금 칸만 칠하고 나머지는 비워 둔다. 점선은 값이 돼도 날짜가 더 필요한 칸이다(석스님 2026-12-23 07:11 알록달록하지 않게).
   점(큰 자는 검은 선)이 지금 값이고, 그 점이 놓인 칸이 지금 할 일이다. 값과 답은 규칙(engine.py, live.js)이 정한 것을 옮겨 그리기만 한다. */
const makeAct = ({usd, sgn, esc}) => {
  const COR = {trim: 1, hold: 1}, RUN = {turn: 1, load: 1};
  /* z: state, close, sell(파는 선), gate(이 위면 사기), door(값만 넘으면 되는가), early, stage, cut, peak. 칸은 싼 값부터 */
  const none = z => {
    const gate = Math.max(z.gate, z.sell), late = z.state !== 'buy' && z.state !== 'avoid' && z.close >= gate, at = late ? 2 : {avoid: 0, wait: 1, edge: 1, buy: 2}[z.state], Z = [{w: '위험', c: 'stop', hi: z.sell}, {w: 'HOLD', c: 'slow', lo: z.sell, hi: gate}, z.door && !late ? {w: 'BUY', c: 'go', lo: gate} : {w: z.early == null ? '반년 넘게 HOLD' : `${z.early}일 더 HOLD`, big: z.early != null && `${z.early}일 유지하면 BUY`, c: 'lock', lo: gate}];
    return {Z, at};
  };
  const have = z => {
    const out = z.state === 'avoid', all = {w: '위험', c: 'stop', hi: z.sell}, keep = (lo, hi) => ({w: 'HOLD', c: 'slow', lo, hi});
    if (COR[z.stage] && z.peak > z.sell) return {Z: [all, z.stage === 'trim' ? {w: '위험 시작', c: 'some', lo: z.sell, hi: z.peak} : keep(z.sell, z.peak), {w: '다시 BUY', c: 'go', lo: z.peak}], at: out ? 0 : 1};
    if (RUN[z.stage] && z.cut > z.sell * 1.001 && z.close >= z.cut) return {Z: [all, {w: '위험 시작', c: 'some', lo: z.sell, hi: z.cut}, keep(z.cut)], at: 2};
    return {Z: [all, keep(z.sell)], at: out ? 0 : 1};
  };
  /* 글자가 차지하는 너비(em, 굵은 Pretendard보다 조금 넉넉히)와 양옆의 틈 */
  const room = t => +([...t].reduce((a, c) => a + (c === ' ' ? .27 : /[가-힣]/.test(c) ? .92 : /\d/.test(c) ? .67 : .76), 0) + 1.1).toFixed(2);
  const zones = (z, own) => (own ? have : none)(z);
  /* 바늘의 자리(칸 안에서 0~1). 끝 칸은 모든 종목이 같은 자(경계에서 25%)를 쓴다 */
  /* 장중에 오늘 처음 바뀐 답. was는 어제 종가의 줄 */
  const mark = (z, was) => { const g = (x, o) => { const q = zones(x, o); return q.Z[q.at] }, a = g(z, true), b = g(was, true); z.freshBuy = z.state === 'buy' && was.state !== 'buy'; z.freshSell = /위험/.test(a.w) && a.w !== b.w && b.w !== '위험' ? [a.w === '위험' ? z.sell : was.cut || z.peak, a.w === '위험' ? '모두 팝니다' : '일부 팝니다'] : null; return z };
  const inside = ({lo, hi}, p) => Math.max(.07, Math.min(.93, lo && hi ? (p - lo) / (hi - lo) : lo ? (p / lo - 1) / .25 : 1 - (1 - p / hi) / .25));
  const mini = (z, own) => {
    const {Z, at} = zones(z, own), W = Z.length === 2 ? [1, 2] : [1, 1, 1], S = W.reduce((a, b) => a + b), x = (W.slice(0, at).reduce((a, b) => a + b, 0) + W[at] * inside(Z[at], z.close)) / S * 100, pend = own ? z.freshSell : z.freshBuy;
    return `<span class="ruler" role="img" aria-label="${own ? '갖고 있다면' : '없다면'} 지금은 ${Z[at].w}. ${Z.slice(1).map((k, i) => `${usd(k.lo, z.t)} 아래는 ${Z[i].w}, 위는 ${k.w}`).join('. ')}"><span class="zw">${Z.map((k, i) => `<b class="${k.c}${i === at ? ' on' : ''}" style="flex:${W[i]}">${k.w}</b>`).join('')}</span><span class="zs">${Z.map((k, i) => `<i class="${k.c}${i === at ? ' on' : ''}${i === at && pend ? ' pend' : ''}" style="flex:${W[i]}"></i>`).join('')}</span><u class="${Z[at].c}${pend ? ' pend' : ''}" style="left:${x.toFixed(1)}%"></u><span class="es">${Z.slice(1).map((k, i) => `<em style="left:${(W.slice(0, i + 1).reduce((a, b) => a + b) / S * 100).toFixed(1)}%">${usd(k.lo, z.t)}</em>`).join('')}</span></span>`;
  };
  const dist = (v, p, t) => { const x = Math.abs(v / p - 1) * 100; return `${x < .05 ? usd(Math.abs(v - p), t) : x.toFixed(1) + '%'} ${v > p ? '위' : '아래'}` };
  /* 큰 자: 두 줄이 같은 값 눈금을 나눠 쓴다. 칸이 좁아 글자가 안 들어가면 그 칸만 넓힌다 */
  const full = (box, z, R) => {
    const wide = box.clientWidth > 760, left = wide ? 268 : 0, W = box.clientWidth - left, min = wide ? 132 : 76; if (W < 100) return;
    const rows = [false, true].map(o => zones(z, o)), B = [...new Set(rows.flatMap(r => r.Z.slice(1).map(k => k.lo)))].sort((a, b) => a - b), p = z.close, span = Math.max(B[B.length - 1], p) - Math.min(B[0], p) || p * .05;
    const pad = span * .2, S = [Math.max(pad, (B[0] - p) * 1.3), ...B.slice(1).map((b, i) => b - B[i]), Math.max(pad, (p - B[B.length - 1]) * 1.3)], sum = () => S.reduce((a, b) => a + b); let k = W / sum(); S.forEach((_, i) => S[i] *= k);
    const cover = rows.flatMap(r => r.Z.map((q, i) => [q.lo ? B.indexOf(q.lo) + 1 : 0, q.hi ? B.indexOf(q.hi) : B.length, i === r.at ? min * (q.c === 'lock' ? wide ? 3.2 : 1.9 : 1.6) : min * (q.big || !wide && q.c === 'lock' ? 1.45 : 1)]));
    for (let n = 0; n < 40; n++) { for (const [a, b, m] of cover) { const w = S.slice(a, b + 1).reduce((x, y) => x + y); if (w < m) for (let i = a; i <= b; i++) S[i] += (m - w) / (b - a + 1) } k = W / sum(); S.forEach((_, i) => S[i] *= k) }
    const X = [0]; S.forEach(w => X.push(X[X.length - 1] + w)); const xb = v => X[B.indexOf(v) + 1], seg = B.filter(b => p >= b).length, lo = seg ? B[seg - 1] : p - Math.max(pad, (B[0] - p) * 1.3) * (1 - 0), hi = seg < B.length ? B[seg] : p;
    const f = !seg ? Math.max(.08, 1 - (B[0] - p) / Math.max(pad, (B[0] - p) * 1.3)) : seg === B.length ? (p - B[seg - 1]) / Math.max(pad, (p - B[seg - 1]) * 1.3) : (p - lo) / (hi - lo), px0 = Math.min(X[seg + 1] - 9, Math.max(X[seg] + 9, X[seg] + S[seg] * f)), fs = wide ? 19 : 15;
    /* 두 줄이 바늘 하나를 함께 쓴다. 두 칸의 이름이 모두 바늘 한쪽에 온전히 들어가는, 제자리에서 가장 가까운 곳에 세운다 */
    const cells = rows.map(r => { const q = r.Z[r.at]; return {a: q.lo ? xb(q.lo) : 0, b: q.hi ? xb(q.hi) : W, m: room(q.w) * fs} }), clear = v => v >= X[seg] + 2 && v <= X[seg + 1] - 2 && cells.every(c => Math.max(v - c.a, c.b - v) >= c.m - .5);
    const px = [px0, ...cells.flatMap(c => [c.a + c.m, c.b - c.m])].filter(clear).sort((x, y) => Math.abs(x - px0) - Math.abs(y - px0))[0] ?? px0;
    const edge = r => r.Z.slice(1).map(q => `<span class="eg" style="left:${xb(q.lo).toFixed(1)}px"><b>${usd(q.lo, z.t)}</b><small>${dist(q.lo, p, z.t)}</small></span>`).join('');
    const row = (r, i) => `<div class="fr ${i ? 'own' : 'new'}${z.own && !i ? ' dim' : ''}"><div class="fa"><span>${i ? '갖고 있다면' : '갖고 있지 않다면'}</span><b class="${r.Z[r.at].c}${(i ? z.freshSell : z.freshBuy) ? ' pend' : ''}">${R[i][0]}</b><p>${R[i][1]}</p></div><div class="fz"><div class="egs">${edge(r)}</div><div class="zs">${r.Z.map((q, j) => { const a = q.lo ? xb(q.lo) : 0, b = q.hi ? xb(q.hi) : W; return `<i class="${q.c}${j === r.at ? ' on' : ''}${j === r.at && (i ? z.freshSell : z.freshBuy || z.freshSell && z.state === 'avoid') ? ' pend' : ''}" style="width:${(b - a).toFixed(1)}px${j !== r.at ? '' : px - a > b - px ? `;padding-right:${(b - px).toFixed(1)}px` : `;padding-left:${(px - a).toFixed(1)}px`}">${q.big && (j === r.at ? Math.max(px - a, b - px) : b - a) > room(q.big) * (j === r.at ? fs : wide ? 16 : 13) ? q.big : q.w}</i>` }).join('')}</div></div></div>`;
    box.innerHTML = `${row(rows[0], 0)}<div class="pin" style="left:${(left + px).toFixed(1)}px"><b>지금 ${usd(p, z.t)}</b></div>${row(rows[1], 1)}`;
    const q = [...box.querySelectorAll('.zs')], pin = box.querySelector('.pin'), y = box.getBoundingClientRect().top; pin.style.top = q[0].getBoundingClientRect().top - y + 'px'; pin.style.bottom = 'auto'; pin.style.height = q[1].getBoundingClientRect().bottom - q[0].getBoundingClientRect().top + 'px'; const tag = pin.firstChild, tw = tag.offsetWidth / 2, tx = left + px; tag.style.marginLeft = Math.max(tw, Math.min(left + W - tw, tx)) - tx + 'px';
  };
  /* 할 일 한마디: [큰 말, 이어지는 값] 없다면, 갖고 있다면. half: 시장이 하락 추세 */
  const words = (z, half) => {
    const u = v => usd(v, z.t), cor = COR[z.stage], part = half ? '시장이 하락 추세라 계획한 돈의 절반만' : cor ? '계획한 돈의 3분의 2만' : '계획한 돈을 다 써도 됩니다';
    const wait = z.early == null ? '주가가 올라도 반년 안에는 살 때가 오지 않습니다' : z.close > z.gate ? `종가가 ${u(z.gate)} 위를 ${z.early}거래일 더 유지하면 삽니다` : `종가가 ${u(z.gate)}를 넘고 ${z.early}거래일 유지하면 삽니다`, H = have(z), q = H.Z[H.at];
    const a = z.state === 'buy' ? ['BUY', z.stage ? `${part}${part.endsWith('만') ? ' 삽니다' : ''}` : `${u(Math.max(z.gate, z.sell))} 위인 동안`] : z.state === 'avoid' ? ['위험', z.door ? `새로 사지 않습니다. 종가가 ${u(z.gate)} 위면 다음 장에 삽니다` : `새로 사지 않습니다. ${wait}`] : ['HOLD', z.door ? (z.gate > z.close ? `아직 사지 않습니다. 종가가 ${u(z.gate)} 위면 다음 장에 삽니다` : '지금 주가를 유지하면 다음 마감 때 살 때가 됩니다') : wait];
    const b = q.w === '위험' ? ['위험', z.close >= z.sell ? '파는 가격 아래로 마감했습니다. 모두 팝니다' : `${u(z.sell)} 아래입니다. 모두 팝니다`] : q.w === '위험 시작' ? ['위험 시작', half ? '이익 중일 때만 팔아 계획한 돈의 절반을 남깁니다' : '이익 중일 때만 3분의 1을 팝니다'] : ['HOLD', H.Z.length === 3 && RUN[z.stage] ? `종가가 ${u(z.cut)} 아래면 다음 장에 일부 팝니다` : `종가가 ${u(z.sell)} 아래면 다음 장에 모두 팝니다`];
    /* 장중에 오늘 처음 바뀐 답은 마감까지 그 칸에 있어야 한다(규칙은 마감값으로 시험했다) */
    if (z.freshBuy) a.splice(0, 2, '마감 보고 BUY', `오늘 장중에 ${u(z.gate)}를 넘었습니다. 이대로 마감하면 다음 장에 ${half ? '계획한 돈의 절반만 ' : cor ? '계획한 돈의 3분의 2만 ' : ''}삽니다`);
    if (z.freshSell) b.splice(0, 2, '마감하면 위험', `오늘 장중에 ${u(z.freshSell[0])} 아래로 내려왔습니다. 이대로 마감하면 다음 장에 ${z.freshSell[1]}`);
    return [a, b];
  };
  /* 종목 화면 맨 위의 한 줄: 답 옆에 막대를 붙여 지금 값이 어느 칸에 있고 어느 값에서 답이 바뀌는지 보인다(석스님 2026-12-24 10:09).
     칸의 너비는 값에 비례하지 않는다. 경계까지의 거리는 아래 %로 읽는다 */
  const strip = (z, own) => {
    const {Z, at} = zones(z, own), pend = own ? z.freshSell : z.freshBuy, W = Z.map((k, i) => k.c === 'lock' ? i === at ? 2.2 : innerWidth <= 600 ? 2 : 1.5 : i === at ? k.c === 'some' ? 1.9 : 1.4 : 1.1), S = W.reduce((a, b) => a + b), f = inside(Z[at], z.close), pc = v => (v / S * 100).toFixed(1) + '%', upto = i => W.slice(0, i).reduce((a, b) => a + b, 0);
    /* 바늘은 칸 이름을 지나가지 않는다. 이름이 들어갈 만큼(need)은 늘 남기고, 모자라면 바늘이 칸 안에서 옆으로 비킨다 */
    const need = room(innerWidth > 1199 && Z[at].big || Z[at].w), cw = pc(W[at]), far = f > .5, side = `max(2px,min(${pc(W[at] * (far ? 1 - f : f))},${cw} - ${need}em))`, pin = `calc(${pc(upto(at))} + ${far ? `${cw} - ${side}` : side})`;
    return `<span class="bar" role="img" aria-label="지금 ${usd(z.close, z.t)}, ${Z[at].w}. ${Z.slice(1).map((k, i) => `${usd(k.lo, z.t)} 아래는 ${Z[i].w}, 위는 ${k.big || k.w}`).join('. ')}"><span class="zs">${Z.map((k, i) => `<i class="${k.c}${i === at ? ' on' : ''}${i === at && pend ? ' pend' : ''}" style="width:${pc(W[i])}${i === at ? `;padding-${far ? 'right' : 'left'}:${side}` : ''}">${k.big ? `<s>${k.big}</s><s>${k.w}</s>` : k.w}</i>`).join('')}</span><u style="left:${pin}">지금</u>${Z.slice(1).map((k, i) => `<em style="left:${pc(upto(i + 1))}">${usd(k.lo, z.t)}<small> ${sgn((k.lo / z.close - 1) * 100, 1)}</small></em>`).join('')}</span>`;
  };
  const one = (z, half) => {
    const [a, b] = words(z, half), H = have(z), cor = COR[z.stage], q = H.Z[H.at].w;
    const A = z.freshBuy || z.state === 'buy' ? half ? '절반만' : cor ? '3분의 2만' : '' : '', B = z.freshSell ? z.freshSell[1].replace(' 팝니다', ' 팔기') : q === '위험' ? '모두 팔기' : q === '위험 시작' ? half ? '절반 남기기' : '3분의 1 팔기' : '';
    const cell = (w, r, t, c, o) => `<div class="on1 ${o ? 'own' : 'new'}${z.own && !o ? ' dim' : ''}"><p><span>${w}</span><b class="${c}${r[0].startsWith('마감') ? ' eve' : ''}">${r[0]}</b>${t && !r[0].includes(t) ? `<small>${t}</small>` : ''}</p>${strip(z, o)}</div>`;
    return cell('없다면', a, A, none(z).Z[none(z).at].c, 0) + cell('있다면', b, B, H.Z[H.at].c, 1) + '<button type="button" class="more" aria-expanded="false"></button>';
  };
  /* 하루 보통 움직임 안에 할 일이 바뀌는 값이 있는가. 사기까지, 팔기까지 */
  const nearBuy = z => z.state !== 'buy' && z.door && z.gate > z.close && z.gate / z.close - 1 <= z.vol ? {v: z.gate, d: (z.gate / z.close - 1) / z.vol, g: z.gate / z.close - 1, w: 'BUY'} : null;
  const nearSell = z => { if (z.state === 'avoid') return null; const L = [[z.sell, '위험'], ...(RUN[z.stage] && z.cut > z.sell * 1.001 && z.close >= z.cut ? [[z.cut, '위험 시작']] : [])].map(([v, w]) => ({v, w, g: 1 - v / z.close, d: (1 - v / z.close) / z.vol})).filter(x => x.d >= 0 && x.d <= 1).sort((a, b) => a.g - b.g); return L[0] };
  return {zones, mark, mini, full, words, one, nearBuy, nearSell};
};
if (typeof module !== 'undefined') module.exports = makeAct;
