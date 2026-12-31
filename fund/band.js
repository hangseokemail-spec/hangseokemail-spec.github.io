/* PER·PBR·PSR 밴드 차트. 실제 주가 위로 "이익(자산, 매출)의 몇 배" 선들이 지나간다.
   bandChart(상자, fund/band/<티커>.json, { size: 'mini' | 'full', kind: 'pe' | 'pb' | 'ps', fwd: true })
   상자의 너비와 높이에 맞춰 그리고, 상자가 바뀌면 다시 그린다. 돌려주는 함수를 부르면 그만 따라간다.
   색은 상자에 --bc-ink, --bc-sub, --bc-rule, --bc-band, --bc-now 를 주어 바꾼다. bandChart.note(자료, kind)는 화면에 꼭 함께 적을 설명이다. */
(() => {
  'use strict';
  const NM = { pe: 'PER', pb: 'PBR', ps: 'PSR' };
  const nice = (a, b, n) => { const s = (b - a) / n, m = 10 ** Math.floor(Math.log10(s)), k = [1, 2, 2.5, 5, 10].map(x => x * m).find(x => x >= s * .95), o = []; for (let v = Math.ceil(a / k) * k; v <= b; v += k) o.push(+v.toFixed(6)); return o; };
  const mul = v => (v >= 100 ? Math.round(v) : +v.toFixed(v < 1 ? 2 : 1)) + '배', usd = v => v >= 1000 ? Math.round(v).toLocaleString() : v >= 10 ? Math.round(v) + '' : v.toFixed(1);
  const D = { ink: 'light-dark(#15171a,#f0f1f2)', sub: 'light-dark(#565c64,#a9afb7)', rule: 'light-dark(#e6e8eb,#2a2e33)', band: 'light-dark(#4a6fb5,#6f95dd)', bandT: 'light-dark(#34569a,#9dbcf5)', now: 'light-dark(#c4261d,#ff6b5e)' };
  const VARS = 'font-family:inherit;font-variant-numeric:tabular-nums;' + Object.entries(D).map(([k, v]) => `--bc-${k}:var(--band-${k},${v})`).join(';');
  function draw(svg, J, w, h, o) {
    const k = o.kind, B = J[k], mini = o.size === 'mini', fs = mini ? 12 : 14, c = n => `var(--bc-${n})`, E = J.fwd && k === 'pe' && o.fwd !== false ? J.fwd : null;
    const txt = (x, y, s, a = '') => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${fs}" ${a}>${s}</text>`;
    if (!B) { svg.innerHTML = txt(w / 2, h / 2, `${NM[k]} 기록이 짧거나 적자라 그리지 못합니다`, `text-anchor="middle" fill="${c('sub')}"`); return null; }
    const P = J.px, n = P.length, base = P.map((p, i) => B.x[i] ? p / B.x[i] : null), L = B.at, pad = mini ? 6 : 8, R = mini ? 38 : 50, F = E ? (mini ? 36 : w < 520 ? 56 : 124) : 0;
    const last = base.at(-1), ends = [last, E && E.eps].filter(Boolean), top = Math.max(...P) * 1.08, hi = Math.min(Math.max(top, ...ends.map(b => b * L.at(-1) * 1.04)), top * 1.45);
    const low = L[0] * Math.min(...base.filter(Boolean)), lo = Math.max(0, Math.min(Math.min(...P) * .9, Math.max(low * .9, Math.min(...P) * .55))), H = h - fs - 10;
    const tk = nice(lo, hi, h < 200 ? 3 : 5), lw = Math.max(...tk.map(v => usd(v).length)) * fs * .6 + 8, x1 = w - R - F, X = i => lw + i / (n - 1) * (x1 - lw), Y = v => pad + (hi - v) / (hi - lo) * (H - pad), xf = w - R;
    const run = m => { let d = '', up = 0; base.forEach((b, i) => { if (b == null) { up = 0; return; } d += `${up ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(b * m).toFixed(1)}`; up = 1; }); return d; };
    const seg = []; { let s = -1; base.forEach((b, i) => { if (b != null && s < 0) s = i; if (s >= 0 && (b == null || i === n - 1)) { seg.push([s, b == null ? i - 1 : i]); s = -1; } }); }
    const area = (a, b) => seg.map(([s, e]) => { let u = '', v = ''; for (let i = s; i <= e; i++) { u += `${i > s ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(base[i] * b).toFixed(1)}`; v = `L${X(i).toFixed(1)} ${Y(base[i] * a).toFixed(1)}` + v; } return u + v + 'Z'; }).join('');
    let s = tk.map(v => `<path d="M${lw} ${Y(v).toFixed(1)}H${xf}" stroke="${c('rule')}"/>` + txt(lw - 6, Y(v) + fs * .35, usd(v), `text-anchor="end" fill="${c('sub')}"`)).join('');
    const yr = []; J.d.forEach((d, i) => { if (i && J.d[i - 1].slice(0, 4) !== d.slice(0, 4)) yr.push([i, d.slice(0, 4)]); }); const st = Math.ceil(yr.length / Math.max(2, Math.floor((x1 - lw) / (mini ? 58 : 84))));
    yr.filter((_, i) => (yr.length - 1 - i) % st === 0).forEach(([i, y]) => { const x = Math.min(X(i), x1 - fs * 1.1); if (x > lw + fs) s += txt(x, h - 3, y, `text-anchor="middle" fill="${c('sub')}"`); });
    // 띠: 배수가 높을수록 진하다. 그림 밖으로 나간 부분은 안쪽 svg가 잘라 낸다
    let g = ''; for (let i = 1; i < L.length; i++) g += `<path d="${area(L[i - 1], L[i])}" fill="${c('band')}" opacity="${(.06 + .22 * i / L.length).toFixed(2)}"/>`;
    L.forEach(m => { g += `<path d="${run(m)}" fill="none" stroke="${c('band')}" stroke-width="${mini ? 1.1 : 1.4}"/>`; if (E && last) g += `<path d="M${X(n - 1)} ${Y(last * m)}L${xf} ${Y(E.eps * m)}" fill="none" stroke="${c('band')}" stroke-width="${mini ? 1.1 : 1.4}" stroke-dasharray="4 4"/>`; });
    let pl = ''; P.forEach((p, i) => pl += `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(p).toFixed(1)}`);
    g += `<path d="${pl}" fill="none" stroke="${c('ink')}" stroke-width="${mini ? 2 : 2.6}" stroke-linejoin="round"/>`; if (E) g += `<path d="M${X(n - 1)} ${Y(P.at(-1))}H${xf}" stroke="${c('now')}" stroke-width="1.5" stroke-dasharray="2 4"/>`;
    s += `<svg x="0" y="${pad - 4}" width="${xf}" height="${H - pad + 4}" viewBox="0 ${pad - 4} ${xf} ${H - pad + 4}" overflow="hidden">${g}</svg><circle cx="${X(n - 1)}" cy="${Y(P.at(-1))}" r="${mini ? 4 : 5.5}" fill="${c('now')}"/>`;
    // 오른쪽 배수 이름: 서로 겹치면 건너뛴다
    const e = E ? E.eps : last; let py = 1e9; if (e) L.forEach(m => { const y = Y(e * m); if (y < pad - 2 || y > H + 2 || py - y < fs + 1) return; py = y; s += txt(xf + 5, y + fs * .35, mul(m), `font-weight="700" fill="${c('bandT')}"`); });
    // 위로 뚫고 나간 선은 뚫은 자리 옆에 이름을 단다
    let px = py < pad + fs * 2.4 ? xf : 1e9; L.forEach(m => { let x = null; const Q = base.map((b, i) => b == null ? null : [X(i), Y(b * m)]).filter(Boolean); if (E && last) Q.push([xf, Y(E.eps * m)]); if (Q.at(-1)[1] >= pad - 2) return; for (let i = Q.length - 1; i > 0; i--) if (Q[i][1] < pad && Q[i - 1][1] >= pad) { x = Q[i - 1][0] + (Q[i - 1][1] - pad) / (Q[i - 1][1] - Q[i][1]) * (Q[i][0] - Q[i - 1][0]); break; } const t = mul(m), W = t.length * fs * .62 + 6; if (x == null || x + W > px || x + W > w) return; px = x; s += txt(x + 5, pad + fs * .8, t, `font-weight="700" fill="${c('bandT')}"`); });
    if (E) s += `<path d="M${X(n - 1)} ${pad - 4}V${H}" stroke="${c('sub')}" stroke-dasharray="2 3" opacity=".6"/>` + txt((X(n - 1) + xf) / 2, h - 3, mini || w < 520 ? '추정' : '다음 회계연도 추정', `text-anchor="middle" fill="${c('sub')}"`);
    svg.innerHTML = s; return { X, Y, lw, x1, n, P, B, H, pad };
  }
  function bandChart(el, J, o = {}) {
    o = { size: 'full', kind: 'pe', ...o }; const B = J[o.kind], svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), tip = document.createElement('div'); let G = null, key = '';
    svg.style.cssText = 'display:block;position:absolute;inset:0;' + VARS;
    tip.style.cssText = 'position:absolute;top:0;pointer-events:none;display:none;padding:4px 8px;border-radius:6px;font-size:13px;line-height:1.4;white-space:nowrap;background:light-dark(#15171a,#f0f1f2);color:light-dark(#fff,#111315)';
    svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `${J.n} ${NM[o.kind]} 밴드 차트.${B && B.now ? ` 지금 ${mul(B.now)}` : ''}${B && B.med ? `, 과거 중간값 ${mul(B.med)}` : ''}${o.kind === 'pe' && J.fwd ? `, 다음 회계연도 추정 이익으로 ${mul(J.fwd.pe)}` : ''}`);
    if (getComputedStyle(el).position === 'static') el.style.position = 'relative'; el.replaceChildren(svg, tip);
    const go = () => { const w = el.clientWidth, h = el.clientHeight, k = w + 'x' + h; if (w < 120 || h < 80 || k === key) return; key = k; svg.setAttribute('width', w); svg.setAttribute('height', h); G = draw(svg, J, w, h, o); };
    const off = () => { tip.style.display = 'none'; svg.querySelector('.bc-x')?.remove(); };
    if (o.size !== 'mini') { svg.onpointermove = svg.onpointerdown = e => { if (!G) return; const x = e.clientX - svg.getBoundingClientRect().left, i = Math.round((x - G.lw) / (G.x1 - G.lw) * (G.n - 1)); if (i < 0 || i >= G.n) return off(); off(); const l = document.createElementNS(svg.namespaceURI, 'path'); l.setAttribute('class', 'bc-x'); l.setAttribute('d', `M${G.X(i)} ${G.pad}V${G.H}`); l.setAttribute('stroke', 'var(--bc-sub)'); svg.append(l); const [y, m] = J.d[i].split('-'); tip.textContent = `${y}년 ${+m}월 · ${usd(G.P[i])}달러 · ${G.B.x[i] ? NM[o.kind] + ' ' + mul(G.B.x[i]) : (o.kind === 'pb' ? '자기자본이 너무 작음' : '적자이거나 이익이 너무 작음')}`; tip.style.display = 'block'; tip.style.left = Math.max(0, Math.min(el.clientWidth - tip.offsetWidth, G.X(i) - tip.offsetWidth / 2)) + 'px'; }; svg.onpointerleave = off; }
    const r = new ResizeObserver(go); r.observe(el); go(); return () => r.disconnect();
  }
  bandChart.note = (J, k = 'pe') => (k === 'pb' ? '띠는 각 시점에 마지막으로 공시된 분기 말 자기자본의 몇 배인지를 나타냅니다.' : `띠는 각 시점에 공시된 지난 4분기 ${k === 'pe' ? '순이익' : '매출'}의 몇 배인지를 나타냅니다.`) + (k === 'pe' && J.fwd ? ` 점선은 증권사 ${J.fwd.n}곳이 추정한 다음 회계연도 이익이며, 일회성 비용을 뺀 수치라 지난 이익과 기준이 다릅니다.` : '');
  window.bandChart = bandChart;
  // 자리를 스스로 다루는 앱(석스 콜)은 svg 하나에 바로 그린다: Band.draw(svg, 너비, 높이, 자료, 'pe')
  window.Band = { draw(svg, w, h, J, k = 'pe') { svg.style.cssText += ';' + VARS; svg.setAttribute('width', w); svg.setAttribute('height', h); return draw(svg, J, w, h, { kind: k, size: w < 330 ? 'mini' : 'full' }); }, note: bandChart.note };
})();
