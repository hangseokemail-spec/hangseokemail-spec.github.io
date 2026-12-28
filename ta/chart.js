/* 석스 차트: 파일 하나로 도는 차트 부품. 타점과 석스 콜이 함께 쓴다.
     const k = seoksChart(상자, 티커 json, {size: 'full' | 'mini', spy: SPY.json의 chart})
     k.set(새 티커 json)   k.draw()   k.destroy()      같은 종목이면 보던 자리와 확대를 그대로 둔다
     오늘 봉: 티커 json에 today {t: '2026-12-22', o, h, l, c, v, at, s, done}. 마지막 봉보다 새 날일 때만 붙는다.
       at은 시각(초 또는 '05:21'), s는 그 값으로 낸 판정(B W E A), done은 장이 끝난 값. o h l v s는 없어도 된다.
       끝나지 않은 봉에는 매수·매도 화살표를 찍지 않고, 거래량이 없으면 거래량 지표는 전날까지만 그린다. SPY의 chart에도 today를 붙이면 시장 대비가 이어진다.
     tags: () => [[가격, 말, 바탕색, 글자색]]를 넘기면 가격표를 부르는 쪽이 정한다(브리프 종목 화면). 이때 타점의 선은 그리지 않는다.
     tuck: true면 자리가 넓어도 지표 목록을 옆에 펴지 않는다. tagw: 가격표 칸의 폭. now: () => [말, 바탕색, 글자색]이면 지금 값의 표를 바꾼다. lines: [[날짜, 값, 날짜, 값, 이름]]이면 일봉에 빗금 선을 긋는다
     seoksChart.reads(티커 json, spy)   화면 없이 읽은 값만: [{key, name, dir −1·0·1, value, say}]
   상자 크기가 바뀌면 스스로 다시 그린다. 한 화면에 여럿 띄워도 된다(id와 전역 변수를 쓰지 않음).
   색은 화면의 --ink --soft --line --bg --up --down을 따르고 없으면 제 색을 쓴다.
   판정은 engine.py가 끝냈다. 여기 지표는 모두 화면에서 계산하는 참고용이고, 판정에는 200일 평균만 쓰인다. */
(() => {
  const CSS = `
.skc,.skc-t{--ku:var(--up,light-dark(#d23b2f,#ff7467));--kd:var(--down,light-dark(#2f62cf,#7da5ff));--ki:var(--ink,light-dark(#10130f,#f1f3ee));--ks:var(--soft,light-dark(#5a6058,#a5ada1));--kl:var(--line,light-dark(#dfe2dc,#30352e));--kb:var(--bg,light-dark(#fff,#121411));
--kp:color-mix(in oklab,var(--ki) 6%,var(--kb));--kg:color-mix(in oklab,var(--ki) 7%,var(--kb));--k5:light-dark(#c3c8cf,#5d646d);--k20:light-dark(#b8925a,#cfae7a);--k60:light-dark(#8b7aa8,#b3a3cf);--k120:light-dark(#8b929c,#8d95a0);--kt:light-dark(#7f93a8,#93a7bc);--ka:light-dark(#a5748b,#cc9db2);--kj:light-dark(#858b5c,#b5bb8a);--kc:light-dark(#8388b0,#a3a8cc);--imacd:light-dark(#a2754f,#d1a57f);--isto:light-dark(#5a8aa3,#8bb8cf);--iobv:light-dark(#96709a,#c4a0c8);--irsi:light-dark(#558a7e,#87b9ae);--imfi:light-dark(#858b5c,#b5bb8a);--idis:light-dark(#6a6796,#a9a6d0);--iatr:light-dark(#7d6552,#b89f8a);--iadx:light-dark(#587560,#92b09a);--ksig:light-dark(#9aa0a8,#8d949c);
--kgo:light-dark(var(--ans-buy,#0b8a4b),#5fcf95);--kslow:light-dark(var(--ans-wait,#d49500),#e3b81f);--kslowt:light-dark(var(--ans-wait-ink,#8a5f00),#f0c04a);--kstop:light-dark(var(--ans-sell,#d6332a),#ff7467);--ksome:light-dark(#eba69f,#b5564d);--kon:light-dark(#fff,#121411)}
.skc{display:grid;grid-template:minmax(0,1fr)/minmax(0,1fr);width:100%;height:100%;min-height:0;min-width:0;color:var(--ki);font-size:14px;line-height:1.4;font-variant-numeric:tabular-nums;word-break:keep-all;text-align:left;letter-spacing:0}
.skc *{box-sizing:border-box;min-width:0}.skc p{margin:0}.skc button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;margin:0}
.skc :focus-visible{outline:3px solid var(--ki);outline-offset:-3px}
.skc.wide{grid-template-columns:minmax(0,1fr) 316px;gap:24px}
.skc-m{display:flex;flex-direction:column;min-height:0;position:relative}
.skc-b{display:flex;align-items:center;gap:4px 14px;flex-wrap:wrap}.skc-g{display:flex}
.skc-g button,.skc .skc-x{min-height:44px;padding:0 12px;border-radius:6px;font-weight:600;color:var(--ks);white-space:nowrap}.skc-g button[aria-pressed=true],.skc .skc-x[aria-pressed=true],.skc .skc-x[aria-expanded=true]{background:var(--kp) padding-box;border:solid transparent;border-width:6px 0;color:var(--ki)}
.skc-e{margin-left:auto;display:flex}
.skc-r{display:flex;flex-wrap:wrap;gap:0 12px;min-height:22px;color:var(--ks);font-size:14px}.skc-r b{color:var(--ki);font-weight:600}.skc-r .u,.skc-r .u b{color:var(--ku)}.skc-r .d,.skc-r .d b{color:var(--kd)}
.skc-r i{display:inline-block;width:14px;border-top:3px solid;vertical-align:4px;margin-right:5px}
.skc-p{flex:1;min-height:120px;position:relative;margin-top:4px}.skc-p svg{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;user-select:none;-webkit-user-select:none;cursor:crosshair;font-family:inherit}.skc-p svg.pan{cursor:grabbing}
.skc text{paint-order:stroke;stroke:var(--kb);stroke-width:0;stroke-linejoin:round}.skc text.h{stroke-width:4px}.skc.slim text.h{stroke-width:7px}
.skc-m{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}.skc-p svg *{pointer-events:none}
.skc-t{position:absolute;z-index:3;top:2px;max-width:min(66%,420px);padding:7px 11px;border-radius:6px;background:color-mix(in oklab,var(--kb) 97%,transparent);border:1px solid var(--kl);color:var(--ki);font-size:14px;line-height:1.45;word-break:keep-all;pointer-events:none;-webkit-user-select:none;user-select:none}.skc-t[hidden]{display:none}.skc-t p{margin:0}.skc-t span{color:var(--ks)}.skc-t b{font-weight:700}.skc-t .u{color:var(--ku)}.skc-t .d{color:var(--kd)}
.skc .skc-v{position:absolute;padding:0;border-radius:4px;touch-action:manipulation}.skc .skc-v:hover{box-shadow:0 0 0 1.5px var(--ks)}.skc .skc-v:focus-visible{outline-offset:1px}
.skc-n{color:var(--ks);font-size:13px;padding-top:2px}.skc-n[hidden]{display:none}
.skc-c{display:flex;flex-wrap:wrap;gap:0 2px;align-items:center;margin-top:4px}.skc-c>span{color:var(--ks);width:52px;flex:none}
.skc-c button{min-height:44px;padding:0 10px;border-radius:6px;color:var(--ks);font-weight:500;white-space:nowrap}.skc-c button i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:6px;opacity:.4}.skc-c button[aria-pressed=true]{background:var(--kp);color:var(--ki);font-weight:600}.skc-c button[aria-pressed=true] i{opacity:1}
.skc.tuck .skc-b{order:-2}.skc.tuck .skc-k{display:none;order:-1;border-bottom:1px solid var(--kl);padding:0 0 6px;margin-bottom:6px}.skc.tuck .skc-k.on{display:block}
.skc.slim .skc-b{gap:0 2px;order:-2}.skc.slim .skc-g button,.skc.slim .skc-x{padding:0 8px}.skc.slim .skc-p svg{touch-action:pan-y}
/* 지표 고르기는 차트를 덮지 않게 차트 위에 놓는다. 휴대폰에서는 이름이 잘리지 않게 칸을 맞춘다 */
.skc.slim .skc-k{border:0;padding:0;margin:0}.skc.slim .skc-c{display:grid;grid-template-columns:repeat(auto-fill,minmax(90px,1fr));gap:2px;margin-top:4px}.skc.slim .skc-c>span{grid-column:1/-1;width:auto;font-size:13px;line-height:18px}.skc.slim .skc-c button{min-height:36px;padding:0 4px;font-size:13px;letter-spacing:-.04em;text-align:left}.skc.slim .skc-c button i{width:8px;height:8px;margin-right:4px}
.skc-s{display:flex;flex-direction:column;min-height:0;border-left:1px solid var(--kl);padding-left:20px}
.skc-s h3{margin:0;font-size:14px;font-weight:600;color:var(--ks);padding:6px 0 4px}.skc-s>div{display:flex;flex-direction:column;border-top:1px solid var(--kl);flex:0 1 auto;min-height:0;margin:0 -8px;padding:0 8px}
.skc-f{display:flex;justify-content:space-between;gap:10px;align-items:center;width:100%;min-height:32px;padding:3px 0;text-align:left}.skc-f b{font-weight:600;text-align:right}.skc-f .u{color:var(--ku)}.skc-f .d{color:var(--kd)}.skc-f>span{color:var(--ks)}
.skc-s button.skc-f{flex:0 1 44px;min-height:30px;padding:3px 8px;margin:0 -8px;width:calc(100% + 16px);border-radius:6px}.skc-s button.skc-f>span i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:8px;opacity:.35}.skc-s button.skc-f[aria-pressed=true]{background:var(--kp)}.skc-s button.skc-f[aria-pressed=true]>span{color:var(--ki);font-weight:600}.skc-s button.skc-f[aria-pressed=true]>span i{opacity:1}
.skc-h{display:flex;gap:28px;font-size:14px;line-height:1.4;font-variant-numeric:tabular-nums}.skc-h p{margin:0;white-space:nowrap}.skc-h span{display:block;color:var(--soft,light-dark(#5a6058,#a5ada1))}.skc-h b{font-weight:700;font-size:15px}.skc-h .u{color:var(--up,light-dark(#e0334c,#ff6b7d))}.skc-h .d{color:var(--down,light-dark(#2b6be4,#6aa0ff))}
.skc-w{margin-top:auto;border-top:1px solid var(--kl);padding-top:10px;min-height:92px;font-size:15px;line-height:1.5}.skc-w b{display:block}
.skc.mini{cursor:pointer}.skc.mini .skc-p{margin:0;min-height:0}.skc.mini svg{cursor:pointer;touch-action:auto}
.skc-d,.skc-d *{box-sizing:border-box}.skc-d{width:100vw;height:100dvh;max-width:none;max-height:none;border:0;padding:16px max(24px,env(safe-area-inset-right)) 16px max(24px,env(safe-area-inset-left));margin:0;background:var(--bg,light-dark(#fff,#121411));color:var(--ink,light-dark(#10130f,#f1f3ee));overflow:hidden}
.skc-d[open]{display:grid;grid-template-rows:auto minmax(0,1fr)}.skc-d header{display:flex;align-items:center;gap:16px 36px;padding:0 0 8px;margin:0;border:0;background:none;position:static}.skc-d h2{margin:0;font-size:24px;line-height:1.3;font-weight:700;letter-spacing:-.02em}.skc-d header button{margin-left:auto;flex:none;white-space:nowrap;min-height:44px;padding:0 18px;border-radius:6px;border:0;background:var(--ink,light-dark(#10130f,#f1f3ee));color:var(--bg,light-dark(#fff,#121411));font:inherit;font-weight:700;cursor:pointer}
@media(max-height:860px){.skc-s .skc-w{display:none}.skc-s button.skc-f{min-height:27px}.skc-d{padding-top:8px;padding-bottom:8px}}
@media(max-width:600px){.skc-d{padding:10px 14px}.skc-d h2{font-size:18px;min-width:0}.skc-d header{gap:12px}}
/* 휴대폰의 큰 창: 지표 고르기를 열면 차트를 누르지 않고 창 안을 밀어 읽는다 */
@media(max-width:600px),(max-width:999px) and (max-height:559px){.skc-d{overflow:auto}.skc-d[open]{grid-template-rows:auto auto;align-content:start}.skc-d header{position:sticky;top:-10px;z-index:4;background:inherit}.skc-d>div,.skc-d .skc,.skc-d .skc-m{height:auto;min-height:0}.skc-d .skc-p{flex:none;height:max(300px,calc(100dvh - 290px))}}
@media(max-width:1500px){.skc-d .skc-h p:first-child,.skc-d .skc-h p:last-child{display:none}}`;

  /* ── 계산 ── 앞부분의 모자란 칸은 null */
  const last = a => a[a.length - 1], nz = v => v != null && Number.isFinite(v), lastI = a => { let i = a.length - 1; while (i > 0 && !nz(a[i])) i--; return i }, ok = a => a[lastI(a)], f1 = z => z.toFixed(1), p0 = v => Math.round(v) + '';
  const mean = w => w.reduce((p, v) => p + v, 0) / w.length;
  const roll = (a, n, fn) => a.map((_, i) => { if (i < n - 1) return null; const w = a.slice(i - n + 1, i + 1); return w.every(nz) ? fn(w) : null });
  const sma = (a, n) => roll(a, n, mean), top = (a, n) => roll(a, n, w => Math.max(...w)), low = (a, n) => roll(a, n, w => Math.min(...w));
  const smooth = (a, n, k, z) => { let y = z ?? null, q = []; return a.map((v, i) => { if (!i && z != null) return z; if (!nz(v)) return null; if (y == null) { q.push(v); if (q.length < n) return null; return y = mean(q) } return y += (v - y) * k }) };
  const ema = (a, n, z) => smooth(a, n, 2 / (n + 1), z), wilder = (a, n, z) => smooth(a, n, 1 / n, z);   // z는 첫 봉에서의 값(carry.py)
  const zip = (a, b, fn) => a.map((v, i) => nz(v) && nz(b[i]) ? fn(v, b[i]) : null);
  const LAG = 25;                                          // 일목 구름은 오늘을 포함해 26봉 앞에 그린다
  const calc = (C, S) => {
    const {o, h, l, c, v, z = {}} = C, n = c.length, d = c.map((x, i) => i ? x - c[i - 1] : null);
    const up = wilder(d.map(x => x == null ? null : Math.max(x, 0)), 14, z.up), dn = wilder(d.map(x => x == null ? null : Math.max(-x, 0)), 14, z.dn);
    const mid = sma(c, 20), sd = roll(c, 20, w => { const m = mean(w); return Math.sqrt(mean(w.map(x => (x - m) ** 2))) });
    const macd = zip(ema(c, 12, z.e12), ema(c, 26, z.e26), (a, b) => a - b), sig = ema(macd, 9, z.sig);
    const hh = top(h, 14), ll = low(l, 14), k = sma(c.map((x, i) => hh[i] == null ? null : hh[i] === ll[i] ? 50 : (x - ll[i]) / (hh[i] - ll[i]) * 100), 3);
    const tr = c.map((x, i) => i ? Math.max(h[i], c[i - 1]) - Math.min(l[i], c[i - 1]) : null), atr = wilder(tr, 14, z.tr), atr10 = wilder(tr, 10);
    const pd = c.map((_, i) => i ? (h[i] - h[i - 1] > l[i - 1] - l[i] ? Math.max(h[i] - h[i - 1], 0) : 0) : null), md = c.map((_, i) => i ? (l[i - 1] - l[i] > h[i] - h[i - 1] ? Math.max(l[i - 1] - l[i], 0) : 0) : null);
    const pdi = zip(wilder(pd, 14, z.pd), atr, (a, b) => b ? a / b * 100 : 0), mdi = zip(wilder(md, 14, z.md), atr, (a, b) => b ? a / b * 100 : 0);
    let s = 0; const obv = c.map((x, i) => s += i ? Math.sign(x - c[i - 1]) * v[i] : 0);
    const tp = c.map((x, i) => (h[i] + l[i] + x) / 3), mf = tp.map((x, i) => i ? [x > tp[i - 1] ? x * v[i] : 0, x < tp[i - 1] ? x * v[i] : 0] : null);
    const mfi = mf.map((_, i) => { if (i < 14) return null; let a = 0, b = 0; for (let j = i - 13; j <= i; j++) { a += mf[j][0]; b += mf[j][1] } return a + b ? a / (a + b) * 100 : 50 });
    const line = (n, m) => zip(top(h, n), low(l, n), (a, b) => (a + b) / 2), A = zip(line(9), line(26), (a, b) => (a + b) / 2), lead = Array(LAG).fill(null);
    // 슈퍼트렌드(10, 3): 종가가 선을 넘을 때만 방향이 바뀐다
    const st = [], sd_ = []; let fu = null, fl = null, dir = 1;
    c.forEach((x, i) => { if (!nz(atr10[i])) { st.push(null); sd_.push(0); return }
      const m = (h[i] + l[i]) / 2, u = m + 3 * atr10[i], w = m - 3 * atr10[i], p = c[i - 1];
      fu = fu == null || u < fu || p > fu ? u : fu; fl = fl == null || w > fl || p < fl ? w : fl;
      dir = dir > 0 ? (x < fl ? -1 : 1) : (x > fu ? 1 : -1); st.push(dir > 0 ? fl : fu); sd_.push(dir) });
    const at = S && new Map(S.t.map((t, i) => [t, S.c[i]])), rs = c.map((x, i) => at?.get(C.t[i]) ? x / at.get(C.t[i]) : null);
    const I = {n, m5: sma(c, 5), m20: mid, m60: sma(c, 60), m120: sma(c, 120).map((x, i) => x ?? C.q?.[i] ?? null), m200: C.m || sma(c, 200), bu: zip(mid, sd, (a, b) => a + 2 * b), bl: zip(mid, sd, (a, b) => a - 2 * b),
      rsi: zip(up, dn, (a, b) => a + b ? a / (a + b) * 100 : 50), macd, sig, hist: zip(macd, sig, (a, b) => a - b), k, d: sma(k, 3), A: atr,
      atr: zip(atr, c, (a, b) => a / b * 100), pdi, mdi, adx: wilder(zip(pdi, mdi, (a, b) => a + b ? Math.abs(a - b) / (a + b) * 100 : 0), 14, z.adx),
      obv, obvm: sma(obv, 20), mfi, tk: line(9), kj: line(26), sa: lead.concat(A), sb: lead.concat(line(52)), rs, v20: sma(v, 20), dis: zip(c, mid, (a, b) => a / b * 100), st, sd: sd_};
    if (C.v[n - 1] == null) ['obv', 'obvm', 'mfi', 'v20'].forEach(k => I[k][n - 1] = null);   // 오늘 거래량을 모르면 거래량 지표는 전날에서 멈춘다
    I.piv = pivots(C); I.lev = levels(C, I); return I;
  };
  // 앞뒤 다섯 봉보다 높거나 낮은 꼭지. 마지막 다섯 봉은 아직 꼭지라고 할 수 없다
  const pivots = C => { const w = 5, H = [], L = []; for (let i = w; i < C.c.length - w; i++) { const a = C.h.slice(i - w, i + w + 1), b = C.l.slice(i - w, i + w + 1); if (C.h[i] === Math.max(...a) && a.indexOf(C.h[i]) === w) H.push(i); if (C.l[i] === Math.min(...b) && b.indexOf(C.l[i]) === w) L.push(i) } return {H, L} };
  const levels = (C, I) => {                               // 꼭지가 두 번 넘게 모인 가격대 가운데 종가에 가까운 위아래 둘씩
    const n = C.c.length, k0 = n - 250, gap = (last(I.A) || 0) * .75, P = [...I.piv.H.filter(i => i >= k0).map(i => C.h[i]), ...I.piv.L.filter(i => i >= k0).map(i => C.l[i])].sort((a, b) => a - b), G = [];
    P.forEach(p => { const g = last(G); g && p - g.sum / g.k <= gap ? (g.sum += p, g.k++) : G.push({sum: p, k: 1}) });
    const Z = G.map(g => ({p: g.sum / g.k, k: g.k})), x = last(C.c), pick = (a, f) => { const q = a.filter(g => g.k > 1); return (q.length ? q : a.slice(0, 1)).slice(0, 2).map(g => ({...g, up: f})) };
    return [...pick(Z.filter(g => g.p > x), true), ...pick(Z.filter(g => g.p <= x).reverse(), false)];
  };
  const diverge = (C, I) => {                              // 최근 60봉 안의 마지막 두 꼭지: 가격과 RSI가 엇갈리나
    const n = C.c.length, two = a => a.filter(i => i >= n - 60 && nz(I.rsi[i])).slice(-2), [a, b] = two(I.piv.H), [x, y] = two(I.piv.L);
    if (b && b > (y || 0) && C.h[b] > C.h[a] && I.rsi[b] < I.rsi[a] - 2) return -1;
    if (y && y > (b || 0) && C.l[y] < C.l[x] && I.rsi[y] > I.rsi[x] + 2) return 1; return 0;
  };
  const profile = (C, a, b) => {                           // 보이는 기간의 가격대별 거래량
    const lo = Math.min(...C.l.slice(a, b)), hi = Math.max(...C.h.slice(a, b)), n = 28, q = Array(n).fill(0), w = (hi - lo) / n || 1;
    for (let i = a; i < b; i++) q[Math.min(n - 1, Math.floor(((C.h[i] + C.l[i] + C.c[i]) / 3 - lo) / w))] += C.v[i];
    const j = q.indexOf(Math.max(...q)); return {q, lo, w, peak: lo + (j + .5) * w};
  };
  const gaps = (C, I) => {                                 // 아직 메워지지 않은 빈틈. 하루 변동폭의 3분의 1보다 큰 것만
    const G = []; for (let i = 1; i < C.c.length; i++) { const z = (I.A[i] || Infinity) / 3; let a, b, u;
      if (C.l[i] - C.h[i - 1] > z) { u = 1; a = C.h[i - 1]; b = Math.min(...C.l.slice(i)); if (b <= a) continue } else if (C.l[i - 1] - C.h[i] > z) { u = 0; b = C.l[i - 1]; a = Math.max(...C.h.slice(i)); if (b <= a) continue } else continue;
      G.push({i, a, b, u}) } return G.slice(-4);
  };
  const candle = (C, I) => {                               // 마지막 봉의 모양
    const i = C.c.length - 1, [o, h, l, c] = [C.o[i], C.h[i], C.l[i], C.c[i]], [O, X] = [C.o[i - 1], C.c[i - 1]], b = Math.abs(c - o), r = h - l || 1, A = I.A[i] || r, up = h - Math.max(o, c), dn = Math.min(o, c) - l;
    if (X < O && c > o && c >= O && o <= X && b > A * .4) return [1, '상승 장악형', '전날 내린 봉을 오늘 오른 봉이 통째로 덮었습니다.'];
    if (X > O && c < o && c <= O && o >= X && b > A * .4) return [-1, '하락 장악형', '전날 오른 봉을 오늘 내린 봉이 통째로 덮었습니다.'];
    if (b < r * .1) return [0, '도지', '매수세와 매도세가 팽팽합니다.'];
    if (dn > b * 2 && up < b * .6 && r > A * .7) return [1, '아래꼬리 긴 봉', '내렸다가 다시 매수세가 유입됐습니다.'];
    if (up > b * 2 && dn < b * .6 && r > A * .7) return [-1, '위꼬리 긴 봉', '올랐다가 매도세에 밀렸습니다.'];
    if (b > A * 1.2) return c > o ? [1, '긴 양봉', '평소보다 크게 올랐습니다.'] : [-1, '긴 음봉', '평소보다 크게 내렸습니다.'];
    return c >= o ? [1, '양봉', '시가보다 높게 끝났습니다.'] : [-1, '음봉', '시가보다 낮게 끝났습니다.'];
  };

  /* ── 값 적기 ── */
  const krw = t => /\.K[SQ]$/.test(t), money = (v, t) => krw(t) ? Math.round(v).toLocaleString() + '원' : '$' + (Math.abs(v) >= 1000 ? Math.round(v).toLocaleString() : v.toFixed(2));
  const sg = (v, d = 1) => { const s = Math.abs(v).toFixed(d); return (+s === 0 ? '' : v > 0 ? '+' : '−') + s + '%' };
  const vol_ = x => x >= 1e8 ? (x / 1e8).toFixed(1) + '억 주' : Math.round(x / 1e4).toLocaleString() + '만 주';
  const esc = s => String(s).replace(/[&<>"]/g, m => `&#${m.charCodeAt(0)};`);
  const UNIT = {d: '일', w: '주', m: '달'};

  /* ── 지표: over는 봉 위에, 나머지는 아래 칸에. say는 [방향 −1·0·1, 지금 값, 쉬운 말] ── */
  const MA = [['m5', 5, 1.3], ['m20', 20, 1.8], ['m60', 60, 1.8], ['m120', 120, 1.5], ['m200', 200, 2.6]], maCol = k => k === 'm200' ? 'var(--ki)' : `var(--k${k.slice(1)})`;
  // 아래 칸의 선은 지표마다 다른 색(--i이름)이다. 회색은 시그널, 빨강과 파랑은 오름과 내림에만 쓴다
  const IND = {
    ma: {n: '이동평균', over: 1, c: 'var(--k20)', say: (I, C, u) => { const c = last(C.c), a = MA.slice(1).map(m => last(I[m[0]])).filter(nz), k = a.filter(x => c > x).length;
      return [k === a.length ? 1 : k ? 0 : -1, `${a.length}개 중 ${k}개 위`, k === a.length ? '모든 평균보다 높습니다. 상승 흐름입니다.' : k ? '주가가 평균선 사이에 있습니다. 방향이 엇갈립니다.' : '모든 평균보다 낮습니다. 하락 흐름입니다.'] }},
    bb: {n: '볼린저 밴드', over: 1, c: 'var(--kt)', say: (I, C) => { const c = last(C.c), u = last(I.bu), l = last(I.bl), p = u > l ? (c - l) / (u - l) * 100 : 50, W = zip(I.bu, I.bl, (a, b) => a - b).map((x, i) => nz(x) ? x / I.m20[i] : null).filter(nz).slice(-120), tight = last(W) <= W.slice().sort((a, b) => a - b)[Math.floor(W.length * .1)];
      return [p > 100 ? 1 : p < 0 ? -1 : 0, `아래에서 ${p0(p)}%`, tight ? '밴드가 바짝 좁아졌습니다. 곧 크게 움직일 수 있지만 방향은 알 수 없습니다.' : p > 100 ? '평소 변동 범위의 위쪽을 넘었습니다. 상승세가 강하지만 과열이기도 합니다.' : p < 0 ? '평소 변동 범위의 아래쪽을 벗어났습니다.' : p > 50 ? '평소 변동 범위 안에서 위쪽 절반에 있습니다.' : '평소 변동 범위 안에서 아래쪽 절반에 있습니다.'] }},
    ich: {n: '일목 구름', over: 1, c: 'var(--kc)', say: (I, C) => { const i = C.c.length - 1, c = C.c[i], a = Math.max(I.sa[i], I.sb[i]), b = Math.min(I.sa[i], I.sb[i]), x = last(I.tk) > last(I.kj) ? '전환선이 기준선 위입니다.' : '전환선이 기준선 아래입니다.';
      return !nz(I.sb[i]) ? [0, '없음', '봉이 부족해 그리지 못합니다.'] : c > a ? [1, '구름 위', '구름이 아래에서 받칩니다. ' + x] : c < b ? [-1, '구름 아래', '구름이 위에서 누릅니다. ' + x] : [0, '구름 속', '방향이 정해지지 않은 구간입니다. ' + x] }},
    sup: {n: '슈퍼트렌드', over: 1, c: 'var(--ku)', say: (I, C, u, f) => { const s = last(I.sd), n = I.sd.length - 1; let k = 0; while (k < n && I.sd[n - k] === s) k++;
      return s ? [s, s > 0 ? '오름' : '내림', `${f(last(I.st))}${s > 0 ? ' 아래로 끝나면 내림으로' : ' 위로 끝나면 오름으로'} 바뀝니다. 지금 방향은 ${k}${u === '달' ? '개월' : u === '일' ? '거래일' : '주'}째입니다.`] : [0, '없음', '봉이 모자랍니다.'] }},
    sr: {n: '지지와 저항', over: 1, c: 'var(--ks)', say: (I, C, u, f) => { const c = last(C.c), a = I.lev.find(g => g.up), b = I.lev.find(g => !g.up), w = g => f(g.p) + (g.k > 1 ? `(${g.k}번)\u2060` : '');
      const x = a ? a.p / c - 1 : null, y = b ? 1 - b.p / c : null;
      return [0, a && b ? x < y ? '저항이 가까움' : '지지가 가까움' : a ? '위에 저항만' : b ? '아래에 지지만' : '없음', `${a ? '위쪽 저항 가격 ' + w(a) : '위쪽 저항 가격이 없습니다'}, ${b ? '아래쪽 지지 가격 ' + w(b) : '아래쪽 지지 가격이 없습니다'}${b ? '입니다.' : '.'}`] }},
    vp: {n: '매물대', over: 1, c: 'var(--ks)', say: (I, C, u, f) => { const n = C.c.length, p = profile(C, Math.max(0, n - 250), n), c = last(C.c), d = c / p.peak - 1;
      return [Math.abs(d) < .01 ? 0 : d > 0 ? 1 : -1, f(p.peak), Math.abs(d) < .01 ? '거래가 가장 많았던 가격에 있습니다.' : d > 0 ? '거래가 가장 많았던 가격보다 높습니다. 그때 산 사람 대부분이 이익을 보고 있습니다.' : '거래가 가장 많았던 가격보다 낮습니다. 본전에 팔려는 물량이 위에 있습니다.'] }},
    fib: {n: '피보나치', over: 1, c: 'var(--k60)', say: (I, C, u, f) => { const n = C.c.length, a = Math.max(0, n - 130), H = C.h.slice(a), L = C.l.slice(a), hi = Math.max(...H), lo = Math.min(...L), r = H.indexOf(hi) > L.indexOf(lo) ? (hi - last(C.c)) / (hi - lo) : (last(C.c) - lo) / (hi - lo), up = H.indexOf(hi) > L.indexOf(lo);
      return [0, p0(r * 100) + '% 되돌림', up ? `상승 폭의 ${p0(r * 100)}%를 반납했습니다. 흔히 38%와 62% 지점을 눈여겨봅니다.` : `하락 폭의 ${p0(r * 100)}%를 만회했습니다. 흔히 38%와 62% 지점을 눈여겨봅니다.`] }},
    mk: {n: '교차와 빈틈', over: 1, c: 'var(--ku)', say: (I, C, u) => { const x = crosses(I).pop(), g = gaps(C, I).length;
      return [x ? x.u ? 1 : -1 : 0, x ? x.u ? '골든크로스' : '데드크로스' : '교차 없음', `${x ? `20${u} 평균이 60${u} 평균을 ${x.u ? '위로' : '아래로'} 지난 지 ${C.c.length - 1 - x.i}봉 됐습니다.` : '20과 60 평균이 엇갈린 적이 없습니다.'}${g ? ` 메워지지 않은 갭은 ${g}곳입니다.` : ''}`] }},
    vol: {n: '거래량', c: 'var(--ks)', say: (I, C, w) => { const old = w !== '일' || last(C.v) == null, n = C.c.length - (old ? 1 : 0), r = C.v[n - 1] / I.v20[n - 1], u = C.c[n - 1] >= C.c[n - 2];   // 주봉과 월봉의 마지막은 아직 끝나지 않은 봉이라 그 앞을 본다
      return !nz(r) ? NO : [r > 1.5 ? u ? 1 : -1 : 0, `${{일: old ? '전날 ' : '', 주: '지난주 ', 달: '지난달 '}[w]}평소의 ${r.toFixed(1)}배`, r > 1.5 ? u ? '거래가 크게 늘며 올랐습니다.' : '거래가 크게 늘며 내렸습니다.' : r < .7 ? '거래가 평소보다 적습니다. 이 움직임은 신뢰도가 떨어집니다.' : '거래가 평소 수준입니다.'] }},
    rsi: {n: 'RSI', c: 'var(--irsi)', say: (I, C, u) => { const r = last(I.rsi), d = diverge(C, I);
      return !nz(r) ? NO : [d || (r > 50 ? 1 : -1), p0(r) + (d ? ', 엇갈림' : ''), d < 0 ? '가격은 더 높은 고점을 찍었는데 RSI는 낮아졌습니다. 상승세가 약해지고 있습니다.' : d > 0 ? '가격은 더 낮은 저점을 찍었는데 RSI는 높아졌습니다. 하락세가 약해지고 있습니다.' : r > 70 ? '많이 올라 과열로 보는 구간입니다. 상승세는 강합니다.' : r < 30 ? '많이 내려 과매도로 보는 구간입니다. 하락세가 강합니다.' : r > 50 ? '매수세가 더 강합니다.' : '매도세가 더 강합니다.'] }},
    macd: {n: 'MACD', c: 'var(--imacd)', say: I => { const h = last(I.hist), m = last(I.macd);
      return !nz(h) ? NO : [h > 0 && m > 0 ? 1 : h < 0 && m < 0 ? -1 : 0, h > 0 ? '시그널 위' : '시그널 아래', h > 0 ? m > 0 ? '상승세이고 속도도 빨라지고 있습니다.' : '하락세지만 하락 속도는 느려지고 있습니다.' : m > 0 ? '상승세지만 속도는 느려지고 있습니다.' : '하락세이고 속도도 빨라지고 있습니다.'] }},
    sto: {n: '스토캐스틱', c: 'var(--isto)', say: (I, C, u) => { const k = last(I.k), d = last(I.d), w = `최근 14${u === '달' ? '개월' : u} 가격 범위의`;
      return !nz(d) ? NO : [k > d ? 1 : -1, p0(k), k > 80 ? `${w} 고점 근처입니다.` : k < 20 ? `${w} 저점 근처입니다.` : k > d ? `${w} 중간에서 위로 향합니다.` : `${w} 중간에서 아래로 향합니다.`] }},
    adx: {n: 'ADX', c: 'var(--iadx)', say: I => { const a = last(I.adx), u = last(I.pdi) > last(I.mdi);
      return !nz(a) ? NO : [a > 20 ? u ? 1 : -1 : 0, p0(a), a > 20 ? u ? '상승 추세가 뚜렷합니다.' : '하락 추세가 뚜렷합니다.' : '뚜렷한 추세 없이 오르내립니다.'] }},
    dis: {n: '이격도', c: 'var(--idis)', say: (I, C, u) => { const r = last(I.dis), q = I.dis.filter(nz), p = q.filter(x => x < r).length / q.length;
      return !nz(r) ? NO : [r > 100 ? 1 : -1, r.toFixed(1), `20${u} 평균보다 ${Math.abs(r - 100).toFixed(1)}% ${r > 100 ? '높습니다' : '낮습니다'}.${p > .95 ? ' 이 차트에서 가장 높은 편입니다.' : p < .05 ? ' 이 차트에서 가장 낮은 편입니다.' : ''}`] }},
    obv: {n: 'OBV', c: 'var(--iobv)', say: (I, C, w) => { const u = ok(I.obv) > ok(I.obvm);
      return [u ? 1 : -1, u ? '시그널 위' : '시그널 아래', u ? '오른 봉에 거래가 더 많이 몰렸습니다.' : '내린 봉에 거래가 더 많이 몰렸습니다.'] }},
    mfi: {n: 'MFI', c: 'var(--imfi)', say: I => { const r = ok(I.mfi);
      return !nz(r) ? NO : [r > 50 ? 1 : -1, p0(r), r > 80 ? '돈이 한꺼번에 들어와 과열로 보는 구간입니다.' : r < 20 ? '돈이 한꺼번에 빠져 과매도로 보는 구간입니다.' : r > 50 ? '들어온 돈이 더 많습니다.' : '빠져나간 돈이 더 많습니다.'] }},
    rs: {n: '시장 대비', c: 'var(--ki)', say: (I, C, u) => { const n = lastI(I.rs) + 1, k = {일: 63, 주: 13, 달: 3}[u], r = nz(I.rs[n - 1]) && nz(I.rs[n - 1 - k]) ? (I.rs[n - 1] / I.rs[n - 1 - k] - 1) * 100 : null;
      return r == null ? [0, '없음', '비교할 시장 자료가 없습니다.'] : [r > 0 ? 1 : -1, sg(r), r > 0 ? '석 달 동안 S&P 500보다 강했습니다.' : '석 달 동안 S&P 500보다 약했습니다.'] }},
    atr: {n: '변동폭', c: 'var(--iatr)', say: (I, C, u) => { const a = last(I.atr), q = I.atr.filter(nz), p = q.filter(x => x < a).length / q.length;
      return !nz(a) ? NO : [0, a.toFixed(1) + '%', `${u === '일' ? '하루' : u === '주' ? '한 주' : '한 달'}에 보통 이만큼 움직입니다. ${p > .8 ? '이 차트에서 변동성이 가장 큰 때입니다.' : p < .2 ? '이 차트에서 변동성이 가장 작은 때입니다.' : '평소 수준입니다.'}`] }}};
  // 시그널 선(본선을 한 번 더 평균한 선)은 어느 지표든 같은 회색 실선이고 이름표가 붙는다. 새 지표에 시그널 선이 생기면 여기에 한 줄 더한다
  const SIG = {macd: ['sig', 'MACD의 9'], sto: ['d', '스토캐스틱의 3'], obv: ['obvm', 'OBV의 20']}, sigSay = (k, u) => SIG[k] ? ` 회색 선은 시그널(${SIG[k][1]}${u === '달' ? '개월' : u} 평균)입니다.` : '';
  const ruleSay = k => RULE[k] ? ` ▲ ${RULE[k].up}, ▼ ${RULE[k].dn}.` : '';
  const key = (c, t) => `<tspan fill="${c}" font-weight="600">━ ${t}</tspan>`;
  const NO = [0, '없음', '봉이 부족해 계산하지 못합니다.'], KEYS = Object.keys(IND);
  /* ── 지표 하나만 본 매수·매도 신호(화살표) ── 판정이나 알림에는 쓰지 않는다.
     up은 매수, dn은 매도. 그 봉까지의 값만 보고, 끝나지 않은 봉(주봉과 월봉의 마지막)에는 찍지 않는다.
     MACD·RSI·ADX는 앞 값을 이어받는 계산이라, 첫 봉에서의 값(chart.z, carry.py)이 있어야 날이 지나도 지난 화살표가 그대로다.
     그 값이 없는 파일이면 앞의 100봉에는 이 셋의 화살표를 찍지 않는다. 시험 tests/arrows.js */
  const RULE = {
    macd: {carry: 1, a: 'macd', b: 'sig', up: 'MACD가 시그널을 위로 뚫은 봉', dn: '아래로 뚫은 봉'},
    sto: {a: 'k', b: 'd', lo: 20, hi: 80, up: '20 아래에서 K가 시그널을 위로 뚫은 봉', dn: '80 위에서 아래로 뚫은 봉'},
    obv: {a: 'obv', b: 'obvm', up: 'OBV가 시그널을 위로 뚫은 봉', dn: '아래로 뚫은 봉'},
    rsi: {carry: 1, a: 'rsi', back: [30, 70], up: '30 아래에서 올라온 봉', dn: '70 위에서 내려온 봉'},
    mfi: {a: 'mfi', back: [20, 80], up: '20 아래에서 올라온 봉', dn: '80 위에서 내려온 봉'},
    adx: {carry: 1, a: 'pdi', b: 'mdi', min: 20, up: 'ADX 20 위에서 +DI가 −DI를 위로 뚫은 봉', dn: '아래로 뚫은 봉'}};
  const FULL = {d: 320, w: 260, m: 120};
  const arrows = (k, C, I, tf) => { const q = RULE[k], X = []; if (!q) return X;
    const A = I[q.a], B = q.b && I[q.b], n = I.n - (tf === 'd' && !C.live ? 0 : 1); let was = 0;
    for (let i = 0; i < n; i++) { const v = A[i], p = A[i - 1]; if (!nz(v)) continue;
      if (q.back) { if (!nz(p)) continue; const [lo, hi] = q.back; if (p < lo && v >= lo) X.push({i, u: true}); if (p > hi && v <= hi) X.push({i, u: false}); continue }
      const z = nz(B[i]) ? Math.sign(v - B[i]) : 0; if (!z) continue;
      if (was && z !== was && (q.lo == null || (z > 0 ? p < q.lo : p > q.hi)) && (q.min == null || I.adx[i] > q.min)) X.push({i, u: z > 0});
      was = z }
    return q.carry && !C.z && n >= FULL[tf] - 1 ? X.filter(e => e.i >= 100) : X };
  /* 세로선이 선 봉(i)에서 신호가 겹치나: 그 봉에 난 것과 앞뒤 NEAR봉 안에 난 것을 적기만 한다. 몇 개가 겹쳤다고 사고팔라는 말은 하지 않는다.
     L은 [{name, c(색), hits: [{i, u}]}] */
  const NEAR = 3, SPANW = {d: '거래일', w: '주', m: '개월'};
  const overlap = (L, i, tf) => { style(); const u_ = {d: '일', w: '주', m: '개월'}[tf];
    const list = (on, u) => L.flatMap(k => k.hits.filter(e => e.u === u && (on ? e.i === i : e.i !== i && Math.abs(e.i - i) <= NEAR)).map(e => `<b style="color:${k.c}">${k.name}</b>${on ? '' : `<span>(${Math.abs(e.i - i)}${u_} ${e.i < i ? '전' : '뒤'})</span>`}`)).join(', ');
    const row = (on, w) => { const a = list(on, true), b = list(on, false); return `<p><span>${w}</span> ${[a && `<b class="u">▲ 매수</b> ${a}`, b && `<b class="d">▼ 매도</b> ${b}`].filter(Boolean).join(' ') || '<span>신호 없음</span>'}</p>` };
    return row(true, {d: '이날', w: '이 주', m: '이 달'}[tf]) + row(false, `앞뒤 ${NEAR}${SPANW[tf]}`) };
  const crosses = I => { const X = []; for (let i = 1; i < I.n; i++) { const [a, b, c, d] = [I.m20[i - 1], I.m60[i - 1], I.m20[i], I.m60[i]]; if ([a, b, c, d].every(nz) && (a > b) !== (c > d)) X.push({i, u: c > d}) } return X };

  // 차트를 볼 때 맨 먼저 보는 일곱 가지
  const facts = (C, I, tf, f) => {
    const u = UNIT[tf], c = last(C.c), n = C.c.length, a = MA.map(m => last(I[m[0]])).filter(nz), up = a.every((x, i) => !i || a[i - 1] > x), dn = a.every((x, i) => !i || a[i - 1] < x);
    const Y = {d: 252, w: 52, m: 12}[tf], hi = Math.max(...C.h.slice(-Y)), lo = Math.min(...C.l.slice(-Y)), R = I.lev.find(g => g.up), S = I.lev.find(g => !g.up), k = candle(C, I), far = p => sg((p / c - 1) * 100);
    return [['평균선 배열', up ? '정배열' : dn ? '역배열' : '섞임', up ? 1 : dn ? -1 : 0], ['1년 최고가', `${f(hi)} ${far(hi)}`, 0], ['1년 최저가', `${f(lo)} ${far(lo)}`, 0],
      ['위쪽 저항', R ? `${f(R.p)} ${far(R.p)}` : '없음', 0], ['아래쪽 지지', S ? `${f(S.p)} ${far(S.p)}` : '없음', 0], [C.live && tf === 'd' ? '오늘 봉, 장중' : '마지막 봉', k[1], k[0]]];
  };

  /* ── 자료 ── */
  const memo = new WeakMap(), of = (C, S) => { let m = memo.get(C); if (!m || m.S !== S) memo.set(C, m = {S, I: calc(C, S)}); return m.I };
  // 오늘 봉 붙이기. 일봉은 새 봉으로, 주봉과 월봉은 그 주와 그 달의 봉에 합친다
  const monday = d => { const x = new Date(d + 'T00:00:00Z'); x.setUTCDate(x.getUTCDate() - (x.getUTCDay() + 6) % 7); return x.toISOString().slice(0, 10) };
  const clock = v => typeof v === 'number' ? new Date((v + 32400) * 1000).toISOString().slice(11, 16) : v || '';
  const kept = new WeakMap(), join = (D, q) => {
    if (!q || !nz(q.c) || !(q.t > last(D.t))) return D;
    const id = [q.t, q.o, q.h, q.l, q.c, q.v, q.at, q.s, q.done].join(), m = kept.get(D); if (m?.id === id) return m.J;
    const o = q.o ?? q.c, h = Math.max(o, q.c, q.h ?? 0), l = Math.min(o, q.c, q.l ?? Infinity), v = q.v ?? null, live = !q.done, add = (a, x) => [...a, x], c = add(D.c, q.c);
    const roll_ = (F, key) => { if (!F) return F; const same = key(last(F.t)) === key(q.t), put = (a, x) => same ? [...a.slice(0, -1), x] : add(a, x);
      return {...F, live, t: put(F.t, q.t), o: put(F.o, same ? last(F.o) : o), h: put(F.h, same ? Math.max(last(F.h), h) : h), l: put(F.l, same ? Math.min(last(F.l), l) : l), c: put(F.c, q.c), v: put(F.v, same ? last(F.v) + (v || 0) : v)} };
    const J = {...D, live, part: q.o == null, at: clock(q.at), t: add(D.t, q.t), o: add(D.o, o), h: add(D.h, h), l: add(D.l, l), c, v: add(D.v, v), w: roll_(D.w, monday), mo: roll_(D.mo, d => d.slice(0, 7))};
    if (D.m) J.m = add(D.m, c.length >= 200 ? mean(c.slice(-200)) : null); if (D.q) J.q = add(D.q, null); if (D.s) J.s = D.s + (q.s || '-');
    kept.set(D, {id, J}); return J };
  const day_ = o => join(o.chart, o.today), spy_ = S => S ? join(S, S.today) : null;
  const frame = (D, tf) => tf === 'w' ? D.w : tf === 'm' ? D.mo : D;
  const reads = (o, spy) => { const D = day_(o), I = of(D, spy_(spy)), f = v => money(v, o.subject.ticker); return KEYS.filter(k => !['fib', 'mk'].includes(k)).map(k => { const [dir, value, say] = IND[k].say(I, D, '일', f); return {key: k, name: IND[k].n, dir, value, say} }) };

  const store = {get: d => { try { return {...d, ...JSON.parse(localStorage.getItem('seoks.chart') || '{}')} } catch (e) { return d } }, set: v => { try { localStorage.setItem('seoks.chart', JSON.stringify(v)) } catch (e) { } }};
  const SPAN = {d: [[65, '3개월'], [130, '6개월'], [252, '1년']], w: [[52, '1년'], [156, '3년'], [260, '5년']], m: [[36, '3년'], [60, '5년'], [120, '10년']]}, FIRST = {d: 130, w: 156, m: 120};
  const WORD = {B: ['BUY', 'var(--kgo)'], W: ['HOLD', 'var(--kslow)'], E: ['HOLD', 'var(--kslow)'], A: ['위험', 'var(--kstop)']};
  const style = () => { if (!document.querySelector('style[data-skc]')) { const s = document.createElement('style'); s.dataset.skc = ''; s.textContent = CSS; document.head.append(s) } };
  let serial = 0;

  const seoksChart = (el, data, opt = {}) => {
    style();
    const mini = opt.size === 'mini', cid = 'skc' + ++serial; let o = data;
    const saved = mini ? {} : store.get({}), known = (saved.on || ['ma', 'sr', 'vol', 'rsi', 'macd']).filter(k => IND[k]);
    let on = new Set(mini ? ['ma', 'vol', 'rsi'] : known), log = !!saved.log, tf = !mini && frame(o.chart, saved.tf) ? saved.tf || 'd' : 'd', n = 0, end = 0, sel = 'ma', room = 9, held = opt.held ??= {p: null}, raf = 0, dead = false;
    const root = document.createElement('div'); root.className = 'skc' + (mini ? ' mini' : ''); el.replaceChildren(root);
    const $ = q => root.querySelector(q), $$ = q => [...root.querySelectorAll(q)], T = () => o.subject.ticker, f = v => money(v, T());
    const C = () => frame(day_(o), tf), I = () => { const S = spy_(opt.spy); return of(C(), S ? frame(S, tf) : null) };
    const save = () => mini || store.set({on: [...on], log, tf});
    const first = () => !mini && el.clientWidth && el.clientWidth < 640 ? SPAN[tf][0][0] : FIRST[tf];   // 휴대폰에서는 봉이 보이게 짧은 기간부터
    const size = k => { n = Math.min(k, C().c.length); end = C().c.length };
    const btn = (at, on_, t) => `<button type="button" ${at} aria-pressed="${on_}">${t}</button>`;

    const shell = () => {
      if (mini) { root.innerHTML = '<div class="skc-m"><div class="skc-p"><svg></svg></div></div>'; root.tabIndex = 0; root.setAttribute('role', 'button'); root.setAttribute('aria-label', `${o.subject.name} 차트 크게 보기`); return }
      const W = el.clientWidth, wide = !opt.tuck && W >= 1080 && el.clientHeight >= 700, slim = W < 640, tuck = opt.tuck || slim || !wide && el.clientHeight < 700; root.classList.toggle('wide', wide); root.classList.toggle('slim', slim); root.classList.toggle('tuck', tuck);
      const chip = k => btn(`data-i="${k}"`, on.has(k), `<i style="background:${IND[k].c}"></i>${IND[k].n}`);
      root.innerHTML = `<div class="skc-m">${wide && !opt.head ? '<div class="skc-h"></div>' : ''}<div class="skc-b"><div class="skc-g" role="group" aria-label="봉 하나의 기간">${[['d', '일봉'], ['w', '주봉'], ['m', '월봉']].filter(([k]) => frame(o.chart, k)).map(([k, t]) => btn(`data-t="${k}"`, tf === k, slim ? t[0] : t)).join('')}</div>
        <div class="skc-g" role="group" aria-label="보이는 기간">${SPAN[tf].map(([k, t]) => btn(`data-n="${k}"`, n === Math.min(k, C().c.length), t)).join('')}</div>
        <div class="skc-e">${slim ? '' : btn('data-log class="skc-x"', log, '로그 눈금')}${tuck ? '<button type="button" class="skc-x" data-k aria-expanded="false">' + (slim ? '지표' : '지표 고르기') + '</button>' : ''}${opt.inside ? '' : '<button type="button" class="skc-x" data-big>크게</button>'}</div></div>
        <p class="skc-r" data-a></p><p class="skc-r" data-b></p><div class="skc-p"><svg tabindex="0" role="img" aria-label="${esc(o.subject.name)} 차트. ${day_(o).live ? '지금' : '종가'} ${f(last(day_(o).c))}"></svg><div class="skc-t" data-textfit="off" aria-live="polite" hidden></div></div><p class="skc-n" hidden>${opt.tags ? '▲ ▼는 그 지표 하나만 본 매수·매도 신호입니다. 화면의 판단과 다를 수 있습니다.' : '▲ ▼는 그 지표 하나만 본 매수·매도 신호입니다. 타점의 판단과 다를 수 있습니다.'}</p>
        ${wide ? '' : `<div class="skc-k"><div class="skc-c" role="group" aria-label="봉 위에 겹칠 지표"><span>봉 위</span>${KEYS.filter(k => IND[k].over).map(chip).join('')}</div><div class="skc-c" role="group" aria-label="아래 칸에 넣을 지표"><span>아래 칸</span>${KEYS.filter(k => !IND[k].over).map(chip).join('')}</div></div>`}</div>
        ${wide ? '<div class="skc-s"></div>' : ''}`; if (opt.head) opt.head.innerHTML = '';
      $$('[data-t]').forEach(b => b.onclick = () => { tf = b.dataset.t; size(first()); save(); shell(); draw() });
      $$('[data-n]').forEach(b => b.onclick = () => { size(+b.dataset.n); draw() });
      $$('.skc-c [data-i]').forEach(b => b.onclick = () => flip(b.dataset.i));
      if ($('[data-log]')) $('[data-log]').onclick = e => { log = !log; e.currentTarget.setAttribute('aria-pressed', log); save(); draw() };
      if ($('[data-k]')) $('[data-k]').onclick = e => { const q = $('.skc-k').classList.toggle('on'); e.currentTarget.setAttribute('aria-expanded', q); e.currentTarget.textContent = q ? '닫기' : root.classList.contains('slim') ? '지표' : '지표 고르기'; draw() };
      if ($('[data-big]')) $('[data-big]').onclick = () => big();
      side(); hands();
    };
    const flip = k => { sel = k;
      if (on.has(k)) on.delete(k); else { on.add(k); const L = [...on].filter(x => !IND[x].over); if (!IND[k].over) L.slice(0, Math.max(0, L.length - Math.max(1, room))).forEach(x => on.delete(x)) }   // 자리가 모자라면 먼저 켠 것부터 뺀다
      save(); $$('.skc-c [data-i]').forEach(b => b.setAttribute('aria-pressed', on.has(b.dataset.i))); side(k); draw() };
    const side = foc => { const s = $('.skc-s'), h = opt.head || $('.skc-h'); if (!s) return; const c = C(), i = I(), u = UNIT[tf], A = {'1': ['u', '▲ '], '-1': ['d', '▼ '], '0': ['', '']};
      if (h) h.innerHTML = facts(c, i, tf, f).map(([a, v, d]) => `<p><span>${a}</span><b class="${A[d][0]}">${A[d][1]}${v}</b></p>`).join('');
      const row = k => { const [d, v] = IND[k].say(i, c, u, f); return `<button type="button" class="skc-f" data-i="${k}" aria-pressed="${on.has(k)}"><span><i style="background:${IND[k].c}"></i>${IND[k].n}</span><b class="${A[d][0]}">${A[d][1]}${v}</b></button>` };
      s.innerHTML = `<h3>봉 위에 겹치기</h3><div>${KEYS.filter(k => IND[k].over).map(row).join('')}</div><h3>아래 칸에 넣기</h3><div>${KEYS.filter(k => !IND[k].over).map(row).join('')}</div><p class="skc-w" aria-live="polite"><b>${IND[sel].n}</b>${IND[sel].say(i, c, u, f)[2]}${sigSay(sel, u)}${ruleSay(sel)}</p>`;
      s.querySelectorAll('[data-i]').forEach(b => { b.onclick = () => flip(b.dataset.i); b.onpointerenter = e => { if (e.pointerType === 'mouse') { const k = b.dataset.i; s.querySelector('.skc-w').innerHTML = `<b>${IND[k].n}</b>${IND[k].say(i, c, u, f)[2]}${sigSay(k, u)}${ruleSay(k)}` } } });
      if (foc) s.querySelector(`[data-i=${foc}]`)?.focus({preventScroll: true}) };
    const big = () => { const d = document.createElement('dialog'); d.className = 'skc-d'; d.setAttribute('aria-label', `${o.subject.name} 차트`);
      d.innerHTML = `<header><h2>${esc(o.subject.name)}${o.subject.name === T() ? '' : ' ' + esc(T())}</h2><div class="skc-h"></div><button type="button">닫기</button></header><div></div>`; document.body.append(d); d.showModal();
      const k = kid = seoksChart(d.lastElementChild, o, {...opt, tuck: false, size: 'full', inside: true, head: d.querySelector('.skc-h')}); d.querySelector('header button').onclick = () => d.close(); d.onclose = () => { k.destroy(); kid = null; d.remove(); if (!dead && !mini) { const s = store.get({}); on = new Set((s.on || [...on]).filter(x => IND[x])); log = !!s.log; if (s.tf && s.tf !== tf && frame(o.chart, s.tf)) { tf = s.tf; size(first()) } shell(); draw() } } };

    const hits = k => { const c = C(), i = I(), m = i.hit ??= {}; return m[k] ??= arrows(k, c, i, tf) };
    let G = null;                                          // 마지막으로 그린 자리: 십자선이 쓴다
    const draw = () => { if (raf || dead) return; raf = requestAnimationFrame(() => { raf = 0; if (!dead) paint() }) };
    const quiet = () => !!opt.tags && !opt.inside || root.classList.contains('tuck') && !root.classList.contains('slim');      // 큰 답 바로 아래에서는 지표마다의 매수·매도 세모를 끈다. '크게'에서 보인다
    const paint = () => {
      const say_ = $('.skc-n'); if (say_) say_.hidden = quiet() || ![...on].some(k => RULE[k]);
      const box = $('.skc-p'), svg = $('svg'), c_ = C(), i_ = I(), t = T(), W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 60) return;
      const L_ = c_.c.length, small = W < 480, fs = mini ? 12 : 13; if (mini) { n = Math.min(L_, Math.max(45, Math.min(130, Math.round(W / 4.6)))); end = L_ }
      n = Math.min(L_, Math.max(20, n)); end = Math.max(n, Math.min(end, L_));
      const k0 = end - n, ahead = on.has('ich') && !mini ? Math.min(LAG, Math.round(n * .22)) : 0, N = n;
      const gap_ = mini ? 3 : opt.tags ? small ? 14 : 24 : 6, R = mini ? 52 : (small ? opt.tagw ? H < 340 ? 134 : 118 : 92 : Math.max(opt.tagw || 0, 104)) + gap_ - 6, xh = 20, TT = mini ? 4 : 14, ribbon = tf === 'd' && c_.s && !mini ? 8 : 0;
      const minP = mini ? 90 : Math.max(150, H * (root.classList.contains('tuck') ? small ? .52 : opt.tags ? .62 : .55 : .4)), PH = mini ? Math.max(34, Math.min(62, H * .17)) : small ? 60 : opt.tags ? Math.min(92, Math.max(64, H * .115)) : Math.min(104, Math.max(70, H * .125));
      room = (opt.tags || !mini) && H < 300 ? 0 : Math.max(1, Math.floor((H - xh - ribbon - minP) / PH));
      const panes = [...on].filter(k => !IND[k].over).slice(mini || !room ? 0 : -room).slice(0, room), PB = H - xh - panes.length * PH - ribbon - (ribbon ? 8 : 0), B = PB - 6;
      const PW = W - R, step = PW / (N + ahead), x = i => (i + .5) * step, bw = Math.max(1, step * .7), cut = a => a.slice(k0, end);
      const [O, Hh, Ll, X, V, D] = ['o', 'h', 'l', 'c', 'v', 't'].map(k => cut(c_[k])), P = Object.fromEntries(Object.entries(i_).filter(([, a]) => Array.isArray(a) && a.length >= L_).map(([k, a]) => [k, a.slice(k0, end + (k === 'sa' || k === 'sb' ? ahead : 0))]));
      const rise = i => X[i] >= O[i] ? 'var(--ku)' : 'var(--kd)', num = o.detail?.numbers || {}, now = last(c_.c);
      let lo = Math.min(...Ll), hi = Math.max(...Hh); const r0 = hi - lo;
      const tags = [[now, ...(opt.now?.() || [c_.live ? '지금' : '종가', 'var(--ki)', 'var(--kb)'])]], own_ = opt.tags ? opt.tags() : null, up = !own_ && opt.gate ? opt.gate() : null; if (own_) tags.push(...own_);    // 값표의 말은 값 자(act.js)와 같다
      if (num.sell && !own_) tags.push([num.sell, '아래면 위험', 'var(--kstop)', 'var(--kon)']); if (up?.cut && !mini) tags.push([up.cut, '아래면 일부', 'var(--ksome)', 'var(--kon)']);
      if (!own_ && (up ? up.gate : num.need > now * 1.0001)) tags.push((up ? up.door : num.earliest != null && num.earliest <= 1) ? [up ? up.gate : num.need, '위면 BUY', 'var(--kgo)', 'var(--kon)'] : [up ? up.gate : num.need, num.earliest == null ? '넘어도 아직' : `${num.earliest}일 더 HOLD`, 'var(--kslow)', 'var(--kon)']);
      const key_ = p => p === now ? 'now' : p, lit = p => !!own_ && held.p === key_(p);   // 눌러 둔 가격표. 지금 값은 장중에 바뀌므로 이름으로 기억한다
      tags.forEach(([p]) => { if (p > hi && (p < hi + r0 * .35 || lit(p))) hi = p; if (p < lo && (p > lo - r0 * .35 || lit(p))) lo = p });
      const lg = log && lo > 0 && !mini, F = lg ? Math.log : v => v, U = lg ? Math.exp : v => v; { const a = F(lo), b = F(hi), p = (b - a || 1) * (mini ? .04 : .07); lo = U(a - p); hi = U(b + p) }
      const y = p => TT + (F(hi) - F(p)) / (F(hi) - F(lo)) * (B - TT), inv = Y => U(F(hi) - (Y - TT) / (B - TT) * (F(hi) - F(lo)));
      const path = (a, Y) => { let p = '', pen = 0; a.forEach((q, i) => { if (!nz(q)) return pen = 0; p += (pen ? 'L' : 'M') + f1(x(i)) + ' ' + f1(Y(q)); pen = 1 }); return p };
      const ln = (a, col, w = 1.8, Y = y, z = '') => `<path d="${path(a, Y)}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linejoin="round" ${z}/>`;
      const area = (a, b, col, op) => { const q = a.map((p, i) => nz(p) && nz(b[i]) ? i : -1).filter(i => i >= 0); return q.length ? `<path d="M${q.map(i => f1(x(i)) + ' ' + f1(y(a[i]))).join('L')}L${q.slice().reverse().map(i => f1(x(i)) + ' ' + f1(y(b[i]))).join('L')}Z" fill="${col}" opacity="${op}"/>` : '' };
      const tx = (X_, Y_, s, z = '') => `<text x="${f1(X_)}" y="${f1(Y_)}" font-size="${fs}" fill="var(--ks)" ${z}>${s}</text>`, short = p => money(p, t).replace(/\.00$/, '');
      let g = `<defs><clipPath id="${cid}"><rect width="${PW}" height="${f1(B + 2)}"/></clipPath></defs>`, bot = H - xh;

      // 눈금: 날짜와 가격
      let px = -99; const by = tf === 'd' ? 7 : 4, need = small || mini ? 44 : 52;
      const stepM = tf === 'd' ? 1 : 0, marks = []; for (let i = 1; i < N; i++) if (D[i].slice(0, by) !== D[i - 1].slice(0, by)) marks.push(i);
      marks.forEach(i => { const X_ = x(i), s = tf !== 'd' ? D[i].slice(0, 4) : D[i].slice(0, 4) !== D[i - 1].slice(0, 4) ? D[i].slice(0, 4) : +D[i].slice(5, 7) + '월'; if (X_ - px < need) return; px = X_;
        g += `<line x1="${f1(X_)}" x2="${f1(X_)}" y1="${TT}" y2="${bot}" stroke="var(--kg)"/>`; if (X_ < PW - 30) g += tx(X_ + 3, H - 5, s) });
      const Z = tags.map(([p, a, col, ink]) => ({p, a, col, ink, y0: Math.min(B - 4, Math.max(TT + 4, y(p))), off: p > hi ? ' ↑' : p < lo ? ' ↓' : ''})).sort((a, b) => a.y0 - b.y0), slimT = !mini && opt.tags && tags.length * 40 > B - 4, th = mini ? 20 : slimT ? 22 : 40;   // 자리가 낮으면 가격표를 한 줄로
      Z.forEach((z, i) => z.y = i ? Math.max(z.y0, Z[i - 1].y + th) : Math.max(z.y0, th / 2 + 1)); for (let i = Z.length - 1, m = B - th / 2 + 4; i >= 0; i--) { Z[i].y = Math.min(Z[i].y, m); m = Z[i].y - th }
      const raw = (hi - lo) / (mini ? 3 : Math.max(4, Math.min(9, (B - TT) / 62))), e10 = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 2.5, 5, 10].map(k => k * e10).find(k => k >= raw);
      for (let p = Math.ceil(lo / st) * st, py = 1e9; p < hi; p += st) { const Y = y(p); if (py - Y < 24) continue; py = Y; g += `<line x1="0" x2="${PW}" y1="${f1(Y)}" y2="${f1(Y)}" stroke="var(--kg)"/>`; if (Y > 10 && Z.every(z => Math.abs(z.y - Y) > th / 2 + 9)) g += tx(PW + (mini ? 5 : gap_ + 2), Y + 4, short(p)) }

      // 봉 뒤에 까는 것
      let b_ = '', lab = '';
      if (own_) [...Z].sort((a, b) => lit(a.p) - lit(b.p)).forEach(z => { if (z.off) return; const on_ = lit(z.p); b_ += `<path d="M0 ${f1(z.y0)}H${PW}" fill="none" stroke="${on_ ? z.col : 'var(--ks)'}" stroke-width="${on_ ? 2.6 : 1}"${on_ ? '' : ` opacity=".45"${z.p === now ? ' stroke-dasharray="2 4"' : ''}`}/>` });   // 추천 가격의 선은 봉을 가리지 않게 봉 뒤에 둔다. 평소에는 연한 회색, 눌러 둔 것만 제 색
      if (on.has('vp')) { const p = profile(c_, k0, end), m = Math.max(...p.q); p.q.forEach((q, i) => { const a = y(p.lo + (i + 1) * p.w), w = q / m * PW * .3; b_ += `<rect x="${f1(PW - w)}" y="${f1(a + 1)}" width="${f1(w)}" height="${f1(Math.max(1, y(p.lo + i * p.w) - a - 2))}" fill="var(--ks)" opacity="${q === m ? .42 : .18}"/>` }) }
      if (on.has('mk')) gaps(c_, i_).forEach(q => { if (q.i >= end) return; const a = Math.max(0, x(q.i - k0)); b_ += `<rect x="${f1(a)}" y="${f1(y(q.b))}" width="${f1(PW - a)}" height="${f1(Math.max(2, y(q.a) - y(q.b)))}" fill="var(--${q.u ? 'ku' : 'kd'})" opacity=".13"/>`; if (y(q.a) > TT && y(q.b) < B) lab += tx(PW - 6, (y(q.a) + y(q.b)) / 2 + 4, '빈틈', 'text-anchor="end" class="h"') });
      if (on.has('ich')) b_ += area(P.sa, P.sb, 'var(--kc)', .2) + ln(P.sa, 'var(--kc)', 1.2) + ln(P.sb, 'var(--kc)', 1.2, y, 'stroke-dasharray="4 3"') + ln(P.tk, 'var(--ka)', 1.4) + ln(P.kj, 'var(--kj)', 1.4);
      if (on.has('bb')) b_ += area(P.bu, P.bl, 'var(--kt)', .1) + ln(P.bu, 'var(--kt)', 1.3) + ln(P.bl, 'var(--kt)', 1.3);
      if (on.has('fib')) { const a = Hh.indexOf(Math.max(...Hh)), b = Ll.indexOf(Math.min(...Ll)), U_ = a > b, h_ = Hh[a], l_ = Ll[b]; [0, .236, .382, .5, .618, 1].forEach(r => { const p = U_ ? h_ - (h_ - l_) * r : l_ + (h_ - l_) * r; b_ += `<line x1="0" x2="${PW}" y1="${f1(y(p))}" y2="${f1(y(p))}" stroke="var(--k60)" stroke-dasharray="2 3" opacity=".8"/>`; lab += tx(4, y(p) - 4, `${(r * 100).toFixed(r * 1000 % 10 ? 1 : 0)}% ${short(p)}`, 'class="h"') }) }
      const thin = bw > 4 ? 1.4 : 1; let wick = {u: '', d: ''}, body = {u: '', d: ''};
      for (let i = 0; i < N; i++) { const q = X[i] >= O[i] ? 'u' : 'd', a = y(Math.max(O[i], X[i])), b = Math.max(1.2, y(Math.min(O[i], X[i])) - a); wick[q] += `M${f1(x(i))} ${f1(y(Hh[i]))}V${f1(y(Ll[i]))}`; body[q] += `M${f1(x(i) - bw / 2)} ${f1(a)}h${f1(bw)}v${f1(b)}h-${f1(bw)}z` }
      for (const q of 'ud') b_ += `<path d="${wick[q]}" stroke="var(--k${q})" stroke-width="${thin}"/><path d="${body[q]}" fill="var(--k${q})"/>`;
      const mas = MA.filter(m => mini ? ['m20', 'm60', 'm200'].includes(m[0]) : true); if (on.has('ma')) mas.forEach(([k, , w]) => b_ += ln(P[k], maCol(k), mini ? Math.min(w, 2) : own_ ? Math.min(w, 1.6) : w, y, own_ ? 'opacity=".6"' : '')); else if (tf === 'd') b_ += ln(P.m200, 'var(--ki)', 2.6);
      if (on.has('sup')) [1, -1].forEach(d => b_ += ln(P.st.map((p, i) => P.sd[i] === d ? p : null), `var(--${d > 0 ? 'ku' : 'kd'})`, 2.4));
      const ends = mini ? [] : [[Hh.indexOf(Math.max(...Hh)), Hh, '최고', -7], [Ll.indexOf(Math.min(...Ll)), Ll, '최저', 17]].map(([i, a, w, dy]) => ({x: x(i), y: Math.min(y(a[i]) + dy, B - 1), s: `${w} ${money(a[i], t)}`}));
      let ly = -99; if (on.has('sr')) i_.lev.forEach((q, j) => { if (q.p > hi || q.p < lo || small && j && i_.lev[j - 1].up === q.up) return; b_ += `<line x1="0" x2="${PW}" y1="${f1(y(q.p))}" y2="${f1(y(q.p))}" stroke="var(--ks)" ${own_ ? 'stroke-width="1" stroke-dasharray="3 6" opacity=".5"' : 'stroke-width="1.4" stroke-dasharray="10 5"'}/>`; const Y = y(q.p) + (q.up || y(q.p) + 15 > B - 2 ? -5 : 15), by_ = ends.filter(e => Math.abs(e.y - Y) < 16), far = by_.some(e => e.x < 210); if (Math.abs(Y - ly) < 15 || small && far && by_.some(e => e.x > PW - 190)) return; ly = Y; lab += tx(far ? PW - 6 : 4, Y, `${q.up ? '저항' : '지지'} ${short(q.p)}${q.k > 1 ? `, ${q.k}번` : ''}`, `class="h" font-weight="600"${far ? ' text-anchor="end"' : ''}`) });
      if (on.has('mk')) { crosses(i_).forEach(q => { const i = q.i - k0; if (i < 0 || i >= N) return; const Y = q.u ? Math.min(y(Ll[i]) + 12, B - 24) : Math.max(y(Hh[i]) - 12, TT + 24), e = x(i) < 40 ? 'start' : x(i) > PW - 40 ? 'end' : 'middle'; lab += `<path d="M${f1(x(i))} ${f1(Y)}l-6 ${q.u ? 10 : -10}h12z" fill="var(--${q.u ? 'ku' : 'kd'})"/>` + tx(x(i), Y + (q.u ? 23 : -14), q.u ? '골든' : '데드', `class="h" font-weight="700" text-anchor="${e}"`) }) }
      if (opt.lines && tf === 'd') { const at = d => c_.t.indexOf(d) - k0; opt.lines.forEach(([d1, p1, d2, p2, w]) => { const i = at(d1), j = at(d2); if (i === j || c_.t.indexOf(d1) < 0 || j < 0) return; const s = Math.log(p2 / p1) / (j - i), v = q => p1 * Math.exp(s * (q - i)), a = Math.max(0, i), m = Math.min(j, N - 1); let p = ''; for (let q = a; q <= m; q++) p += (p ? 'L' : 'M') + f1(x(q)) + ' ' + f1(y(v(q))); b_ += `<path d="${p}" fill="none" stroke="var(--kln,#8a6a4a)" ${own_ ? 'stroke-width="1.4" opacity=".6"' : 'stroke-width="2.2"'}/>`; let e = Math.max(a, m - Math.round(N * .16)); while (e > a && (v(e) > hi || v(e) < lo)) e--; const low_ = w === '지지선', Y = y(v(e)) + (low_ ? 17 : -8); if (Y > 12 && Y < B && !ends.some(z => Math.abs(z.y - Y) < 15 && Math.abs(z.x - x(e)) < 110) && !(low_ && small && x(e) < 170 && Math.abs(ly - Y) < 15)) lab += `<text class="h" x="${f1(x(e))}" y="${f1(Y)}" text-anchor="${low_ ? 'middle' : 'end'}" font-size="13" font-weight="700" fill="var(--kln,#8a6a4a)">${w}</text>` }) }
      ends.forEach(q => { const w = q.s.length * 8.6, a = q.x > PW * .7 ? 'end' : q.x < PW * .3 ? 'start' : 'middle', X_ = a === 'start' ? q.x : Math.max(q.x, a === 'end' ? w : w / 2);   // 좁은 차트에서 글자가 왼쪽 밖으로 잘리지 않게
        lab += `<text class="h" x="${f1(X_)}" y="${f1(q.y)}" text-anchor="${a}" font-size="13" font-weight="700" fill="var(--ki)">${q.s}</text>` });
      Z.forEach(z => { if (!z.off && !own_) b_ += `<path d="M0 ${f1(z.y0)}H${PW}" fill="none" stroke="${z.col}" stroke-width="${z.p === now ? 1 : 2}" stroke-dasharray="${z.p === now ? '2 4' : '8 4'}"/>` });
      g += `<g clip-path="url(#${cid})">${b_}</g>${lab}`;
      /* 지금 값만 꽉 찬 딱지, 사고파는 값은 옅은 바탕에 색 글자 */
      const soft = z => z.p === now || lit(z.p) ? z.col : `color-mix(in oklab,${z.col} 13%,var(--kb))`, tone = z => z.p === now || lit(z.p) ? z.ink : z.col === 'var(--ksome)' ? 'var(--kstop)' : z.col === 'var(--kslow)' ? 'var(--kslowt)' : z.col;
      Z.forEach(z => { const X_ = PW + gap_, on_ = lit(z.p); if (!z.off && (own_ || Math.abs(z.y - z.y0) > 1)) g += `<path d="M${PW} ${f1(z.y0)}L${X_} ${f1(z.y)}" ${own_ && !on_ ? 'stroke="var(--ks)" stroke-width="1" opacity=".6"' : `stroke="${z.col}" stroke-width="${on_ ? 2.6 : 1.5}"`}/>`;
        g += mini ? `<rect x="${X_}" y="${f1(z.y - 9)}" width="${R - 3}" height="18" rx="3" fill="${soft(z)}"/><text x="${X_ + 4}" y="${f1(z.y + 4)}" font-size="12" font-weight="700" fill="${tone(z)}" style="stroke:none">${Math.abs(z.p) >= 1000 ? money(z.p, t) : z.p.toFixed(1)}${z.off.trim()}</text>`
          : slimT ? `<rect x="${X_}" y="${f1(z.y - 10)}" width="${R - gap_}" height="20" rx="4" fill="${soft(z)}"/><text x="${X_ + 6}" y="${f1(z.y + 4)}" font-size="12" fill="${tone(z)}">${z.a.replace(/^지금 | [+−]?[\d.]+%$/g, '')} <tspan font-weight="700">${money(z.p, t)}</tspan></text>`
          : `<rect x="${X_}" y="${f1(z.y - 18)}" width="${R - gap_}" height="36" rx="4" fill="${soft(z)}"/><text x="${X_ + (small ? 4 : 8)}" y="${f1(z.y - 4)}" font-size="${small ? 11 : 12}" fill="${tone(z)}">${z.a}${z.off}</text><text x="${X_ + 8}" y="${f1(z.y + 12)}" font-size="${money(z.p, t).length > 8 ? 13 : 15}" font-weight="700" fill="${tone(z)}">${money(z.p, t)}</text>` });
      if (ribbon) { const s = c_.s.slice(k0, end); for (let i = 0, j; i < N; i = j) { for (j = i; j < N && WORD[s[j]]?.[0] === WORD[s[i]]?.[0]; j++); if (WORD[s[i]]) g += `<rect x="${f1(i * step)}" y="${PB}" width="${f1((j - i) * step)}" height="${ribbon}" fill="${WORD[s[i]][1]}"/>` } if (!small) g += tx(PW + gap_ + 2, PB + 9, '그날의 답') }

      // 아래 칸
      const read = {}, marks_ = [], told_ = (k, i) => read[k]?.(i) || (read[k] && c_.live && k0 + i === L_ - 1 ? '전날 ' + read[k](i - 1) : read[k]?.(i));
      panes.forEach((k, z) => {
        const t0 = PB + ribbon + (ribbon ? 8 : 0) + z * PH, a0 = t0 + (mini ? 4 : 23), b0 = t0 + PH - 5, col = IND[k].c; let l1, h1, q = '', side_ = [], sigY = null, mark = '', told = '';
        const Y = p => b0 - (p - l1) / (h1 - l1 || 1) * (b0 - a0), rng = (...a) => { const v = a.flat().filter(nz); l1 = Math.min(...v); h1 = Math.max(...v) }, L = (a, cl, w = 1.8) => q += ln(a, cl, w, Y);
        const guide = (p, w = p) => { q += `<line x1="0" x2="${PW}" y1="${f1(Y(p))}" y2="${f1(Y(p))}" stroke="var(--kl)" stroke-dasharray="3 3"/>`; side_.push([Y(p), w]) }, val = (...a) => i => a.map(([b, fn]) => nz(b[i]) ? fn(b[i]) : '').filter(Boolean).join(', ');
        const bars = (a, cl, op, z0 = 0) => { const A = {}; a.forEach((p, i) => { if (nz(p)) { const e = cl(i, p); A[e] = (A[e] || '') + `M${f1(x(i) - bw / 2)} ${f1(Y(z0))}V${f1(Y(p))}h${f1(bw)}V${f1(Y(z0))}z` } }); Object.entries(A).forEach(([c, d]) => q += `<path d="${d}" fill="${c}" opacity="${op}"/>`) };
        const sigL = () => { const a = P[SIG[k][0]], v = last(a); L(a, 'var(--ksig)', 2); if (nz(v)) sigY = Y(v) };
        const two = p => (p < 0 ? '−' : '') + Math.abs(p).toFixed(Math.abs(p) >= 100 ? 0 : small && Math.abs(p) >= 10 ? 1 : 2);
        if (k === 'vol') { l1 = 0; h1 = Math.max(...V) || 1; bars(V, i => rise(i), .6); L(P.v20, 'var(--ki)', 1.3); read[k] = val([V, vol_], [P.v20, p => '20평균 ' + vol_(p)]) }
        if (k === 'rsi' || k === 'mfi') { [l1, h1] = [0, 100]; const m = k === 'rsi' ? [30, 70] : [20, 80]; q += `<rect width="${PW}" y="${f1(Y(m[1]))}" height="${f1(Y(m[0]) - Y(m[1]))}" fill="var(--kp)"/>`; m.forEach(p => guide(p)); L(P[k], col); read[k] = val([P[k], p => p.toFixed(1)]) }
        if (k === 'sto') { [l1, h1] = [0, 100]; guide(20); guide(80); sigL(); L(P.k, col, 2); read[k] = val([P.k, p => key(col, 'K ' + p0(p))], [P.d, p => key('var(--ksig)', '시그널(D) ' + p0(p))]) }
        if (k === 'macd') { rng(P.macd, P.sig, P.hist, [0]); bars(P.hist, (i, p) => `var(--k${p > 0 ? 'u' : 'd'})`, .45); guide(0); sigL(); L(P.macd, col, 2); read[k] = val([P.macd, p => key(col, 'MACD ' + two(p))], [P.sig, p => key('var(--ksig)', '시그널 ' + two(p))]) }
        if (k === 'adx') { rng(P.adx, P.pdi, P.mdi, [0, 40]); guide(20); L(P.pdi, 'var(--ku)', 1.3); L(P.mdi, 'var(--kd)', 1.3); L(P.adx, col); read[k] = val([P.adx, p0], [P.pdi, p => '+DI ' + p0(p)], [P.mdi, p => '−DI ' + p0(p)]) }
        if (k === 'dis') { rng(P.dis, [98, 102]); guide(100); L(P.dis, col); read[k] = val([P.dis, p => p.toFixed(1)]) }
        if (k === 'obv') { rng(P.obv, P.obvm); sigL(); L(P.obv, col, 2); read[k] = i => nz(P.obvm[i]) ? `${key(col, 'OBV')}가 ${key('var(--ksig)', '시그널')} ${P.obv[i] > P.obvm[i] ? '위' : '아래'}` : '' }
        if (k === 'rs' && P.rs.some(nz)) { const b = P.rs.find(nz), a = P.rs.map(p => nz(p) ? (p / b - 1) * 100 : null); rng(a, [0]); guide(0, '0%'); L(a, col); read[k] = val([a, p => sg(p)]) }
        if (k === 'atr') { rng(P.atr, [0]); L(P.atr, col); read[k] = val([P.atr, p => p.toFixed(1) + '%']) }
        if (!mini && !quiet() && RULE[k]) { const X_ = hits(k), z_ = small ? 4.5 : 5.5, e = X_[X_.length - 1], A = P[RULE[k].a];
          X_.forEach(({i, u}) => { const j = i - k0; if (j < 0 || j >= N) return; const Y_ = u ? Math.min(b0 - z_ * 1.7, Y(A[j]) + 5) : Math.max(a0 + z_ * 1.7, Y(A[j]) - 5); marks_.push({k, i, x: x(j), y: Y_ + (u ? 1 : -1) * z_ * .9}); mark += `<path d="M${f1(x(j))} ${f1(Y_)}l${-z_} ${f1((u ? 1 : -1) * z_ * 1.7)}h${2 * z_}z" fill="var(--k${u ? 'u' : 'd'})" stroke="var(--kb)" stroke-width="1.5" paint-order="stroke"/>` });
          told = `<text x="${W}" y="${f1(t0 + 16)}" font-size="13" text-anchor="end" class="h" fill="var(--ks)">${small ? '' : '마지막 신호 '}${e ? `<tspan font-weight="700" fill="var(--k${e.u ? 'u' : 'd'})">${e.u ? '▲ 매수' : '▼ 매도'}</tspan> ${tf === 'd' || W < 300 ? '' : c_.t[e.i].slice(2, 4) + '.'}${+c_.t[e.i].slice(5, 7)}.${+c_.t[e.i].slice(8)}` : small ? '' : '없음'}</text>` }
        g += `<line x1="0" x2="${W}" y1="${f1(t0)}" y2="${f1(t0)}" stroke="var(--kl)"/>${q}${mark}${told}`;
        g += mini ? (z ? tx(PW + 5, t0 + PH / 2 + 4, `RSI ${p0(last(P.rsi))}`) : tx(PW + 5, t0 + PH / 2 + 4, '거래량')) : `<text x="0" y="${f1(t0 + 16)}" font-size="13" font-weight="700" fill="${k === 'vol' ? 'var(--ki)' : col}" class="h">${small && k === 'macd' ? '' : IND[k].n}<tspan dx="${small && k === 'macd' ? 0 : 7}" font-weight="500" fill="var(--ki)" data-v="${k}">${told_(k, N - 1) ?? '자료 없음'}</tspan></text>`;
        if (!mini) { if (side_.length === 2) { const [p, q_] = side_, gap = Math.abs(p[0] - q_[0]), m = (15 - gap) / 2; if (m > 0) { const d = p[0] > q_[0] ? m : -m; p[0] += d; q_[0] -= d } } side_.forEach(([Y_, w]) => g += tx(PW + gap_ + 2, Y_ + 4, w)) } // 좁은 칸에서 두 눈금 글자가 포개지지 않게
        if (!mini && sigY != null) { const Y_ = Math.min(b0 - 2, Math.max(told ? t0 + 30 : a0 + 2, sigY)); g += `<text x="${PW + (side_.some(([s]) => Math.abs(s - Y_) < 15) ? gap_ + 24 : gap_ + 2)}" y="${f1(Y_ + 4)}" font-size="12" font-weight="700" fill="var(--ksig)">시그널</text>` }
      });
      if (mini && W > 200) { let X_ = 2; g += mas.map(([k, m]) => { const s = `<line x1="${X_}" x2="${X_ + 10}" y1="10" y2="10" stroke="${maCol(k)}" stroke-width="2.5"/><text class="h" x="${X_ + 13}" y="14" font-size="12" fill="var(--ks)">${m}일</text>`; X_ += m > 99 ? 50 : 42; return s }).join(''); if (c_.live && c_.at && PW - X_ > 60) g += `<text class="h" x="${PW - 4}" y="14" text-anchor="end" font-size="12" fill="var(--ks)">장중 ${c_.at}</text>` }
      svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.innerHTML = g + '<g data-cur visibility="hidden"></g>'; if ($('.skc-t')) $('.skc-t').hidden = true;
      if (own_) press(Z, PW + gap_, R - gap_, slimT ? 20 : 36, key_, t);
      G = {x, step, N, k0, PW, R, H, bot, TT, B, y, inv, D, O, Hh, Ll, X, V, P, read, told_, t, W, xh, panes, marks: marks_}; tell(N - 1); if (box.clientHeight !== H) return draw();
      $$('[data-n]').forEach(b => b.setAttribute('aria-pressed', end === L_ && n === Math.min(+b.dataset.n, L_)));
    };
    // 가격표마다 투명한 단추를 겹친다. 누르면 그 가격의 선만 제 색으로 진해지고, 다시 누르면 풀린다. 쥐, 손가락, 자판이 모두 같은 길로 간다
    const press = (Z, X_, w, h, key_, t) => { const p_ = $('.skc-p'), had = [...p_.querySelectorAll('.skc-v')];
      Z.forEach((z, i) => { const b = had[i] || p_.appendChild(Object.assign(document.createElement('button'), {type: 'button', className: 'skc-v'})), k = key_(z.p), up = held.p === k;
        b.style.cssText = `left:${f1(X_)}px;top:${f1(z.y - h / 2)}px;width:${f1(w)}px;height:${h}px`; b.dataset.p = k; b.setAttribute('aria-pressed', up); b.setAttribute('aria-label', `${z.a} ${money(z.p, t)}, 이 가격의 선 진하게 보기`);
        b.onclick = () => { held.p = up ? null : k; draw() } });
      had.slice(Z.length).forEach(b => b.remove()) };
    const date = d => tf === 'm' ? `${d.slice(0, 4)}년 ${+d.slice(5, 7)}월` : `${d.slice(0, 4)}.${+d.slice(5, 7)}.${+d.slice(8)}`;
    const tell = i => { const a = $('[data-a]'); if (!a || !G) return; const {D, O, Hh, Ll, X, k0, P, read, t} = G, pv = i + k0 ? C().c[i + k0 - 1] : null, ch = pv ? (X[i] / pv - 1) * 100 : 0, s = tf === 'd' && C().s ? WORD[C().s[k0 + i]] : null, k = ch > 0 ? 'u' : ch < 0 ? 'd' : '', slim = root.classList.contains('slim');
      const lv = C().live && k0 + i === C().c.length - 1, hm = day_(o).at;
      a.innerHTML = `<b>${date(D[i])}</b>${lv ? `<span>장중${hm ? ' ' + hm : ''}</span>` : ''}${slim || C().part && tf === 'd' && k0 + i === C().c.length - 1 ? '' : `<span>시 <b>${money(O[i], t)}</b></span><span>고 <b>${money(Hh[i], t)}</b></span><span>저 <b>${money(Ll[i], t)}</b></span>`}<span class="${k}">${lv ? '지금' : '종'} <b>${money(X[i], t)}</b> ${ch > 0 ? '▲' : ch < 0 ? '▼' : ''} ${sg(ch, 2)}</span>${s && !slim && !lv ? `<span>${s[0]}</span>` : ''}`;
      const u = UNIT[tf], L = on.has('ma') ? MA.map(([m, w]) => [maCol(m), w + u, P[m]]) : tf === 'd' ? [['var(--ki)', '200일', P.m200]] : [];
      if (on.has('ich') && !slim) L.push(['var(--ka)', '전환선', P.tk], ['var(--kj)', '기준선', P.kj]); if (on.has('bb') && !slim) L.push(['var(--kt)', '밴드 위', P.bu], ['var(--kt)', '밴드 아래', P.bl]); if (on.has('sup') && !slim) L.push([P.sd[i] > 0 ? 'var(--ku)' : 'var(--kd)', '슈퍼트렌드', P.st]);
      $('[data-b]').innerHTML = L.filter(q => nz(q[2][i])).map(([c, w, q]) => `<span><i style="border-color:${c}"></i>${w}${slim ? '' : ` <b>${money(q[i], t)}</b>`}</span>`).join('') || '&nbsp;';
      ['a', 'b'].forEach(k => { const e = $(`[data-${k}]`), h = e.offsetHeight; if (h > (+e.dataset.h || 0)) { e.dataset.h = h; e.style.minHeight = h + 'px' } });   // 십자선을 옮길 때 줄이 늘었다 줄며 차트가 흔들리지 않게
      $$('[data-v]').forEach(e => { if (read[e.dataset.v]) e.innerHTML = G.told_(e.dataset.v, i) }) };
    let at = -1, late = false, kid = null;
    const cross = (i, Y) => { const g = $('[data-cur]'); if (!g || !G) return; const {x, N, PW, R, bot, TT, B, inv, D, X, y, t, H, xh} = G; at = i = Math.min(N - 1, Math.max(0, i)); if (Y == null) Y = y(X[i]); const X_ = x(i), w = tf === 'm' ? 88 : 84, l = Math.min(PW - w, Math.max(0, X_ - w / 2));
      // 가격부터 맨 아래 칸까지 꿰뚫는 선, 앞뒤 NEAR봉을 덮는 옅은 띠, 그 안에 든 화살표의 고리
      const L_ = G.panes.filter(k => RULE[k]).map(k => ({name: IND[k].n, c: IND[k].c, hits: hits(k)})), q = i + G.k0, xa = Math.max(0, X_ - (NEAR + .5) * G.step), xb = Math.min(PW, X_ + (NEAR + .5) * G.step), box = $('.skc-t');
      box.hidden = !L_.length; if (L_.length) { box.innerHTML = overlap(L_, q, tf); const left = X_ > PW / 2; box.style.left = left ? '4px' : 'auto'; box.style.right = left ? 'auto' : R + 4 + 'px' }
      let s = (L_.length ? `<rect x="${f1(xa)}" y="${TT}" width="${f1(xb - xa)}" height="${f1(bot - TT)}" fill="var(--ki)" opacity=".07"/>` + G.marks.filter(e => Math.abs(e.i - q) <= NEAR).map(e => `<circle cx="${f1(e.x)}" cy="${f1(e.y)}" r="9" fill="none" stroke="var(--ki)" stroke-width="${e.i === q ? 2 : 1.2}"/>`).join('') : '') + `<line x1="${f1(X_)}" x2="${f1(X_)}" y1="${TT}" y2="${bot}" stroke="var(--ki)" stroke-width="1.6"/><rect x="${f1(l)}" y="${H - xh}" width="${w}" height="${xh}" rx="5" fill="var(--ki)"/><text x="${f1(l + w / 2)}" y="${H - 5}" text-anchor="middle" font-size="13" font-weight="600" fill="var(--kb)" style="stroke:none">${date(D[i])}</text>`;
      if (Y >= TT && Y <= B) s += `<line x1="0" x2="${PW}" y1="${f1(Y)}" y2="${f1(Y)}" stroke="var(--ki)" stroke-dasharray="3 3"/><rect x="${PW + 2}" y="${f1(Y - 11)}" width="${R - 2}" height="22" rx="5" fill="var(--ki)"/><text x="${PW + 8}" y="${f1(Y + 5)}" font-size="13" font-weight="600" fill="var(--kb)" style="stroke:none">${money(inv(Y), t)}</text>`;
      g.innerHTML = s; g.setAttribute('visibility', 'visible'); tell(i) };
    const off = () => { $('[data-cur]')?.setAttribute('visibility', 'hidden'); const b = $('.skc-t'); if (b) b.hidden = true; at = -1; if (late) { late = false; draw() } if (G) tell(G.N - 1) };
    const zoom = (k, X_) => { const r = Math.min(1, Math.max(0, X_ / G.PW)), pin = end - n + r * n, L = C().c.length; n = Math.min(L, Math.max(20, Math.round(n * k))); end = Math.round(Math.max(n, Math.min(L, pin + (1 - r) * n))); draw() };
    // 쥐: 움직이면 세로선, 끌면 옆으로, 바퀴로 확대. 손가락: 하나로 누르고 있으면 세로선(떼면 사라짐), 둘은 확대와 옆으로
    const hands = () => { const s = $('svg'), pt = new Map(); let drag = null, two = null;
      const pos = e => { const r = s.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top] }, see = e => { const [a, b] = pos(e); cross(Math.floor(a / G.step), b) };
      const span_ = () => { const [a, b] = [...pt.values()]; return {w: Math.max(20, Math.abs(a[0] - b[0])), m: (a[0] + b[0]) / 2} };
      s.onpointerdown = e => { if (!G) return; pt.set(e.pointerId, pos(e)); try { s.setPointerCapture(e.pointerId) } catch (_) { } if (pt.size === 2) { two = {...span_(), n, end}; off() } else if (e.pointerType === 'mouse') drag = {x: e.clientX, end}; else see(e) };
      s.onpointermove = e => { if (!G) return; if (pt.has(e.pointerId)) pt.set(e.pointerId, pos(e));
        if (two && pt.size === 2) { const q = span_(), L = C().c.length, m = Math.min(L, Math.max(20, Math.round(two.n * two.w / q.w))), pin = two.end - two.n + two.m / G.PW * two.n; n = m; end = Math.round(Math.max(n, Math.min(L, pin + (1 - q.m / G.PW) * n))); return draw() }
        if (drag && Math.abs(e.clientX - drag.x) > 4) { s.classList.add('pan'); off(); end = Math.max(n, Math.min(C().c.length, Math.round(drag.end - (e.clientX - drag.x) / G.step))); return draw() }
        if (!two) see(e) };
      s.onpointerup = s.onpointercancel = e => { pt.delete(e.pointerId); if (pt.size < 2) two = null; drag = null; s.classList.remove('pan'); if (e.pointerType !== 'mouse') off() };
      // 아이패드: 길게 누를 때 뜨는 글자 고르기, 돋보기, 메뉴를 막는다
      s.addEventListener('touchstart', e => { if (e.cancelable && (!root.classList.contains('slim') || e.touches.length > 1)) e.preventDefault() }, {passive: false});   // 휴대폰에서는 위아래로 밀면 쪽이 움직인다
      s.oncontextmenu = e => e.preventDefault();
      s.onpointerleave = e => { if (!drag && e.pointerType === 'mouse') off() };
      s.onwheel = e => { if (!G) return; e.preventDefault(); if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { end = Math.max(n, Math.min(C().c.length, end + Math.round(e.deltaX / G.step))); draw() } else zoom(e.deltaY > 0 ? 1.12 : .89, pos(e)[0]) };
      s.onkeydown = e => { const d = {ArrowLeft: -1, ArrowRight: 1}[e.key]; if (d && G) { e.preventDefault(); cross((at < 0 ? G.N : at) + d) } if (e.key === 'Escape' && at >= 0) { e.stopPropagation(); off() } if ('+-='.includes(e.key) && G) zoom(e.key === '-' ? 1.15 : .87, G.PW) }; s.onblur = off };

    if (mini) { root.onclick = big; root.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); big() } } }
    size(first()); shell(); let was = el.clientWidth >= 1080 ? 2 : el.clientWidth < 640 ? 0 : 1; paint();
    const ro = new ResizeObserver(() => { const w = el.clientWidth >= 1080 ? 2 : el.clientWidth < 640 ? 0 : 1; if (!mini && w !== was) { was = w; shell() } draw() }); ro.observe(el);
    return {draw, open: big, set: d => { if (d.subject.ticker === T() && !mini) { const tail = end >= C().c.length; o = d; kid?.set(d); if (tail) end = C().c.length; if (at >= 0) late = true; else { side(); draw() } return }   // 보던 자리는 그대로. 손으로 짚고 있으면 뗀 뒤에 그린다
      if (d.subject.ticker !== T()) held.p = null; o = d; kid?.set(d); if (!frame(o.chart, tf)) tf = 'd'; size(first()); shell(); draw() }, destroy: () => { dead = true; ro.disconnect(); cancelAnimationFrame(raf); root.remove() }};
  };
  seoksChart.reads = reads; seoksChart.calc = calc; seoksChart.arrows = arrows; seoksChart.RULE = RULE; seoksChart.overlap = overlap; seoksChart.NEAR = NEAR; window.seoksChart = seoksChart;
})();
