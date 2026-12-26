(() => {
const D = window.MAP, A = D.apps, N = D.mats.length, $ = s => document.querySelector(s);
const INK = '#17181c', YEL = '#ffc800', RAIL = '#c3c6cc';
const NUM = ['없음', '하나', '둘', '셋', '넷', '다섯', '여섯', '일곱', '여덟', '아홉', '열'];
const jong = w => { const c = w.charCodeAt(w.length - 1) - 44032; return c >= 0 && c < 11172 && c % 28 > 0; };
const j = (w, a, b) => w + (jong(w) ? a : b);

/* ── 관계 계산 ─────────────────────────────
   cell[앱][자료] = {via, ok, path:[거쳐 온 앱], bad: 확인 못 한 첫 마디} */
const cell = A.map(() => Array(N).fill(null));
A.forEach((a, i) => {
  const put = (m, v) => { const o = cell[i][m]; if (!o || v.ok > o.ok || (v.ok === o.ok && v.path.length < o.path.length)) cell[i][m] = v; };
  (a.in || []).forEach(([m, ok]) => put(m, { via: 0, ok, path: [], bad: ok ? -1 : 0 }));
  (a.from || []).forEach(([p, ms, ok]) => ms.forEach(m => {
    const s = cell[p][m]; if (!s) throw Error(`${a.n}: ${A[p].n}에 ${D.mats[m]}이 없습니다`);
    put(m, { via: 1, ok: s.ok && ok ? 1 : 0, path: [...s.path, p], bad: !s.ok ? s.bad : ok ? -1 : s.path.length + 1 });
  }));
  a.out = []; a.i = i;
});
A.forEach((a, i) => (a.from || []).forEach(([p, ms, ok]) => {
  let o = A[p].out.find(x => x.to === i); if (!o) A[p].out.push(o = { to: i, ok: 1, ms: [] }); o.ms.push(...ms); if (!ok) o.ok = 0;
}));
const last = D.stages.length - 1, finals = A.filter(a => a.s === last).map(a => a.i);
const line = D.mats.map((n, m) => {
  const has = finals.map(f => cell[f][m]).filter(Boolean), col = A.map((_, i) => i).filter(i => cell[i][m]);
  const reach = has.length ? (has.some(c => c.ok) ? 'ok' : 'maybe') : 'cut';
  const firm = col.filter(i => cell[i][m].ok);
  const cut = A.flatMap(a => (a.cut || []).filter(c => c.m === m).map(c => ({ ...c, app: a.i })))[0];
  return { n, m, reach, col, end: col[col.length - 1], firm: firm[firm.length - 1], cut };
});
const by = r => line.filter(l => l.reach === r);

/* ── 그림 도구. a = 흐르는 쪽, b = 가로지르는 쪽 ── */
let K = 1, mode = 'h';
const pen = flip => {
  const p = (a, b) => flip ? `${b.toFixed(1)} ${a.toFixed(1)}` : `${a.toFixed(1)} ${b.toFixed(1)}`;
  const o = [];
  const api = {
    o,
    band(a1, a2, b, t, kind) { // 곧은 길
      if (a2 <= a1) return;
      api.shape(`M${p(a1, b - t / 2)}L${p(a2, b - t / 2)}L${p(a2, b + t / 2)}L${p(a1, b + t / 2)}Z`, kind);
    },
    flare(a1, a2, b1, b2, t1, t2, kind) { // 굵어지며 모이는 길
      const c = (a1 + a2) / 2;
      const top = `M${p(a1, b1 - t1 / 2)}C${p(c, b1 - t1 / 2)} ${p(c, b2 - t2 / 2)} ${p(a2, b2 - t2 / 2)}`;
      const bot = `L${p(a2, b2 + t2 / 2)}C${p(c, b2 + t2 / 2)} ${p(c, b1 + t1 / 2)} ${p(a1, b1 + t1 / 2)}Z`;
      if (kind === 'gone') { const mid = `M${p(a1, b1)}C${p(c, b1)} ${p(c, b2)} ${p(a2, b2)}`; o.push(`<path d="${mid}" fill="none" stroke="${RAIL}" stroke-width="3" stroke-dasharray="1 9" stroke-linecap="round"/>`); return; }
      api.shape(top + bot, kind);
    },
    shape(d, kind) {
      o.push(kind === 'maybe' ? `<path d="${d}" fill="url(#hat)" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>` : `<path d="${d}" fill="${INK}"/>`);
    },
    dots(a1, a2, b) { if (a2 > a1) o.push(`<path d="M${p(a1, b)}L${p(a2, b)}" stroke="${RAIL}" stroke-width="3" stroke-dasharray="1 9" stroke-linecap="round"/>`); },
    stop(a, b, h) { // 공사장 가림판
      const w = 13, x = flip ? b - h / 2 : a - w / 2, y = flip ? a - w / 2 : b - h / 2, W = flip ? h : w, H = flip ? w : h;
      o.push(`<rect x="${x}" y="${y}" width="${W}" height="${H}" rx="2" fill="url(#bar)" stroke="${INK}" stroke-width="2"/>`);
    },
    node(a, b, r, c) { o.push(node(...(flip ? [b, a] : [a, b]), r, c)); },
    fix(a, b, r) { o.push(fix(...(flip ? [b, a] : [a, b]), r)); }
  };
  return api;
};
const q = (x, y, r, f) => `<text x="${x}" y="${y}" dy=".36em" text-anchor="middle" font-size="${r * 1.35}" font-weight="800" fill="${f}">?</text>`;
const mark = (x, y, r) => `<path d="M${x - r * .38} ${y - r * .36}a${r * .39} ${r * .39} 0 1 1 ${r * .57} ${r * .36}q${-r * .19} ${r * .1} ${-r * .19} ${r * .3}" fill="none" stroke-width="${r * .23}" stroke-linecap="round"/><circle cx="${x}" cy="${y + r * .62}" r="${r * .15}" stroke="none"/>`;
function node(x, y, r, c) {
  const s = c.via ? r * .82 : r, dark = !c.via;
  let t = `<circle cx="${x}" cy="${y}" r="${s}" fill="${dark ? INK : '#fff'}" stroke="${dark ? '#fff' : INK}" stroke-width="${dark ? 2 : r * .26}"/>`;
  if (!c.ok) t += dark ? `<g stroke="#fff" fill="#fff">${mark(x, y, s * .85)}</g>` : `<g stroke="${INK}" fill="${INK}">${mark(x, y, s * .74)}</g>`;
  return t;
}
const fix = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${YEL}" stroke="${INK}" stroke-width="2" stroke-dasharray="4 3"/><path d="M${x - r * .45} ${y}h${r * .9}M${x} ${y - r * .45}v${r * .9}" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>`;
const defs = `<defs><pattern id="hat" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#fff"/><rect width="2.6" height="7" fill="${INK}"/></pattern>
<pattern id="bar" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="${YEL}"/><rect width="5" height="10" fill="${INK}"/></pattern></defs>`;
const no = n => `<em>${n}</em>`;
const px = o => Object.entries(o).map(([k, v]) => `${k}:${typeof v === 'number' ? v.toFixed(1) + 'px' : v}`).join(';');

/* ── 전체 노선 ─────────────────────────────
   cols: [{n, s, at(m) → 칸, id, fix(m)}]. flip이면 위에서 아래로 흐른다. */
function routes(box, cols, { flip, f, on, plain }) {
  const W = box.clientWidth, H = box.clientHeight, L = flip ? H : W, C = flip ? W : H;
  const pn = pen(flip), g = [], html = [];
  const pad = plain ? 16 : flip ? 24 : 32;
  const longM = Math.max(...D.mats.map(s => s.length)) + (plain ? 0 : 1.5), longA = Math.max(...cols.map(c => (flip ? c.n : c.n.replace(/ /g, '')).length));
  // 자료 이름 자리, 앱 이름 자리
  const la = flip ? (longM + .3) * f * 1.1 * K + 12 : pad + (longM - .4) * f * K * .97 + 14;
  const lb = flip ? pad + (longA + 1.7) * f * .93 * K + 16 : plain ? 0 : (f * 2.85 + longA * f * 1.21) * K + 14;
  const endA = flip ? Math.max(76, 74 * K) : plain ? 92 : Math.min(Math.max(190, W * .165), 380);
  const mg = plain ? 66 : flip ? Math.max(46, L * .07) : Math.max(84, W * .085);
  const a0 = la, a1 = L - endA - mg, sg = plain ? 0 : flip ? .35 : .55, st = Math.max(...cols.map(c => c.s));
  const pit = (a1 - a0) / (cols.length + sg * (st + 1));
  const ca = i => a0 + pit * (i + .5 + sg * (cols[i].s + .5));
  const rh = (C - lb - (flip ? pad : 6)) / N, cb = m => lb + rh * (m + .5);
  const t = Math.min(Math.max(rh * .17, 8), 15), r = Math.min(pit * .36, rh * .3, 19);
  const T = Math.min(rh * (flip ? .74 : .66), 74), bMid = flip ? C / 2 : lb + (C - lb) / 2, tb = m => bMid + (m - (N - 1) / 2) * T;
  const aE = L - endA;

  // 앱마다 옅은 세로줄과 누르는 자리
  if (!plain) cols.forEach((c, i) => {
    const a = ca(i), ms = D.mats.map((_, m) => m).filter(m => c.at(m) || c.fix(m)), z = cb(Math.max(...ms));
    const p = flip ? `M${lb - 6} ${a}H${z}` : `M${a} ${lb - 6}V${z}`;
    g.push(`<path d="${p}" stroke="#d9dbe0" stroke-width="1.5"/>`);
    const bx = flip ? { left: 0, top: a - pit / 2, width: W, height: pit } : { left: a - pit / 2, top: f * 1.25 * K + 2, width: pit, height: H - f * 1.25 * K - 2 };
    html.push(`<button class="col" data-app="${c.id}" aria-label="${c.n}" style="${px(bx)}"><span class="${flip ? '' : 'up'}" style="font-size:${f}px;${flip ? `left:${pad}px;top:50%;transform:translateY(-50%)` : `left:50%;bottom:${H - lb + 8}px;transform:translateX(-50%)`}">${flip ? no(c.id + 1) + c.n : c.n.replace(/ /g, '')}</span>${flip ? '' : `<span class="n" style="font-size:${f}px;left:0;right:0;top:${f * .3}px;text-align:center">${no(c.id + 1)}</span>`}</button>`);
  });
  if (!plain && !flip) D.stages.forEach((s, k) => { const x = cols.findIndex(c => c.s === k); html.push(`<div class="stage" style="${px({ left: ca(x) - f * .5 * K, top: 0, 'font-size': f * .94 })}">${s}</div>`); });
  g.push(''); const linesAt = g.length;

  line.forEach(l => {
    const o = pen(flip), b = cb(l.m), idx = cols.map((c, i) => i).filter(i => cols[i].at(l.m));
    const e = idx[idx.length - 1], firm = idx.filter(i => cols[i].at(l.m).ok).pop();
    const out = a1 + pit * .1, s0 = a0 - 4, dim = on != null && on !== l.m;
    if (l.reach === 'cut') {
      const sa = plain ? ca(e) + pit * .5 : e < cols.length - 1 ? Math.max((ca(e) + ca(e + 1)) / 2, ca(e) + r + 11) : ca(e) + pit * .8;
      o.band(s0, sa, b, t); o.dots(sa + 16, out, b); o.flare(out, aE, b, tb(l.m), 0, 0, 'gone');
      o.stop(sa, b, Math.min(rh * .62, 40));
    } else {
      const k = l.reach === 'ok' ? null : 'maybe', am = k ? ca(firm) : out;
      if (k) o.band(am, out + 1, b, t, k);
      o.band(s0, am + (k ? 0 : 1), b, t); o.flare(out, aE + 1, b, tb(l.m), t, T - 2.5, k);
    }
    idx.forEach(i => o.node(ca(i), b, r, cols[i].at(l.m)));
    cols.forEach((c, i) => c.fix(l.m) && o.fix(ca(i), b, r));
    g.push(`<g class="${dim ? 'dim' : ''}">${o.o.join('')}</g>`);
    const bx = flip ? { left: b - rh / 2 + 1, top: 0, width: rh - 2, height: la - 8 } : { left: 0, top: b - rh * .45, width: la - 8, height: rh * .9, 'padding-left': pad };
    html.push(`<button class="lab ${flip ? 'up' : ''} ${dim ? 'dim' : ''}" data-line="${l.m}" style="${px(bx)};font-size:${flip ? f * .98 : f * 1.06}px;${flip ? 'justify-content:flex-end' : ''}">${plain ? '' : no(l.m + 1)}${l.n}</button>`);
  });

  // 오늘의 추천. 닿지 못한 자료의 자리는 비어 있다
  const h0 = tb(0) - T / 2, h1 = tb(N - 1) + T / 2, notch = plain ? 18 : flip ? 18 : 34;
  const P = (a, b) => flip ? `${b} ${a}` : `${a} ${b}`;
  let d = `M${P(aE, h0 + 1)}`;
  line.forEach(l => { const u = tb(l.m) - T / 2, w = u + T; if (l.reach === 'cut') { d += `L${P(aE, u)}L${P(aE + notch, u)}L${P(aE + notch, w)}L${P(aE, w)}`; g.push(`<rect ${flip ? `x="${u + 3}" y="${aE + 1}" width="${T - 6}" height="${notch - 5}"` : `x="${aE + 1}" y="${u + 3}" width="${notch - 5}" height="${T - 6}"`} fill="${YEL}" stroke="${INK}" stroke-width="2" stroke-dasharray="4 3"/>`); } else d += `L${P(aE, w)}`; });
  d += `L${P(aE, h1 - 1)}L${P(L, h1 - 1)}L${P(L, h0 + 1)}Z`;
  g.push(`<path d="${d}" fill="${INK}"/>`);
  const eb = flip ? { left: h0 + 20, top: aE + notch, width: h1 - h0 - 40, height: endA - notch } : { left: aE + notch + (plain ? 10 : 16), top: h0, width: endA - notch - (plain ? 16 : 28), height: h1 - h0 };
  const big = plain ? 19 : flip ? 24 : Math.min(f * 2, (endA - notch - 28) / 3.1 / K);
  html.push(`<div class="end" style="${px({ ...eb, 'font-size': big })}">${flip ? '오늘의 추천' : '오늘의<br>추천'}</div>`);
  box.innerHTML = `<svg class="draw" role="img" aria-label="자료에서 판단까지 이어지는 길">${defs}${g.join('')}</svg>` + html.join('');
  box.prepend(...box.querySelectorAll('.col')); // 누르는 바탕은 길 아래에 깐다
}
const appCols = () => A.map(a => ({ n: a.n, s: a.s, id: a.i, at: m => cell[a.i][m], fix: m => (a.cut || []).some(c => c.m === m) }));
const stageCols = () => D.stages.map((n, s) => ({ n, s, id: s, fix: () => false, at: m => { const c = A.filter(a => a.s === s).map(a => cell[a.i][m]).filter(Boolean); return c.length ? { via: c.some(x => !x.via) ? 0 : 1, ok: c.some(x => x.ok) ? 1 : 0 } : null; } }));

/* ── 앱 하나 ───────────────────────────── */
function flows(box, a, f) {
  const phone = mode === 'p', W = box.clientWidth, g = [], html = [];
  const rows = D.mats.map((n, m) => ({ n, m, c: cell[a.i][m], x: (a.cut || []).find(c => c.m === m) })).filter(r => r.c || r.x)
    .sort((p, q) => rank(p) - rank(q));
  function rank(r) { return r.x ? 9 : (r.c.ok ? 0 : 5) + r.c.path.length; }
  const outs = a.s === last ? [{ end: 1, ok: 1 }] : a.out.length ? a.out : [{ none: 1 }];
  const pad = phone ? 16 : mode === 'v' ? 24 : 32;
  let H, inH, bx, bw, ox, oy, oh;
  const lw = pad + (phone ? 5.6 : 7.3) * f * K + 12;
  if (phone) {
    const rr = 76; inH = rows.length * rr + 24; oh = outs.length * 60; H = inH + 44 + oh; box.style.height = H + 'px';
    bw = 64; bx = W - bw; ox = 0;
  } else { H = box.clientHeight; inH = H; bw = Math.max(W * .14, ((mode === 'v' ? Math.max(...a.n.split(' ').map(s => s.length)) : a.n.length) * f * 1.75) * K + 44); bx = Math.min(W * (mode === 'v' ? .56 : .6), W - bw - W * .07 - 9 * f * K - 44); }
  const rh = Math.min(inH / rows.length, Math.max(104, inH * .19)), top = (inH - rh * rows.length) / 2 - (phone ? 10 : mode === 'v' ? Math.min(f * 1.2, rh * .2) : Math.min(f * .5, rh * .12)), T = Math.min(rh * .74, 64), t = Math.min(Math.max(rh * .16, 9), 15), r = Math.min(rh * .2, 15);
  const cy = i => top + rh * (i + .5), mid = inH / 2, ty = i => mid + (i - (rows.length - 1) / 2) * T;
  const mg = phone ? 46 : W * .075, a0 = lw, a1 = bx - mg;
  const notch = phone ? 16 : 30;
  let d = ''; const top0 = ty(0) - T / 2, bot0 = ty(rows.length - 1) + T / 2;
  const minH = phone ? 0 : 150, y0 = Math.min(top0, mid - minH / 2), y1 = Math.max(bot0, mid + minH / 2);
  const o = pen(false);
  rows.forEach((R, i) => {
    const y = cy(i), c = R.c || (R.x.at != null ? { ...cell[R.x.at][R.m], path: [...cell[R.x.at][R.m].path, R.x.at] } : null);
    let path = c ? c.path : [], reach = !!R.c;
    if (!R.c && R.x.at == null) { const e = line[R.m].end; path = [...cell[e][R.m].path, e]; }
    html.push(`<button class="lab" data-line="${R.m}" style="${px({ left: 0, top: y - rh * .4, width: lw - 8, height: rh * .8, 'padding-left': pad, 'font-size': f * 1.06 })}">${phone ? '' : no(R.m + 1)}${R.n}</button>`);
    const slot = (a1 - a0) / (path.length + (reach ? 0 : 1.25) || 1), sx = k => a0 + slot * (k + .5);
    if (reach) {
      const bad = R.c.ok ? -1 : R.c.bad, ax = bad < 0 ? a1 : bad === 0 ? a0 : sx(bad - 1);
      if (bad >= 0) o.band(ax, a1 + 1, y, t, 'maybe');
      o.band(a0 - 4, ax + 1, y, t); o.flare(a1, bx + 1, y, ty(i), t, T - 2.5, bad >= 0 ? 'maybe' : null);
    } else {
      const s = sx(path.length - 1) + slot * (mode === 'h' ? .62 : .78); o.band(a0 - 4, s, y, t); o.dots(s + 16, a1, y); o.flare(a1, bx, y, ty(i), 0, 0, 'gone'); o.stop(s, y, Math.min(rh * .5, 38));
      if (mode === 'h') html.push(`<div class="fixt" style="${px({ left: s - 6, top: y + Math.min(rh * .25, 19) + 5, 'font-size': f * .9 })}">여기서 끊겼습니다</div>`);
      o.fix(bx + notch * .5, ty(i), Math.min(T * .3, notch * .42));
    }
    path.forEach((p, k) => {
      const bad = c && !c.ok && c.bad <= k;
      o.node(sx(k), y, r, { via: 1, ok: 1 });
      html.push(`<button class="stn" data-app="${p}" style="${px({ left: sx(k), top: y + r + 3, 'font-size': mode === 'h' ? f * .93 : Math.max(12.5, Math.min(f * .93, slot * .94 / 3 / K)), padding: '2px 0 5px' })}">${mode !== 'h' ? '' : no(p + 1)}${mode !== 'h' && path.length > 1 ? A[p].n.replace(' ', '<br>') : A[p].n}</button>`);
    });
  });
  d = `M${bx} ${y0}`; rows.forEach((R, i) => { if (!R.c) { const u = ty(i) - T / 2; d += `L${bx} ${u}L${bx + notch} ${u}L${bx + notch} ${u + T}L${bx} ${u + T}`; } });
  d += `L${bx} ${y1}L${bx + bw} ${y1}L${bx + bw} ${y0}Z`;
  g.push(`<path d="${d}" fill="${INK}"/>`);
  if (phone) html.push(`<div class="end up" style="${px({ left: bx + notch, top: y0, width: bw - notch, height: y1 - y0, 'font-size': 22 })};align-items:center">${a.n}</div>`);
  else html.push(`<div class="end" style="${px({ left: bx + notch + 4, top: y0, width: bw - notch - 8, height: y1 - y0, 'font-size': f * 1.75 })}">${mode === 'v' ? a.n.replace(/ /g, '<br>') : a.n}</div>`);
  // 나가는 것
  const wide = !phone, ob = wide ? bx + bw : 40, oT = wide ? Math.min((y1 - y0) / outs.length, 46) : 40, orh = wide ? Math.min(H / outs.length, 104) : 60, omid = wide ? mid : inH + 44 + oh / 2;
  if (phone) { g.push(`<path d="M0 ${inH + 40}H40V${H}H0Z" fill="${INK}"/>`); html.push(`<div class="fixt" style="${px({ left: 16, top: inH + 8, 'font-size': 16 })}">${j(a.n, '이', '가')} 넘기는 곳</div>`); }
  const om = wide ? W * .07 : 50, oe = ob + om;
  outs.forEach((q0, i) => {
    const y = omid + (i - (outs.length - 1) / 2) * orh, ys = wide ? mid + (i - (outs.length - 1) / 2) * oT : y;
    if (q0.none) { o.band(ob - 1, ob + om * .5, y, t); o.stop(ob + om * .5, y, 38); html.push(`<div class="out" style="${px({ left: ob + om * .5 + 18, top: y - f * 1.25 * K, 'font-size': f * 1.06 })}"><b>받는 앱이</b><b>아직 없습니다</b></div>`); return; }
    const kind = q0.ok ? null : 'maybe';
    o.flare(ob - 1, oe, ys, y, wide ? oT - 2.5 : t, t, kind);
    o.o.push(`<path d="M${oe - 1} ${y - t * 1.25}L${oe + t * 1.7} ${y}L${oe - 1} ${y + t * 1.25}Z" fill="${INK}"/>`);
    const nm = q0.end ? '오늘의 추천' : A[q0.to].n, sm = q0.end ? '' : [...new Set(q0.ms)].map(m => D.mats[m]), tx = oe + t * 1.7 + 10;
    const fit = Math.floor((W - tx - 12) / (f * .84 * K)), two = sm.length ? pack(sm, fit) : '';
    html.push(`<button class="out" ${q0.end ? 'data-home' : `data-app="${q0.to}"`} style="${px({ left: tx, top: y, 'font-size': f * 1.06, padding: '4px 4px' })};transform:translateY(-50%)"><b>${q0.end ? '' : no(q0.to + 1)}${nm}</b>${two ? `<small style="font-size:${f * .86}px">${two}</small>` : ''}</button>`);
  });
  g.push(...o.o);
  box.innerHTML = `<svg class="draw" role="img" aria-label="${a.n}에 들어오고 나가는 길">${defs}${g.join('')}</svg>` + html.join('');
}
const pack = (w, n) => { const s = w.join(', '); if (s.length <= n || w.length < 2) return s; const k = Math.ceil(w.length / 2), h = w.slice(0, k).join(', ') + ',<br>' + w.slice(k).join(', '); return Math.max(w.slice(0, k).join(', ').length + 1, w.slice(k).join(', ').length) <= n ? h : `${w[0]} 밖 ${NUM[w.length - 1]}`; };

/* ── 글 ───────────────────────────────── */
const key = (kinds) => {
  const s = (w, x) => `<svg width="${w}" height="24" viewBox="0 0 ${w} 24">${x}</svg>`, B = `<path d="M0 12H34" stroke="${INK}" stroke-width="8"/>`;
  const all = {
    direct: [s(34, B + node(17, 12, 10, { via: 0, ok: 1 })), '바로 들어옴'], via: [s(34, B + node(17, 12, 11, { via: 1, ok: 1 })), '다른 앱을 거쳐 들어옴'],
    none: [s(34, B), '지나감(쓰지 않음)'], maybe: [s(34, `<rect x="1" y="7" width="32" height="10" fill="url(#hat)" stroke="${INK}" stroke-width="2"/>`), '아직 확인 못 함'],
    q: [s(24, node(12, 12, 11, { via: 1, ok: 0 })), '확인 못 한 연결'],
    stop: [s(34, `<path d="M0 12H14" stroke="${INK}" stroke-width="8"/><rect x="14" y="1.5" width="12" height="21" rx="2" fill="url(#bar)" stroke="${INK}" stroke-width="2"/>`), '끊긴 곳'], fix: [s(24, fix(12, 12, 10)), '이어야 할 곳']
  };
  $('#key').innerHTML = kinds.map(k => `<span>${all[k][0]}${all[k][1]}</span>`).join('');
};
const names = ls => ls.map((l, i) => i === ls.length - 1 ? `<b>${l.n}</b>` : i === ls.length - 2 ? `<b>${l.n}</b>${jong(l.n) ? '과' : '와'} ` : `<b>${l.n}</b>, `).join('');
const J = (s, w, a, b) => s + (jong(w) ? a : b);


// 막힌 곳 목록. 번호를 그대로 부르면 어디인지 안다
const holes = () => '<h3>막힌 곳</h3>' + line.filter(l => l.cut).map(l => `<button data-app="${l.cut.app}"><b>자료 ${l.m + 1} → 앱 ${l.cut.app + 1}</b><span>${l.n}이 ${A[l.cut.app].n}에 안 들어옴</span></button>`.replace(`${l.n}이`, j(l.n, '이', '가'))).join('') + D.turnCut.map(c => `<button data-go2="rule"><b>기억 ${c.mem} → 때 ${c.at}</b><span>${c.why}</span></button>`).join('');
/* ── 한 바퀴 ─────────────────────────────
   위쪽 길은 매일, 아래쪽 길은 매주. 자료 가닥이 모여 판단이 되고, 규칙 가닥이 걸러져 다시 분석으로 들어간다. */
const memKind = s => ({ dir: s[0], bad: s[1] === '!', ask: s[1] === '?' });
const pipe = (d, kind, w = 9) => kind === 'gone' ? `<path d="${d}" fill="none" stroke="${RAIL}" stroke-width="3" stroke-dasharray="1 9" stroke-linecap="round"/>`
  : `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${w}"/>` + (kind === 'maybe' ? `<path d="${d}" fill="none" stroke="#fff" stroke-width="${w - 4}"/><path d="${d}" fill="none" stroke="${INK}" stroke-width="${w - 4}" stroke-dasharray="3 5"/>` : '');
const tip = (x, y, dir, s = 13) => { const [a, b] = { u: [0, -1], d: [0, 1], l: [-1, 0], r: [1, 0] }[dir]; return `<path d="M${x + a * s} ${y + b * s}L${x - b * s * .8} ${y - a * s * .8}L${x + b * s * .8} ${y + a * s * .8}Z" fill="${INK}"/>`; };
const disc = (x, y, r, n) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#fff" stroke="${INK}" stroke-width="${r * .2}"/>`;
const num = (x, y, s, n) => `<div class="num" style="${px({ left: x - s, top: y - s, width: s * 2, height: s * 2, 'font-size': s * 1.12 })}">${n}</div>`;
const info = (s, i, f, w, css) => `<button class="info" data-go2="${s.go}" style="${css};${px({ width: w, 'font-size': f })}"><b style="font-size:${f * 1.5}px">${s.n}</b><span>${s.t}, ${s.who}</span><span>${s.rule}</span></button>`;
// 가닥 묶음: 갈래 n개를 길 폭 R 안에 고르게. 벌어짐 → 곧게 → 모임
function strands(o, a1, a2, b, R, list, open, close) {
  const n = list.length, T = R / n, t = Math.max(T * .52, 3), s = Math.sign(a2 - a1), m = Math.abs(a2 - a1);
  const p1 = a1 + s * open, p2 = a2 - s * close;
  list.forEach((k, i) => {
    const y = b + (i - (n - 1) / 2) * T, lo = k.stop != null ? p1 + s * (Math.abs(p2 - p1)) * k.stop : p2;
    if (open) o.flare(a1, p1, y, y, T + .6, t);
    o.band(Math.min(p1, lo) - .5, Math.max(p1, lo) + .5, y, t);
    if (k.stop == null) { if (close) o.flare(p2, a2, y, y, t, T + .6); }
    else if (k.cut) { o.dots(Math.min(lo, a2) + 12, Math.max(lo, a2) - 4, y); o.stop(lo, y, Math.max(T * 1.5, 15)); }
    else o.o.push(`<circle cx="${o.flip ? y : lo}" cy="${o.flip ? lo : y}" r="${t * 1.05}" fill="${INK}"/>`);
  });
}
function loop(box, f) {
  const W = box.clientWidth, g = [], html = [], S = D.turn, tall = mode !== 'h', phone = mode === 'p';
  const mats = line.map(l => l.reach === 'cut' ? { stop: .62, cut: 1 } : {}), rs = D.rules.map((r, i) => r.to ? { stop: .5 + (i % 3) * .16 } : {}), live = D.rules.filter(r => !r.to).length;
  const o = pen(tall); o.flip = tall;
  if (!tall) {
    const H = box.clientHeight, tx = f * 4.75 * K + 14, R = Math.min(Math.max((H - tx * 2) * .19, 44), 112), y1 = tx + R * .5, y2 = H - tx - R / 2 - 6, rr = R * .33;
    const X = [.075, .345, .575, .8, .8, .575, .345].map(v => v * W), xj = W * .238, xr = W * .955 - R / 2, c = Math.min((y2 - y1) / 2, R * 1.1);
    // 매일 가는 길
    const yf = y1 + R * .2, xf = W * .152, xg = xj - 2;
    strands(o, -4, xf, yf, R * 1.4, mats, 0, 0);
    const thru = line.filter(l => l.reach !== 'cut');
    thru.forEach((l, k) => { const T = R * 1.4 / N, S1 = R / thru.length; o.flare(xf - 1, xg + 1, yf + (l.m - (N - 1) / 2) * T, y1 + (k - (thru.length - 1) / 2) * S1, T * .52, S1 + .6); });
    o.band(xg, xr - c + 1, y1, R);
    const fl = R * .3; g.push(`<path d="M${xj - fl} ${y1 + R / 2 - 1}Q${xj} ${y1 + R / 2} ${xj} ${y1 + R / 2 + fl}H${xj + 2}V${y1 + R / 2 - 1}Z" fill="${INK}"/>`);
    // 돌아오는 길
    g.push(`<path d="M${xr - c} ${y1}Q${xr} ${y1} ${xr} ${y1 + c}V${y2 - c}Q${xr} ${y2} ${xr - c} ${y2}H${X[4] - rr * .6 - 1}" fill="none" stroke="${INK}" stroke-width="${R}"/>`);
    strands(o, X[4] - rr * .6, X[5], y2, R, rs, R * .7, 0);
    const alive = rs.map((k, i) => k.stop == null ? i : -1).filter(i => i >= 0), T9 = R / rs.length, TL = R / live;
    alive.forEach((i, k) => { const ya = y2 + (i - (rs.length - 1) / 2) * T9, yb = y2 + (k - (live - 1) / 2) * TL, xm = X[5] - R * .7, t = T9 * .52; o.flare(X[5] + 1, xm, ya, yb, t, t * 1.2); o.band(X[6] + R * .7, xm + 1, yb, t * 1.2); o.flare(X[6] + R * .7 + 1, X[6], yb, yb, t * 1.2, TL + .6); });
    g.push(`<path d="M${X[6] + 1} ${y2}H${xj + R / 2 + c}Q${xj + R / 2} ${y2} ${xj + R / 2} ${y2 - c}V${y1}" fill="none" stroke="${INK}" stroke-width="${R}"/>`);
    const chev = (x, y, dir) => { const [a, b] = { r: [1, 0], l: [-1, 0], d: [0, 1], u: [0, -1] }[dir], s = R * .15; g.push(`<path d="M${x - a * s - b * s * 1.5} ${y - b * s - a * s * 1.5}L${x + a * s} ${y + b * s}L${x - a * s + b * s * 1.5} ${y - b * s + a * s * 1.5}" fill="none" stroke="#fff" stroke-width="${R * .07}" stroke-linecap="round" stroke-linejoin="round"/>`); };
    // 장기기억
    const cy1 = y1 + R / 2, cy2 = y2 - R / 2, gap = cy2 - cy1, ml = X[1] + 58, mr = X[3] - 50, n = D.mems.length, sel = f * 1.7 * K, hh = Math.min((gap - sel - 64) / n, f * 2.1 * K), my = cy1 + 30 + (gap - sel - 64 - hh * n) / 2;
    const mt = my, mb = my + hh * n, mw = mr - ml, tw = Math.min(mw * .46, f * 13 * K);
    g.push(`<path d="M${ml + tw + 1} ${mt + 1}H${mr - 1}V${mb - 1}H${ml + tw + 1}Z" fill="#fff" stroke="${INK}" stroke-width="3"/>`);
    D.mems.forEach((x, i) => { const y = mt + hh * i; if (i) g.push(`<path d="M${ml + tw} ${y}H${mr}" stroke="${INK}" stroke-width="1.5"/>`); html.push(`<button class="mem" data-go2="rule" style="${px({ left: ml + tw + 2, top: y + 2, width: mw - tw - 4, height: hh - 4, 'font-size': f, padding: '0 10px' })}">${no(i + 1)}${x.n}</button>`); });
    html.push(`<button class="info" data-go2="rule" style="${px({ left: ml, top: mt, width: tw - 12, 'font-size': f })};min-height:${mb - mt}px;justify-content:center"><b style="font-size:${f * 1.5}px">장기기억</b><span>${D.memRule.t}, ${D.memRule.who}</span>${hh * n > f * 6.6 * K ? `<span>${D.memRule.rule}</span>` : ''}</button>`);
    const ends = { 1: ml + tw * .0 - 24, 2: ml + tw + (mw - tw) * .22, 3: X[3], 5: ml + tw + (mw - tw) * .22 };
    S.forEach((s, i) => { if (!s.mem) return; const k = memKind(s.mem), up = i < 4;
      if (k.dir === 'w') { const y = (mt + mb) / 2; g.push(pipe(`M${X[i]} ${cy1 - 2}V${y - 14}Q${X[i]} ${y} ${X[i] - 14} ${y}H${mr + 14}`)); g.push(tip(mr + 13, y, 'l')); html.push(`<div class="tag" style="${px({ left: X[i] + 12, top: cy1 + 8, 'font-size': f * .94 })}">적음</div>`); return; }
      if (i === 1) { const y = (mt + mb) / 2, x = X[1]; g.push(pipe(`M${ml - 14} ${y}H${x + 14}Q${x} ${y} ${x} ${y - 14}V${cy1 + 15}`, k.ask ? 'maybe' : 0)); g.push(tip(x, cy1 + 14, 'u')); html.push(`<div class="tag" style="${px({ left: x + 16, top: cy1 + 8, 'font-size': f * .94 })}">꺼내 봄</div>`); return; }
      const x = X[i], a = up ? mt - 1 : mb + 1, b = up ? cy1 : cy2, dir = up ? 'u' : 'd', sg = up ? -1 : 1;
      if (k.bad) { const st = a + sg * Math.min(12, Math.abs(b - a) * .4); g.push(pipe(`M${x} ${a}V${st}`)); g.push(pipe(`M${x} ${st + sg * 14}V${b}`, 'gone')); const q0 = pen(true); q0.stop(st, x, 34); g.push(q0.o[0]); g.push(fix(x + 32, b - sg * 14, 11)); html.push(`<div class="tag" style="${px({ left: x + 50, top: b - sg * 14 - f * .66 * K, 'font-size': f * .94 })}">꺼내 보지 않음</div>`); }
      else { g.push(pipe(`M${x} ${a}V${b - sg * 15}`, k.ask ? 'maybe' : 0)); g.push(tip(x, b - sg * 14, dir)); }
    });
    html.push(`<div class="tag" style="${px({ left: X[5] + 26, top: cy2 - f * 1.55 * K, 'font-size': f })}"><b>자연선택</b> 규칙 ${NUM[rs.length]} 중 ${NUM[live]}만 남음</div>`);
    // 번호와 글
    S.forEach((s, i) => { const y = i < 4 ? y1 : y2, w = Math.min(i === 3 || i === 4 ? W - X[i] + rr - 14 : W * .222, f * 14.5 * K); g.push(''); html.push(num(X[i], y, rr, i + 1));
      const left = i === 0 ? 32 * Math.min(1, W / 1376) : X[i] - rr; html.push(info(s, i, f, w, `left:${left}px;${i < 4 ? `bottom:${H - y1 + R * .5 + 8}px` : `top:${y2 + R / 2 + 8}px`}`)); });
    html.push(`<div class="holes" style="${px({ left: 32 * Math.min(1, W / 1376), top: yf + R * .7 + 22, width: xj - 32 * Math.min(1, W / 1376) - 14, 'font-size': f * .96 })}">${holes()}</div>`);
    chev((X[1] + X[2]) / 2, y1, 'r'); chev((X[2] + X[3]) / 2, y1, 'r'); chev(xr, (y1 + y2) / 2, 'd'); chev(xj + R / 2, (y1 + y2) / 2, 'u');
    g.unshift(...o.o);
    S.forEach((s, i) => g.push(disc(X[i], i < 4 ? y1 : y2, rr)));
  } else {
    const st = phone ? 104 * Math.max(1, K * .98) : 0, H = phone ? st * S.length + 40 : box.clientHeight; if (phone) box.style.height = H + 'px';
    const step = (H - 52) / S.length, R = phone ? 62 : Math.min(step * .62, 96), x1 = phone ? 92 : W * .19, rr = R * .33, xb = phone ? 27 : W * .062, rb = phone ? 26 : R * .55;
    const Y = S.map((_, i) => 30 + step * (i + .5) - 8), tx = x1 + R * .72 + (phone ? 12 : 22), yj = Y[1] - step * .42;
    strands(o, -4, yj, x1, R * 1.44, mats.map(k => k.cut ? { stop: .84, cut: 1 } : k), 0, 0);
    line.forEach((l, i) => { const T = R * 1.44 / N; if (l.reach !== 'cut') o.flare(yj - 1, Y[1] - rr * .6, x1 + (i - (N - 1) / 2) * T, x1 + (i - (N - 1) / 2) * R / N, T * .52, R / N + .6); });
    o.band(Y[1] - rr * .7, Y[4] + rr * .5, x1, R);
    strands(o, Y[4] + rr * .4, Y[5], x1, R, rs, step * .3, 0);
    const alive = rs.map((k, i) => k.stop == null ? i : -1).filter(i => i >= 0), T9 = R / rs.length, TL = R / live;
    alive.forEach((i, k) => { const a = x1 + (i - (rs.length - 1) / 2) * T9, b = x1 + (k - (live - 1) / 2) * TL, t = T9 * .52, m = Y[5] + step * .35; o.flare(Y[5] - 1, m, a, b, t, t * 1.2); o.band(m - 1, Y[6] - step * .3, b, t * 1.2); o.flare(Y[6] - step * .3 - 1, Y[6], b, x1 + (k - (live - 1) / 2) * rb / live, t * 1.2, rb / live + .6); });
    const c = (x1 - xb) / 2, yb = Y[6] + 2, y2 = Y[1];
    g.push(...o.o);
    g.push(`<path d="M${x1} ${yb - 3}V${yb}Q${x1} ${yb + c} ${(x1 + xb) / 2} ${yb + c}T${xb} ${yb}V${y2 + c * .9}Q${xb} ${y2 + 4} ${x1 - R * .6} ${y2 + 4}" fill="none" stroke="#fff" stroke-width="${rb + 5}"/><path d="M${x1} ${yb - 3}V${yb}Q${x1} ${yb + c} ${(x1 + xb) / 2} ${yb + c}T${xb} ${yb}V${y2 + c * .9}Q${xb} ${y2 + 4} ${x1 - R * .4} ${y2 + 4}" fill="none" stroke="${INK}" stroke-width="${rb}"/>`);
    const s0 = rb * .22, ym = (Y[3] + Y[4]) / 2; g.push(`<path d="M${xb - s0 * 1.3} ${ym + s0}L${xb} ${ym - s0}L${xb + s0 * 1.3} ${ym + s0}" fill="none" stroke="#fff" stroke-width="${rb * .12}" stroke-linecap="round" stroke-linejoin="round"/>`);
    S.forEach((s, i) => { g.push(disc(x1, Y[i], rr)); html.push(num(x1, Y[i], rr, i + 1)); html.push(info(s, i, f, phone ? W - tx - 12 : W * .31, `left:${tx}px;top:${Y[i]}px;transform:translateY(-50%)`));
      if (phone && s.mem) { const k = memKind(s.mem); html.push(`<div class="tag" style="${px({ right: 14, top: Y[i] - f * 2.1 * K, 'font-size': 14 })}">${k.bad ? '<b>기억 안 봄</b>' : k.dir === 'w' ? '기억에 적음' : k.ask ? '기억 확인 전' : '기억 꺼내 봄'}</div>`); } });
    if (!phone) {
      const mx = W * .7, mr = W - 24, mt = Y[1] + f * 7.2 * K, hh = Math.max(44, f * 2.5 * K), n = D.mems.length, mb = mt + hh * n;
      html.push(`<button class="info" data-go2="rule" style="${px({ left: mx, top: Y[1] + f * 2.1 * K, width: mr - mx, 'font-size': f })}"><b style="font-size:${f * 1.5}px">장기기억</b><span>${D.memRule.t}, ${D.memRule.who}</span></button>`);
      g.push(`<path d="M${mx} ${mt}H${mr}V${mb}H${mx}Z" fill="#fff" stroke="${INK}" stroke-width="3"/>`);
      D.mems.forEach((x, i) => { const y = mt + hh * i; if (i) g.push(`<path d="M${mx} ${y}H${mr}" stroke="${INK}" stroke-width="1.5"/>`); html.push(`<button class="mem" data-go2="rule" style="${px({ left: mx + 2, top: y + 2, width: mr - mx - 4, height: hh - 4, 'font-size': f, padding: '0 8px' })}">${no(i + 1)}${x.n}</button>`); });
      const xe = tx + W * .315, mid = (i) => Math.min(Math.max(Y[i], mt + 18), mb - 18);
      const ins = [1, 2, 3, 5].filter(i => S[i].mem), sl = ins.map((_, k) => mt + (mb - mt) * (k + .5) / ins.length), xv = ins.map((_, k) => mx - 22 - (k === 0 || k === ins.length - 1 ? 0 : 0));
      ins.forEach((i, k) => { const q0 = memKind(S[i].mem), y = Y[i], ye = sl[k], up = ins.filter((_, z) => Y[ins[z]] < sl[z] - 2), xm = mx - 26 - 18 * Math.max(0, up.indexOf(i)); const d = Math.abs(y - ye) < 2 ? `M${mx} ${ye}H${xe}` : `M${mx} ${ye}H${xm}V${y}H${xe + 8}`;
        if (q0.bad) { g.push(pipe(`M${mx} ${ye}H${mx - 12}`)); g.push(pipe(`M${mx - 32} ${ye}H${xm}V${y}H${xe}`, 'gone')); const p0 = pen(false); p0.stop(mx - 18, ye, 34); g.push(p0.o[0]); g.push(fix(xe - 6, y, 11)); }
        else if (q0.dir === 'w') { g.push(pipe(`M${xe - 14} ${y}H${xm}V${ye}H${mx - 14}`)); g.push(tip(mx - 13, ye, 'r')); }
        else { g.push(pipe(d, q0.ask ? 'maybe' : 0)); g.push(tip(xe + 6, y, 'l')); } });
      html.push(`<div class="tag" style="${px({ left: mx, top: Y[5] + f * 1.4 * K, 'font-size': f })}"><b>자연선택</b><br>규칙 ${NUM[rs.length]} 중 ${NUM[live]}만 남음</div>`);
    }
  }
  box.innerHTML = `<svg class="draw" role="img" aria-label="자료에서 추천까지 갔다가 채점과 규칙 고침을 거쳐 돌아오는 한 바퀴">${defs}${g.join('')}</svg>` + html.join('');
}

const chip = (p, name, c = '') => `<button class="${c}" data-app="${p}" aria-label="${A[p].n}">${p + 1}${name ? `<span>${A[p].n}</span>` : ''}</button>`;
/* ── 규칙과 기억 ───────────────────────── */
function ruleBook(box, f) {
  const W = box.clientWidth, side = mode === 'h', phone = mode === 'p', g = [], html = [], pad = phone ? 16 : side ? 32 : 24, n = D.rules.length;
  const H = phone ? n * 74 + 40 + 60 + D.mems.length * 92 : box.clientHeight; if (phone) box.style.height = H + 'px';
  const hd = f * 2.2 * K, o = pen(false);
  const RW = side ? W * .6 : W, RH = side ? H : phone ? n * 74 + 40 : H * .66, rh = (RH - hd) / n;
  const ln = phone ? 0 : (Math.max(...D.rules.map(r => r.n.length)) * .93 + 1.5) * f * K, x0 = pad + ln + (phone ? 0 : 16), stack = side && rh > f * 3.6 * K, nmw = Math.max(...D.rules.filter(r => !r.to).map(r => stack ? Math.max(...r.app.map(p => A[p].n.length * .9 + 2.4)) : r.app.reduce((s, p) => s + A[p].n.length * .93 + 2.9, 0))) * f * K, xe = RW - pad - (phone ? 84 : nmw + 34), xa = w => x0 + (xe - x0) * (1 - w / D.weeks);
  (xe - x0 > f * 14 * K ? [D.weeks, 8, 4, 0] : [D.weeks, 0]).forEach((w, i) => { const x = xa(w); g.push(`<path d="M${x} ${hd - 4}V${RH}" stroke="#e1e3e7" stroke-width="1.5"/>`); html.push(`<div class="stage" style="${px({ left: x, top: 0, 'font-size': f * .94 })};transform:translateX(${i === 0 ? 0 : -50}%)">${w ? w + '주 전' : '지금'}</div>`); });
  html.push(`<div class="stage" style="${px({ left: xe + 30, top: 0, 'font-size': f * .94 })}">쓰는 앱</div>`);
  const t = Math.min(rh * .3, 16);
  D.rules.forEach((r, i) => {
    const y = hd + rh * (i + .5) + (phone ? 12 : 0), a = xa(r.from), b = r.to ? xa(r.to) : xe + 12;
    html.push(`<div class="rule${r.to ? ' off' : ''}" style="${px({ left: pad, top: phone ? y - 36 : y, 'font-size': f })};${phone ? '' : 'transform:translateY(-50%)'}">${no(i + 1)}${r.n}</div>`);
    if (r.to) { o.o.push(`<rect x="${a}" y="${y - t / 2}" width="${b - a}" height="${t}" fill="#aeb1b8"/><circle cx="${b}" cy="${y}" r="${t * .85}" fill="#aeb1b8"/>`); if (!phone) html.push(`<div class="stage" style="${px({ left: a, top: y + t * .5 + 2, 'font-size': f * .88 })}">${rh > 40 ? r.why : ''}</div>`); }
    else { o.band(a, b, y, t, r.maybe ? 'maybe' : null); o.o.push(tip(b, y, 'r', t * 1.05)); }
    html.push(`<div class="chips${stack ? ' col2' : ''}" style="${px({ left: xe + 30, top: y, 'font-size': stack ? f * .9 : f })};transform:translateY(-50%)">${r.to ? '<span class="stage">탈락</span>' : r.app.map(p => chip(p, !phone)).join('')}</div>`);
  });
  // 기억: 적는 때 → 서랍 → 꺼내 보는 앱
  const mx = side ? W * .63 : 0, my = side ? 0 : RH + (phone ? 40 : 8), mw = W - mx, mh = H - my, mr = (mh - hd) / D.mems.length, wl = f * (phone ? 2.8 : 3.4) * K, bx = mx + pad * (side ? .4 : 1) + wl + 34, rl = f * (side ? 8.6 : phone ? 5.5 : 9.5) * K, bw = W - pad - rl - 44 - bx;
  html.push(`<div class="stage" style="${px({ left: bx - wl - 34, top: my, 'font-size': f * .94 })}">적는 때</div><div class="stage" style="${px({ left: bx, top: my, 'font-size': f * .94 })}">장기기억</div><div class="stage" style="${px({ left: bx + bw + 44, top: my, 'font-size': f * .94 })}">꺼내 보는 앱</div>`);
  D.mems.forEach((x, i) => {
    const y = my + hd + mr * (i + .5), bh = Math.min(mr * .72, 110), x1 = bx + bw;
    html.push(`<div class="rule" style="${px({ left: bx - wl - 34, top: y, 'font-size': f })};transform:translateY(-50%)">${D.turn[x.w - 1].n.replace(' ', '<br>')}</div>`);
    o.o.push(pipe(`M${bx - 30} ${y}H${bx - 13}`), tip(bx - 14, y, 'r', 11), `<rect x="${bx}" y="${y - bh / 2}" width="${bw}" height="${bh}" fill="#fff" stroke="${INK}" stroke-width="3"/>`);
    html.push(`<div class="memb" style="${px({ left: bx + 10, top: y - bh / 2, width: bw - 16, height: bh, 'font-size': f * 1.06 })}">${no(i + 1)}<span>${x.n}</span></div>`);
    const two = x.cut != null, col = side && mr > f * 6.2 * K, ya = y - (two && col ? f * 1.05 * K : 0), yb = y + (col ? f * 2.15 * K : bh * .27);
    o.o.push(pipe(`M${x1} ${ya}H${x1 + 22}`), tip(x1 + 21, ya, 'r', 11));
    html.push(`<div class="chips${col ? ' col2' : ''}" style="${px({ left: x1 + 44, top: ya, 'font-size': f })};transform:translateY(-50%)">${x.r.map(p => chip(p, col)).join('')}${two && !col ? chip(x.cut, col, 'miss') + (phone ? '' : '<span>못 봄</span>') : ''}</div>`);
    if (two && col) { o.stop(x1 + 12, yb, 26); html.push(`<div class="chips" style="${px({ left: x1 + 44, top: yb, 'font-size': f })};transform:translateY(-50%)">${chip(x.cut, col, 'miss')}<span>못 봄</span></div>`); }
  });
  g.push(...o.o); if (side) g.push(`<path d="M${W * .617} 0V${H}" stroke="${INK}" stroke-width="1.5"/>`);
  box.innerHTML = `<svg class="draw" role="img" aria-label="규칙이 언제 들어와 언제 빠졌는지와 기억을 누가 적고 꺼내 보는지">${defs}${g.join('')}</svg>` + html.join('');
}

let state = { view: 'loop', app: null, line: null };
const VIEWS = [['loop', '한 바퀴'], ['way', '자료 길'], ['rule', '규칙과 기억']];
function render() {
  const W = innerWidth, H = innerHeight;
  mode = W < 600 ? 'p' : W / H < 1.12 ? 'v' : 'h';
  document.body.className = { p: 'phone', v: 'tall', h: '' }[mode];
  const u = mode === 'h' ? Math.min(Math.max(Math.min(W / 1376, H / 945 * Math.min(Math.max(W / H / 1.456, 1), 1.2)), .74), 1.4) : 1;
  document.documentElement.style.setProperty('--u', u);
  K = Math.max(1, $('#probe').getBoundingClientRect().height / 100);
  const f = mode === 'h' ? Math.max(15, 18 * u) : mode === 'v' ? 17 : 16;
  const map = $('#map'), more = $('#more'); map.style.height = ''; more.innerHTML = ''; map.innerHTML = '';
  document.querySelectorAll('.sum,h2').forEach(e => e.remove());
  const ok = by('ok'), mb = by('maybe'), ct = by('cut'), mat = m => `자료 ${m + 1} ${D.mats[m]}`;
  $('#nav').innerHTML = VIEWS.map(([k, n]) => `<button data-go2="${k}" ${state.view === k && state.app == null ? 'aria-current="page"' : ''}>${n}</button>`).join('') + (state.app != null ? `<button data-go="-1" aria-label="앞 앱">‹</button><button data-go="1" aria-label="다음 앱">›</button>` : '');
  const say = (h1, sub) => { $('#h1').innerHTML = h1; $('#sub').innerHTML = sub; };
  if (state.app != null) {
    const a = A[state.app], got = D.mats.map((_, m) => cell[a.i][m]).filter(Boolean).length, not = D.mats.filter((_, m) => !cell[a.i][m] && !(a.cut || []).some(c => c.m === m));
    const nok = D.mats.filter((_, m) => cell[a.i][m] && !cell[a.i][m].ok), me = `앱 ${a.i + 1} ${a.n}`, dead = a.s !== last && !a.out.length;
    say((a.cut || []).length ? `${j(me, '은', '는')} ${j(D.mats[a.cut[0].m], '을', '를')} 받지 못하고 있습니다` : nok.length ? `${j(me, '은', '는')} ${j(nok[0], '을', '를')} 받는지 확인 전입니다` : dead ? `${j(me, '을', '를')} 받아 쓰는 앱이 아직 없습니다` : `${j(me, '은', '는')} 자료 ${got}가지를 받습니다`,
      a.does + (not.length ? ` 쓰지 않는 자료는 ${not.join(', ')}입니다.` : ''));
    const t = D.turn[a.s === last ? 2 : 1], ru = D.rules.map((r, i) => !r.to && r.app.includes(a.i) ? `${i + 1} ${r.n}` : 0).filter(Boolean), me2 = D.mems.map((x, i) => x.r.includes(a.i) ? `${i + 1} ${x.n}` : 0).filter(Boolean), mc = D.mems.findIndex(x => x.cut === a.i);
    more.innerHTML = `<dl><div><dt>언제, 누가</dt><dd>${t.t}, ${t.who.replace(/ /g, '&nbsp;')}</dd></div><div><dt>기준</dt><dd>${t.rule}</dd></div><div><dt>쓰는 규칙</dt><dd>${ru.join(', ') || '없음'}</dd></div><div><dt>꺼내 보는 기억</dt><dd>${mc >= 0 ? `<b>${mc + 1} ${j(D.mems[mc].n, '을', '를')} 못 봄</b>` : me2.join(', ') || '없음'}</dd></div></dl>`
      + ((a.cut || []).map(c => `<p><b>자료 ${c.m + 1} ${j(D.mats[c.m], '은', '는')} ${c.why}.</b> ${c.fix}.</p>`).join('') || (dead ? '<p><b>길이 여기서 멈춥니다.</b> 추천하는 앱이 결과를 받아야 쓸모가 생깁니다.</p>' : ''));
    const ks = ['via']; if (nok.length || a.out.some(x => !x.ok)) ks.push('maybe'); if ((a.cut || []).length || dead) ks.push('stop'); if ((a.cut || []).length) ks.push('fix');
    key(ks); if (mode === 'p') map.style.height = '10px'; flows(map, a, f);
  } else if (state.view === 'loop') {
    say('매일 판단하고, 매주 채점해 규칙을 고칩니다', '아침에 자료를 모아 추천을 내고, 장이 끝나면 맞았는지 채점합니다. 주말에는 점수가 나쁜 규칙을 뺍니다.');
    key(['stop', 'fix', 'maybe']);
    if (mode !== 'h') more.innerHTML = `<div class="holes">${holes()}</div>`;
    if (mode === 'p') more.innerHTML += `<p><b>장기기억</b> ${D.memRule.t}, ${D.memRule.who}. ${D.memRule.rule}.</p><p>${D.mems.map((x, i) => `${no(i + 1)}${x.n}`).join('<br>')}</p>`;
    loop(map, f);
  } else if (state.view === 'rule') {
    const live = D.rules.filter(r => !r.to), mc = D.mems.findIndex(x => x.cut != null);
    say(`규칙 ${NUM[D.rules.length]} 중 ${j(NUM[live.length], '이', '가')} 살아남았습니다`, mc >= 0 ? `<b>${A[D.mems[mc].cut].n}</b>(앱 ${D.mems[mc].cut + 1})는 기억 ${mc + 1}을 꺼내 보지 못합니다. ${D.turnCut[0].fix}.` : '기억은 필요한 앱에 모두 이어져 있습니다.');
    key(['maybe', 'stop']); ruleBook(map, f);
  } else {
    const l = state.line != null ? line[state.line] : null;
    if (!l) say(`오늘 추천에 닿은 자료는 ${NUM[N]} 중 ${NUM[ok.length]}입니다`, (mb.length ? `${J(mb.map(x => mat(x.m)).join(', '), mb[mb.length - 1].n, '은', '는')} 아직 확인하지 못했고, ` : '') + (ct.length ? `${ct.map(x => `<b>${mat(x.m)}</b>`).join(', ')}${jong(ct[ct.length - 1].n) ? '은' : '는'} 중간에 끊겼습니다.` : '끊긴 곳은 없습니다.'));
    else say(l.reach === 'cut' ? `${j(l.n, '은', '는')} ${A[l.end].n}에서 끊겼습니다` : l.reach === 'ok' ? `${j(l.n, '은', '는')} 앱 ${l.col.length}곳을 지나 추천에 닿습니다` : `${j(l.n, '이', '가')} 추천에 닿는지는 확인 전입니다`,
      l.cut ? `<b>앱 ${l.cut.app + 1} ${A[l.cut.app].n}</b>에 이어야 합니다. ${l.cut.fix}.` : `마지막으로 받는 앱은 ${finals.filter(x => cell[x][l.m]).map(x => A[x].n).join(', ')}입니다.`);
    key(['direct', 'via', 'none', 'q', 'maybe', 'stop', 'fix']);
    if (mode === 'p') {
      const s = document.createElement('section'); s.className = 'sum'; s.style.height = Math.max(330, Math.min(400, H - $('header').offsetHeight - 24)) + 'px'; map.before(s);
      routes(s, stageCols(), { flip: false, f: 15, on: state.line, plain: true });
      const h = document.createElement('h2'); h.textContent = `앱 ${A.length}개를 지나는 길`; map.before(h);
      map.style.height = 18 * 46 + 6.8 * 1.1 * 16 * K + 140 + 'px';
    }
    routes(map, appCols(), { flip: mode !== 'h', f, on: state.line });
  }
}
const hash = () => state.app != null ? 'a' + state.app : state.line != null ? 'l' + state.line : state.view;
addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
  if ('home' in d) state = { view: 'way', app: null, line: null };
  else if (d.go2) state = { view: d.go2, app: null, line: null };
  else if (d.app != null) state = { view: 'way', app: +d.app, line: null };
  else if (d.go) state = { view: 'way', app: (state.app + +d.go + A.length) % A.length, line: null };
  else if (d.line != null) state = { view: 'way', app: null, line: state.line === +d.line ? null : +d.line };
  else return;
  history.replaceState(null, '', '#' + hash()); render(); if (mode === 'p') scrollTo(0, 0);
});
const h = location.hash.slice(1), hm = h.match(/^([al])(\d+)$/); if (hm) { state.view = 'way'; state[hm[1] === 'a' ? 'app' : 'line'] = +hm[2]; } else if (VIEWS.some(v => v[0] === h)) state.view = h;
let tm; addEventListener('resize', () => { clearTimeout(tm); tm = setTimeout(render, 80); });
render();
// 글꼴이 늦게 오거나 기기가 글자를 키우면 다시 맞춘다
new ResizeObserver(() => { clearTimeout(tm); tm = setTimeout(render, 30); }).observe($('#probe'));
})();
