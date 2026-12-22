/* 차트와 지표. 판정은 engine.py가 끝냈고, 여기 지표는 모두 화면에서 계산하는 참고용이다(200일 평균만 판정에 쓰인다). */
const makeChart = ({$, main, usd, sgn, day, esc, keep, LETTER, spy}) => {
  const last = a => a[a.length - 1], nz = v => v != null && Number.isFinite(v), f1 = z => z.toFixed(1);

  /* ── 계산 ── 앞부분의 모자란 칸은 null */
  const roll = (a, n, fn) => a.map((_, i) => { if (i < n - 1) return null; const w = a.slice(i - n + 1, i + 1); return w.every(nz) ? fn(w) : null });
  const mean = w => w.reduce((p, v) => p + v, 0) / w.length;
  const sma = (a, n) => roll(a, n, mean), top = (a, n) => roll(a, n, w => Math.max(...w)), low = (a, n) => roll(a, n, w => Math.min(...w));
  const smooth = (a, n, k) => { let y = null, q = []; return a.map(v => { if (!nz(v)) return null; if (y == null) { q.push(v); if (q.length < n) return null; return y = mean(q) } return y += (v - y) * k }) };
  const ema = (a, n) => smooth(a, n, 2 / (n + 1)), wilder = (a, n) => smooth(a, n, 1 / n);
  const zip = (a, b, fn) => a.map((v, i) => nz(v) && nz(b[i]) ? fn(v, b[i]) : null);
  const calc = C => {
    if (C.ind) return C.ind;
    const {o, h, l, c, v} = C, d = c.map((x, i) => i ? x - c[i - 1] : null);
    const up = wilder(d.map(x => x == null ? null : Math.max(x, 0)), 14), dn = wilder(d.map(x => x == null ? null : Math.max(-x, 0)), 14);
    const mid = sma(c, 20), sd = roll(c, 20, w => { const m = mean(w); return Math.sqrt(mean(w.map(x => (x - m) ** 2))) });
    const macd = zip(ema(c, 12), ema(c, 26), (a, b) => a - b), sig = ema(macd, 9);
    const hh = top(h, 14), ll = low(l, 14), k = sma(c.map((x, i) => hh[i] == null ? null : hh[i] === ll[i] ? 50 : (x - ll[i]) / (hh[i] - ll[i]) * 100), 3);
    const tr = c.map((x, i) => i ? Math.max(h[i], c[i - 1]) - Math.min(l[i], c[i - 1]) : null), atr = wilder(tr, 14);
    const pd = c.map((_, i) => i ? (h[i] - h[i - 1] > l[i - 1] - l[i] ? Math.max(h[i] - h[i - 1], 0) : 0) : null), md = c.map((_, i) => i ? (l[i - 1] - l[i] > h[i] - h[i - 1] ? Math.max(l[i - 1] - l[i], 0) : 0) : null);
    const pdi = zip(wilder(pd, 14), atr, (a, b) => b ? a / b * 100 : 0), mdi = zip(wilder(md, 14), atr, (a, b) => b ? a / b * 100 : 0);
    let s = 0; const obv = c.map((x, i) => s += i ? Math.sign(x - c[i - 1]) * v[i] : 0);
    const tp = c.map((x, i) => (h[i] + l[i] + x) / 3), mf = tp.map((x, i) => i ? [x > tp[i - 1] ? x * v[i] : 0, x < tp[i - 1] ? x * v[i] : 0] : null);
    const mfi = mf.map((_, i) => { if (i < 14) return null; let a = 0, b = 0; for (let j = i - 13; j <= i; j++) { a += mf[j][0]; b += mf[j][1] } return a + b ? a / (a + b) * 100 : 50 });
    const line = (n, m) => zip(top(h, n), low(l, n), (a, b) => (a + b) / 2), tk = line(9), kj = line(26), A = zip(tk, kj, (a, b) => (a + b) / 2), B = line(52);
    const shift = a => a.map((_, i) => i < 25 ? null : a[i - 25]);
    const S = spy(), at = S && new Map(S.t.map((t, i) => [t, S.c[i]])), rs = c.map((x, i) => at?.get(C.t[i]) ? x / at.get(C.t[i]) : null);
    return C.ind = {m20: mid, m60: sma(c, 60), m200: C.m, bu: zip(mid, sd, (a, b) => a + 2 * b), bl: zip(mid, sd, (a, b) => a - 2 * b),
      rsi: zip(up, dn, (a, b) => a + b ? a / (a + b) * 100 : 50), macd, sig, hist: zip(macd, sig, (a, b) => a - b), k, d: sma(k, 3),
      atr: zip(atr, c, (a, b) => a / b * 100), pdi, mdi, adx: wilder(zip(pdi, mdi, (a, b) => a + b ? Math.abs(a - b) / (a + b) * 100 : 0), 14),
      obv, obvm: sma(obv, 20), mfi, sa: shift(A), sb: shift(B), rs, rsm: sma(rs, 60), v20: sma(v, 20)};
  };
  const profile = (C, k0) => {                            // 보이는 기간의 가격대별 거래량
    const lo = Math.min(...C.l.slice(k0)), hi = Math.max(...C.h.slice(k0)), n = 24, q = Array(n).fill(0), w = (hi - lo) / n || 1;
    for (let i = k0; i < C.c.length; i++) q[Math.min(n - 1, Math.floor(((C.h[i] + C.l[i] + C.c[i]) / 3 - lo) / w))] += C.v[i];
    const j = q.indexOf(Math.max(...q)); return {q, lo, w, peak: lo + (j + .5) * w};
  };

  /* ── 지표: over는 봉 위에, 나머지는 아래 칸에. say는 [방향 −1·0·1, 지금 값, 쉬운 말] ── */
  const p0 = v => Math.round(v) + '';
  const IND = {
    ma: {n: '이동평균', over: 1, c: 'var(--m20)', say: (I, C) => { const c = last(C.c), a = [last(I.m20), last(I.m60), last(I.m200)], k = a.filter(x => c > x).length;
      return [k === 3 ? 1 : k ? 0 : -1, `${k}/3개 위`, k === 3 ? '한 달, 석 달, 열 달 평균보다 모두 비쌉니다.' : k ? '평균선 사이에 끼어 있습니다. 방향이 갈립니다.' : '한 달, 석 달, 열 달 평균보다 모두 쌉니다.'] }},
    bb: {n: '볼린저 밴드', over: 1, c: 'var(--band)', say: (I, C) => { const c = last(C.c), u = last(I.bu), l = last(I.bl), p = u > l ? (c - l) / (u - l) * 100 : 50;
      return [p > 100 ? 1 : p < 0 ? -1 : 0, `아래에서 ${p0(p)}%`, p > 100 ? '평소 움직이는 폭의 위쪽을 넘었습니다. 힘은 세지만 과열이기도 합니다.' : p < 0 ? '평소 움직이는 폭의 아래쪽을 벗어났습니다.' : p > 50 ? '평소 움직이는 폭 안에서 위쪽 절반에 있습니다.' : '평소 움직이는 폭 안에서 아래쪽 절반에 있습니다.'] }},
    ich: {n: '일목 구름', over: 1, c: 'var(--cloud)', say: (I, C) => { const c = last(C.c), a = Math.max(last(I.sa), last(I.sb)), b = Math.min(last(I.sa), last(I.sb));
      return c > a ? [1, '구름 위', '구름이 아래에서 받치는 모양입니다.'] : c < b ? [-1, '구름 아래', '구름이 위에서 누르는 모양입니다.'] : [0, '구름 속', '방향이 정해지지 않은 모양입니다.'] }},
    vp: {n: '매물대', over: 1, c: 'var(--soft)', say: (I, C, k0) => { const p = profile(C, k0).peak, c = last(C.c);
      return [0, C.f(p), c > p ? '거래가 가장 많았던 가격보다 위에 있습니다. 그 가격이 받침이 되곤 합니다.' : '거래가 가장 많았던 가격보다 아래에 있습니다. 그 가격에서 팔려는 사람이 많을 수 있습니다.'] }},
    vol: {n: '거래량', c: 'var(--soft)', say: (I, C) => { const r = last(C.v) / last(I.v20), u = last(C.c) >= C.c[C.c.length - 2];
      return [r > 1.5 ? u ? 1 : -1 : 0, `평소의 ${r.toFixed(1)}배`, r > 1.5 ? u ? '거래가 크게 늘면서 올랐습니다.' : '거래가 크게 늘면서 내렸습니다.' : r < .7 ? '거래가 한산합니다. 움직임에 힘이 덜 실렸습니다.' : '거래가 평소와 비슷합니다.'] }},
    rsi: {n: 'RSI', c: 'var(--m60)', say: I => { const r = last(I.rsi);
      return [r > 50 ? 1 : -1, p0(r), r > 70 ? '많이 올라 과열로 보는 자리입니다. 오르는 힘은 셉니다.' : r < 30 ? '많이 내려 과매도로 보는 자리입니다. 내리는 힘이 셉니다.' : r > 50 ? '최근 2주는 오르는 힘이 더 셉니다.' : '최근 2주는 내리는 힘이 더 셉니다.'] }},
    macd: {n: 'MACD', c: 'var(--m20)', say: I => { const h = last(I.hist), m = last(I.macd);
      return [h > 0 && m > 0 ? 1 : h < 0 && m < 0 ? -1 : 0, h > 0 ? '신호선 위' : '신호선 아래', h > 0 ? m > 0 ? '오름세이고 속도도 붙고 있습니다.' : '내림세지만 내리는 속도가 줄고 있습니다.' : m > 0 ? '오름세지만 속도가 줄고 있습니다.' : '내림세이고 속도도 붙고 있습니다.'] }},
    sto: {n: '스토캐스틱', c: 'var(--m20)', say: I => { const k = last(I.k), d = last(I.d);
      return [k > d ? 1 : -1, p0(k), k > 80 ? '최근 3주 가격 가운데 꼭대기 근처입니다.' : k < 20 ? '최근 3주 가격 가운데 바닥 근처입니다.' : k > d ? '최근 3주 범위의 중간에서 위로 향합니다.' : '최근 3주 범위의 중간에서 아래로 향합니다.'] }},
    adx: {n: 'ADX', c: 'var(--ink)', say: I => { const a = last(I.adx), u = last(I.pdi) > last(I.mdi);
      return [a > 20 ? u ? 1 : -1 : 0, p0(a), a > 20 ? u ? '오르는 쪽으로 추세가 뚜렷합니다.' : '내리는 쪽으로 추세가 뚜렷합니다.' : '뚜렷한 추세 없이 오르내립니다.'] }},
    obv: {n: 'OBV', c: 'var(--m60)', say: I => { const u = last(I.obv) > last(I.obvm);
      return [u ? 1 : -1, u ? '한 달 평균 위' : '한 달 평균 아래', u ? '오른 날에 거래가 더 많이 몰렸습니다.' : '내린 날에 거래가 더 많이 몰렸습니다.'] }},
    mfi: {n: 'MFI', c: 'var(--m20)', say: I => { const r = last(I.mfi);
      return [r > 50 ? 1 : -1, p0(r), r > 80 ? '돈이 한꺼번에 들어와 과열로 보는 자리입니다.' : r < 20 ? '돈이 한꺼번에 빠져 과매도로 보는 자리입니다.' : r > 50 ? '최근 3주는 들어온 돈이 더 많습니다.' : '최근 3주는 빠져나간 돈이 더 많습니다.'] }},
    rs: {n: '시장 대비', c: 'var(--ink)', say: I => { const n = I.rs.length, r = nz(last(I.rs)) && nz(I.rs[n - 64]) ? (last(I.rs) / I.rs[n - 64] - 1) * 100 : null;
      return r == null ? [0, '없음', '견줄 시장 자료가 없습니다.'] : [r > 0 ? 1 : -1, sgn(r), r > 0 ? '석 달 동안 S&P 500보다 강했습니다.' : '석 달 동안 S&P 500보다 약했습니다.'] }},
    atr: {n: '하루 변동폭', c: 'var(--m60)', say: I => { const a = last(I.atr), q = I.atr.filter(nz), p = q.filter(x => x < a).length / q.length;
      return [0, a.toFixed(1) + '%', p > .8 ? '1년 가운데 가장 출렁이는 때입니다. 적게 사는 편이 안전합니다.' : p < .2 ? '1년 가운데 가장 조용한 때입니다.' : '출렁임이 평소 수준입니다.'] }}};
  let on = new Set(keep.get('ind', ['ma', 'vol', 'rsi']).filter(k => IND[k])), span = keep.get('span', 130);
  const chip = k => `<button type="button" data-i="${k}" aria-pressed="${on.has(k)}"><i style="background:${IND[k].c}"></i>${IND[k].n}</button>`;

  const frame = (o, t) => `<div class="bar"><div class="seg" role="group" aria-label="차트 기간">${[[65, '3개월'], [130, '6개월'], [260, '1년']].map(([d, l]) => `<button type="button" data-d="${d}" aria-pressed="${span === d}">${l}</button>`).join('')}</div><p class="key" id="key"></p><button type="button" class="pickind" aria-expanded="false">지표 고르기</button></div>
      <div class="plot"><svg role="img" aria-label="${esc(o.subject.name)} 일봉 차트. 종가 ${usd(o.detail.numbers.close, t)}, 파는 선 ${usd(o.detail.numbers.sell, t)}"></svg><div class="tip" hidden></div></div>
      <div class="chips"><div role="group" aria-label="차트 위에 겹칠 지표"><span>차트 위</span>${Object.keys(IND).filter(k => IND[k].over).map(chip).join('')}</div><div role="group" aria-label="차트 아래 칸에 넣을 지표"><span>아래 칸</span>${Object.keys(IND).filter(k => !IND[k].over).map(chip).join('')}</div></div>`;

  const W = {'1': ['up', '▲ 오름'], '0': ['mid', '중립'], '-1': ['down', '▼ 내림']};
  const read_ = o => { const C = o.chart; C.f = v => usd(v, o.subject.ticker); const I = calc(C), k0 = Math.max(0, C.t.length - 260); return Object.keys(IND).map(k => [k, IND[k].say(I, C, k0)]) };
  const tally = o => { const R = read_(o), cnt = d => R.filter(x => x[1][0] === d).length;
    return `<div class="tally" role="img" aria-label="오름 ${cnt(1)}개, 중립 ${cnt(0)}개, 내림 ${cnt(-1)}개">${[1, 0, -1].map(d => cnt(d) ? `<span class="${W[d][0]}" style="flex:${cnt(d)}">${W[d][1]} ${cnt(d)}</span>` : '').join('')}</div><p class="sub">참고용입니다. 판정에는 200일 평균과 1년 흐름만 쓰입니다.</p>` };
  const rows = o => read_(o).map(([k, [d, v, s]]) => `<div class="ind"><b>${IND[k].n}</b><span class="lean ${W[d][0]}">${W[d][1]}</span><em>${v}</em><p>${s}</p></div>`);

  let room = 9;                                            // 아래 칸이 몇 개까지 들어가나
  const bind = (o, t) => {
    const mark = () => main.querySelectorAll('.chips button').forEach(x => x.setAttribute('aria-pressed', on.has(x.dataset.i)));
    main.querySelectorAll('.seg button').forEach(b => b.onclick = () => { span = +b.dataset.d; keep.set('span', span); main.querySelectorAll('.seg button').forEach(x => x.setAttribute('aria-pressed', x === b)); draw(o, t) });
    main.querySelectorAll('.chips button').forEach(b => b.onclick = () => { const k = b.dataset.i;
      if (on.has(k)) on.delete(k); else { on.add(k); const low = [...on].filter(x => !IND[x].over); if (!IND[k].over) low.slice(0, Math.max(0, low.length - room)).forEach(x => on.delete(x)) }   // 자리가 모자라면 먼저 켠 것부터 뺀다
      keep.set('ind', [...on]); mark(); draw(o, t) });
    const pop = $('.pickind'), chips = $('.chips'); pop.onclick = () => { const q = chips.classList.toggle('show'); pop.setAttribute('aria-expanded', q); pop.textContent = q ? '닫기' : '지표 고르기' };
  };

  const draw = (o, t) => {
    const box = $('.plot'); if (!box) return;
    const C = o.chart, n = o.detail.numbers, I = calc(C), N = Math.min(span, C.t.length), k0 = C.t.length - N, W = box.clientWidth, H = box.clientHeight, small = W < 480;
    if (W < 50 || H < 120) return;
    const PH = small ? 64 : Math.min(96, Math.max(76, H * .13)), R = small ? 82 : 100, T = 18, ribbon = 10; room = Math.max(1, Math.floor((H - ribbon - 34 - Math.max(150, H * .42)) / PH));
    const panes = [...on].filter(k => !IND[k].over).slice(-room), PB = H - 22 - panes.length * PH - ribbon - 12, B = PB - 6;
    const svg = $('svg', box), tip = $('.tip', box), step = (W - R) / N, x = i => (i + .5) * step, bw = Math.max(1, step * .68), at = a => a.slice(k0);
    const [o_, h, l, c, v, d] = ['o', 'h', 'l', 'c', 'v', 't'].map(k => at(C[k])), s = C.s.slice(k0), P = Object.fromEntries(Object.entries(I).map(([k, a]) => [k, at(a)]));
    const rise = i => c[i] >= o_[i] ? 'var(--up)' : 'var(--down)';
    let lo = Math.min(...l), hi = Math.max(...h);
    const r0 = hi - lo, prev = C.c[C.c.length - 2], tags = [[n.sell, '파는 선', 'var(--stop)', 'var(--on)'], [n.close, '종가', 'var(--ink)', 'var(--bg)']];
    if (n.need > n.close * 1.0001) tags.push([n.need, '살 가격', 'var(--go)', 'var(--on)']);
    tags.forEach(([p]) => { if (p > hi && p < hi + r0 * .6) hi = p; if (p < lo && p > lo - r0 * .6) lo = p });
    const pad = (hi - lo) * .07; hi += pad; lo -= pad;
    const y = p => T + (hi - p) / (hi - lo) * (B - T);
    const path = (a, Y, lim) => { let p = '', pen = 0; a.forEach((q, i) => { if (!nz(q) || lim && (q > hi || q < lo)) return pen = 0; p += (pen ? 'L' : 'M') + f1(x(i)) + ' ' + f1(Y(q)); pen = 1 }); return p };
    const stroke = (a, col, w = 2, Y = y, lim = 1, x_ = '') => `<path d="${path(a, Y, lim)}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linejoin="round" ${x_}/>`;
    const area = (a, b, col, op) => { const q = a.map((p, i) => nz(p) && nz(b[i]) ? i : -1).filter(i => i >= 0); return q.length ? `<path clip-path="url(#pc)" d="M${q.map(i => f1(x(i)) + ' ' + f1(y(a[i]))).join('L')}L${q.slice().reverse().map(i => f1(x(i)) + ' ' + f1(y(b[i]))).join('L')}Z" fill="${col}" opacity="${op}"/>` : '' };
    let g = `<defs><clipPath id="pc"><rect width="${W - R}" height="${B}"/></clipPath></defs>`;

    // 눈금: 달과 가격
    const bot = H - 22;
    for (let i = 1; i < N; i++) if (d[i].slice(0, 7) !== d[i - 1].slice(0, 7) && (span < 200 && !small || +d[i].slice(5, 7) % 3 === 1 || span < 90)) g += `<line x1="${f1(x(i))}" x2="${f1(x(i))}" y1="${T}" y2="${bot}" stroke="var(--grid)"/><text x="${f1(Math.min(x(i) + 4, W - R - 26))}" y="${H - 5}" fill="var(--soft)" font-size="13">${+d[i].slice(5, 7)}월</text>`;
    // 이름표 자리를 먼저 잡고, 가격 눈금은 겹치지 않는 곳에만 적는다
    const L = tags.map(([p, a, col, tx]) => ({p, a, col, tx, y0: Math.min(B - 4, Math.max(T + 4, y(p))), off: p > hi ? ' ↑' : p < lo ? ' ↓' : ''})).sort((a, b) => a.y0 - b.y0);
    L.forEach((z, i) => z.y = i ? Math.max(z.y0, L[i - 1].y + 42) : Math.max(z.y0, 21)); for (let i = L.length - 1, m_ = B - 8; i >= 0; i--) { L[i].y = Math.min(L[i].y, m_); m_ = L[i].y - 42 }
    const raw = (hi - lo) / 5, e10 = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 2.5, 5, 10].map(k => k * e10).find(k => k >= raw);
    for (let p = Math.ceil(lo / st) * st; p < hi; p += st) { const Y = y(p); g += `<line x1="0" x2="${W - R}" y1="${f1(Y)}" y2="${f1(Y)}" stroke="var(--grid)"/>`; if (L.every(z => Math.abs(z.y - Y) > 30)) g += `<text x="${W - R + 8}" y="${f1(Y + 4)}" font-size="13" fill="var(--soft)">${usd(p, t).replace(/\.00$/, '')}</text>` }

    // 봉 뒤에 까는 지표
    if (on.has('vp')) { const p = profile(C, k0), m = Math.max(...p.q); p.q.forEach((q, i) => { const a = y(p.lo + (i + 1) * p.w), w = q / m * (W - R) * .3; g += `<rect x="${f1(W - R - w)}" y="${f1(a + 1)}" width="${f1(w)}" height="${f1(Math.max(1, y(p.lo + i * p.w) - a - 2))}" fill="var(--soft)" opacity="${q === m ? .42 : .2}"/>` }) }
    if (on.has('ich')) g += area(P.sa, P.sb, 'var(--cloud)', .24) + stroke(P.sa, 'var(--cloud)', 1.2) + stroke(P.sb, 'var(--cloud)', 1.2, y, 1, 'stroke-dasharray="4 3"');
    if (on.has('bb')) g += area(P.bu, P.bl, 'var(--band)', .13) + stroke(P.bu, 'var(--band)', 1.4) + stroke(P.bl, 'var(--band)', 1.4);
    for (let i = 0; i < N; i++) { const a = y(Math.max(o_[i], c[i])), b = Math.max(1.2, y(Math.min(o_[i], c[i])) - a), q = rise(i); g += `<path d="M${f1(x(i))} ${f1(y(h[i]))}V${f1(y(l[i]))}" stroke="${q}" stroke-width="${bw > 4 ? 1.4 : 1}"/><rect x="${f1(x(i) - bw / 2)}" y="${f1(a)}" width="${f1(bw)}" height="${f1(b)}" rx="${bw > 5 ? 1.2 : 0}" fill="${q}"/>` }
    if (on.has('ma')) g += stroke(P.m20, 'var(--m20)') + stroke(P.m60, 'var(--m60)');
    g += stroke(P.m200, 'var(--ink)', 2.6);
    // 기간 안의 최고와 최저
    [[h.indexOf(Math.max(...h)), h, '최고', -7], [l.indexOf(Math.min(...l)), l, '최저', 17]].forEach(([i, a, w, dy]) => { const X = x(i), e = X > (W - R) * .7 ? 'end' : X < (W - R) * .3 ? 'start' : 'middle'; g += `<text class="halo" x="${f1(X)}" y="${f1(Math.min(y(a[i]) + dy, B - 1))}" text-anchor="${e}" font-size="13" font-weight="600" fill="var(--ink)">${w} ${usd(a[i], t)}</text>` });
    L.forEach(z => { const X = W - R + 6;
      if (!z.off) g += `<path d="M0 ${f1(z.y0)}H${W - R}L${X} ${f1(z.y)}" fill="none" stroke="${z.col}" stroke-width="${z.a === '종가' ? 1 : 2.2}" ${z.a === '종가' ? 'stroke-dasharray="2 4"' : z.a === '파는 선' ? 'stroke-dasharray="8 4"' : ''}/>`;
      g += `<rect x="${X}" y="${f1(z.y - 19)}" width="${R - 6}" height="38" rx="8" fill="${z.col}"/><text x="${X + 8}" y="${f1(z.y - 4)}" font-size="13" fill="${z.tx}">${z.a}${z.off}</text><text x="${X + 8}" y="${f1(z.y + 13)}" font-size="${usd(z.p, t).length > 8 ? 13 : 15}" font-weight="700" fill="${z.tx}">${usd(z.p, t)}</text>` });
    // 신호 띠
    for (let i = 0, j; i < N; i = j) { for (j = i; j < N && LETTER[s[j]] === LETTER[s[i]]; j++); if (LETTER[s[i]]) g += `<rect x="${f1(i * step)}" y="${PB}" width="${f1((j - i) * step)}" height="${ribbon}" fill="var(--${LETTER[s[i]]})"/>` }
    if (!small) g += `<text x="${W - R + 8}" y="${PB + 10}" font-size="13" fill="var(--soft)">신호</text>`;

    // 아래 칸
    const read = {};
    panes.forEach((k, z) => {
      const t0 = PB + ribbon + 12 + z * PH, a0 = t0 + 24, b0 = t0 + PH - 6, col = IND[k].c; let lo_, hi_, q = '', lab = [];
      const Y = p => b0 - (p - lo_) / (hi_ - lo_ || 1) * (b0 - a0), rng = (...a) => { const f = a.flat().filter(nz); lo_ = Math.min(...f); hi_ = Math.max(...f) };
      const guide = (p, w = p) => { q += `<line x1="0" x2="${W - R}" y1="${f1(Y(p))}" y2="${f1(Y(p))}" stroke="var(--line)" stroke-dasharray="3 3"/>`; lab.push([Y(p), w]) };
      const ln = (a, cl, w = 2) => q += stroke(a, cl, w, Y, 0), num = (...a) => i => a.map(([b, f]) => nz(b[i]) ? f(b[i]) : '').join(' ');
      if (k === 'vol') { lo_ = 0; hi_ = Math.max(...v) || 1; for (let i = 0; i < N; i++) q += `<rect x="${f1(x(i) - bw / 2)}" y="${f1(Y(v[i]))}" width="${f1(bw)}" height="${f1(b0 - Y(v[i]))}" fill="${rise(i)}" opacity=".62"/>`; ln(P.v20, 'var(--ink)', 1.4); const big = x => x >= 1e8 ? (x / 1e8).toFixed(1) + '억 주' : Math.round(x / 1e4).toLocaleString() + '만 주'; read[k] = num([v, big]) }
      if (k === 'rsi' || k === 'mfi') { [lo_, hi_] = [0, 100]; const lim = k === 'rsi' ? [30, 70] : [20, 80]; q += `<rect width="${W - R}" y="${f1(Y(lim[1]))}" height="${f1(Y(lim[0]) - Y(lim[1]))}" fill="var(--panel)"/>`; lim.forEach(p => guide(p)); ln(P[k], col); read[k] = num([P[k], p0]) }
      if (k === 'sto') { [lo_, hi_] = [0, 100]; guide(20); guide(80); ln(P.d, 'var(--soft)', 1.4); ln(P.k, col); read[k] = num([P.k, p0]) }
      if (k === 'macd') { rng(P.macd, P.sig, P.hist, [0]); P.hist.forEach((p, i) => { if (nz(p)) q += `<rect x="${f1(x(i) - bw / 2)}" y="${f1(Math.min(Y(p), Y(0)))}" width="${f1(bw)}" height="${f1(Math.abs(Y(p) - Y(0)))}" fill="var(--${p > 0 ? 'up' : 'down'})" opacity=".45"/>` }); guide(0); ln(P.sig, 'var(--soft)', 1.4); ln(P.macd, col); read[k] = num([P.macd, p => p.toFixed(2)]) }
      if (k === 'adx') { rng(P.adx, P.pdi, P.mdi, [0, 40]); guide(20); ln(P.pdi, 'var(--up)', 1.3); ln(P.mdi, 'var(--down)', 1.3); ln(P.adx, col); read[k] = num([P.adx, p0]) }
      if (k === 'obv') { rng(P.obv, P.obvm); ln(P.obvm, 'var(--soft)', 1.4); ln(P.obv, col); read[k] = i => nz(P.obvm[i]) ? P.obv[i] > P.obvm[i] ? '평균 위' : '평균 아래' : '' }
      if (k === 'rs' && P.rs.some(nz)) { const b = P.rs.find(nz), a = P.rs.map(p => nz(p) ? (p / b - 1) * 100 : null); rng(a, [0]); guide(0, '0%'); ln(a, col); read[k] = num([a, p => sgn(p)]) }
      if (k === 'atr') { rng(P.atr, [0]); ln(P.atr, col); read[k] = num([P.atr, p => p.toFixed(1) + '%']) }
      g += `<line x1="0" x2="${W}" y1="${t0}" y2="${t0}" stroke="var(--line)"/>${q}<text x="0" y="${t0 + 17}" font-size="13" font-weight="700" fill="var(--ink)">${IND[k].n}<tspan dx="7" font-weight="500" id="v_${k}">${read[k]?.(N - 1) ?? '자료 없음'}</tspan></text>`;
      lab.forEach(([Y_, w]) => g += `<text x="${W - R + 8}" y="${f1(Y_ + 4)}" font-size="13" fill="var(--soft)">${w}</text>`);
    });
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.innerHTML = g + `<line class="cur" y1="${T}" y2="${bot}" stroke="var(--ink)" visibility="hidden"/>`;
    const key = [['var(--ink)', '200일', P.m200]]; if (on.has('ma')) key.unshift(['var(--m20)', '20일', P.m20], ['var(--m60)', '60일', P.m60]);
    $('#key').innerHTML = key.map(([q, w]) => `<span><i style="border-color:${q}"></i>${w}</span>`).join('') + '<span>평균</span>';

    const cur = $('.cur', svg), WORD = {go: '사도 됨', slow: '기다리기', stop: '팔 때'}, put = i => panes.forEach(k => { const e = $('#v_' + k); if (e && read[k]) e.textContent = read[k](i) });
    svg.onpointermove = svg.onpointerdown = e => { const i = Math.min(N - 1, Math.max(0, Math.floor((e.clientX - svg.getBoundingClientRect().left) / step)));
      cur.setAttribute('x1', x(i)); cur.setAttribute('x2', x(i)); cur.setAttribute('visibility', 'visible'); tip.hidden = false; put(i);
      const ch = i || k0 ? (c[i] / C.c[k0 + i - 1] - 1) * 100 : 0;
      tip.innerHTML = `<b>${day(d[i])}</b> ${usd(c[i], t)} ${ch > 0 ? '▲' : ch < 0 ? '▼' : ''} ${sgn(ch)}<br>${LETTER[s[i]] ? `<i class="dot ${LETTER[s[i]]}"></i> ${WORD[LETTER[s[i]]]}, ` : ''}고 ${usd(h[i], t)} 저 ${usd(l[i], t)}`;
      tip.style.left = (x(i) > (W - R) / 2 ? 0 : W - R - tip.offsetWidth) + 'px' };
    svg.onpointerleave = () => { tip.hidden = true; cur.setAttribute('visibility', 'hidden'); put(N - 1) };
  };
  return {frame, tally, rows, bind, draw};
};
