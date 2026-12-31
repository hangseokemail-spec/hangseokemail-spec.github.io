/* 금융 앱 노선도의 그림. 디자인팀 본보기(core/design/review/20261225-map)를 바탕으로 했다.
   내용은 여기에 없다. 잠긴 자료(out.json)를 app.js가 받아 window.MAP으로 넘긴 뒤 이 함수를 부른다. */
window.drawMap = () => {
const D = window.MAP, A = D.apps, N = D.mats.length, $ = s => document.querySelector(s);
const INK = '#17181c', YEL = '#ffc800', RAIL = '#c3c6cc';
const NUM = ['없음', '하나', '둘', '셋', '넷', '다섯', '여섯', '일곱', '여덟', '아홉', '열'];
const jong = w => { const c = w.charCodeAt(w.length - 1) - 44032; return c >= 0 && c < 11172 && c % 28 > 0; };
const j = (w, a, b) => w + (jong(w) ? a : b);

/* ── 관계 계산 ─────────────────────────────
   cell[앱][자료] = {via, ok, path:[거쳐 온 앱], bad: 확인 못 한 첫 마디} */
const cell = A.map(() => Array(N).fill(null));
A.forEach((a, i) => {
  const put = (m, v) => { const o = cell[i][m]; if (!o || v.ok > o.ok || (v.ok === o.ok && (!v.show && o.show || v.thin < o.thin || (v.thin === o.thin && v.path.length < o.path.length)))) cell[i][m] = v; };
  (a.in || []).forEach(([m, ok, show, thin]) => put(m, { show, via: 0, ok, thin: thin ? 1 : 0, at: thin ? 0 : -1, path: [], bad: ok ? -1 : 0 }));
  (a.from || []).forEach(([p, ms, ok, th]) => ms.forEach(m => {
    const s = cell[p][m]; if (!s) throw Error(`${a.n}: ${A[p].n}에 ${D.mats[m]}이 없습니다`);
    put(m, { via: 1, ok: s.ok && ok ? 1 : 0, thin: s.thin || th ? 1 : 0, at: s.thin ? s.at : th ? s.path.length : -1, path: [...s.path, p], bad: !s.ok ? s.bad : ok ? -1 : s.path.length + 1 });
  }));
  a.out = []; a.i = i;
});
A.forEach((a, i) => (a.from || []).forEach(([p, ms, ok]) => {
  let o = A[p].out.find(x => x.to === i); if (!o) A[p].out.push(o = { to: i, ok: 1, ms: [] }); o.ms.push(...ms); if (!ok) o.ok = 0;
}));
const last = D.stages.length - 1, finals = A.filter(a => a.s === last).map(a => a.i);
const line = D.mats.map((n, m) => {
  const has = finals.map(f => cell[f][m]).filter(Boolean), col = A.map((_, i) => i).filter(i => cell[i][m]);
  const reach = has.length ? (has.some(c => c.ok && !c.thin) ? 'ok' : has.some(c => c.ok) ? 'thin' : 'maybe') : 'cut';
  const full = col.filter(i => cell[i][m].ok && !cell[i][m].thin);
  const firm = col.filter(i => cell[i][m].ok);
  const cut = A.flatMap(a => (a.cut || []).filter(c => c.m === m).map(c => ({ ...c, app: a.i })))[0];
  return { n, m, reach, col, end: col[col.length - 1], firm: firm[firm.length - 1], full: full[full.length - 1], cut };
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
    half(a, b, r) { o.push(half(...(flip ? [b, a] : [a, b]), r)); },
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
const half = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r * .86}" fill="#fff" stroke="${INK}" stroke-width="${r * .24}"/><path d="M${x - r * .36} ${y}h${r * .72}M${x} ${y - r * .36}v${r * .72}" stroke="${INK}" stroke-width="${r * .2}" stroke-linecap="round"/>`;
const defs = `<defs><pattern id="hat" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#fff"/><rect width="2.6" height="7" fill="${INK}"/></pattern>
<pattern id="bar" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="${YEL}"/><rect width="5" height="10" fill="${INK}"/></pattern></defs>`;
const no = n => `<em>${n}</em>`, noM = n => `<em>자${n}</em>`;
const px = o => Object.entries(o).map(([k, v]) => `${k}:${typeof v === 'number' ? v.toFixed(1) + 'px' : v}`).join(';');

/* ── 전체 노선 ─────────────────────────────
   cols: [{n, s, at(m) → 칸, id, fix(m)}]. flip이면 위에서 아래로 흐른다. */
function routes(box, cols, { flip, f, on, plain }) {
  const W = box.clientWidth, H = box.clientHeight, L = flip ? H : W, C = flip ? W : H;
  const pn = pen(flip), g = [], html = [];
  const pad = plain ? 16 : flip ? 24 : 32;
  const longM = Math.max(...D.mats.map(s => s.length)) + (plain ? 0 : 1.5), longA = Math.max(...cols.map(c => (flip ? c.n : (c.v || c.n).replace(/ /g, '')).length));
  // 자료 이름 자리, 앱 이름 자리
  const la = flip ? (longM + .3) * f * 1.2 * K + 14 + f * .75 : pad + (longM + .5) * f * K * .97 + 14;
  const lb = flip ? pad + (longA + 1.7) * f * .93 * K + 16 : plain ? 0 : (f * 2.85 + longA * f * 1.24) * K + 22;
  const endA = flip ? Math.max(76, 74 * K) : plain ? (L < 360 ? 80 : 92) : Math.min(Math.max(190, W * .165), 380);
  const mg = plain ? (L < 360 ? 40 : 66) : flip ? Math.max(46, L * .07) : Math.max(84, W * .085);
  const a0 = la, a1 = L - endA - mg, sg = plain ? 0 : flip ? .35 : .55, st = Math.max(...cols.map(c => c.s));
  const pit = (a1 - a0) / (cols.length + sg * (st + 1));
  const ca = i => a0 + pit * (i + .5 + sg * (cols[i].s + .5));
  const rh = (C - lb - (flip ? pad : 6)) / N, cb = m => lb + rh * (m + .5);
  const t = Math.min(Math.max(rh * .17, 6), 15), r = Math.max(Math.min(pit * .36, rh * .3, 19), Math.min(8, pit * .45));
  const T = Math.min(rh * (flip ? .74 : .66), 74), bMid = flip ? C / 2 : lb + (C - lb) / 2, tb = m => bMid + (m - (N - 1) / 2) * T;
  const aE = L - endA, notch = plain ? 18 : flip ? 18 : 34;

  // 앱마다 옅은 세로줄과 누르는 자리
  if (!plain) cols.forEach((c, i) => {
    const a = ca(i), ms = D.mats.map((_, m) => m).filter(m => c.at(m) || c.fix(m)), z = cb(Math.max(...ms));
    const p = flip ? `M${lb - 6} ${a}H${z}` : `M${a} ${lb - 6}V${z}`;
    g.push(`<path d="${p}" stroke="#d9dbe0" stroke-width="1.5"/>`);
    const bx = flip ? { left: 0, top: a - pit / 2, width: W, height: pit } : { left: a - pit / 2, top: f * 1.25 * K + 2, width: pit, height: H - f * 1.25 * K - 2 };
    html.push(`<button class="col" data-app="${c.id}" aria-label="${c.n}" style="${px(bx)}"><span class="${flip ? '' : 'up'}" style="font-size:${f}px;${flip ? `left:${pad}px;top:50%;transform:translateY(-50%)` : `left:50%;bottom:${H - lb + 14}px;transform:translateX(-50%)`}">${flip ? no(A[c.id].no) + c.n : (c.v || c.n).replace(/ /g, '')}</span>${flip ? '' : `<span class="n" style="font-size:${f}px;left:0;right:0;top:${f * .3}px;text-align:center">${no(A[c.id].no)}</span>`}</button>`);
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
      const slim = l.reach === 'thin', k = l.reach === 'maybe' ? 'maybe' : null, am = k ? ca(firm) : slim ? ca(idx.filter(i => cols[i].at(l.m).ok && !cols[i].at(l.m).thin).pop()) + r : out;
      if (slim) o.band(am, out + 1, b, 3);
      if (k) o.band(am, out + 1, b, t, k);
      o.band(s0, am + (k ? 0 : 1), b, t); o.flare(out, aE + (slim ? notch : 0) + 1, b, tb(l.m), slim ? 3 : t, slim ? 5 : T - 2.5, k);
    }
    idx.forEach(i => { const c = cols[i].at(l.m), hf = cols[i].fix(l.m); hf ? o.half(ca(i), b, r) : o.node(ca(i), b, c.show ? r * .55 : r, c); });
    cols.forEach((c, i) => c.fix(l.m) && !c.at(l.m) && o.fix(ca(i), b, r));
    g.push(`<g class="${dim ? 'dim' : ''}">${o.o.join('')}</g>`);
    const bx = flip ? { left: b - rh / 2 + 1, top: 0, width: rh - 2, height: la - 8 - f * .75 } : { left: 0, top: b - rh * .45, width: la - 8, height: rh * .9, 'padding-left': pad };
    html.push(`<button class="lab ${flip ? 'up' : ''} ${dim ? 'dim' : ''}" data-line="${l.m}" style="${px(bx)};font-size:${flip ? f * .98 : f * 1.06}px;${flip ? 'justify-content:flex-end' : ''}">${plain ? '' : noM(l.m + 1)}${l.n}</button>`);
  });

  // 오늘의 추천. 닿지 못한 자료의 자리는 비어 있다
  const h0 = tb(0) - T / 2, h1 = tb(N - 1) + T / 2;
  const P = (a, b) => flip ? `${b} ${a}` : `${a} ${b}`;
  let d = `M${P(line[0].reach === 'thin' || line[0].reach === 'cut' ? aE + notch : aE, h0 + 1)}`;
  line.forEach(l => { const u = tb(l.m) - T / 2, w = u + T; if (l.reach === 'cut' || l.reach === 'thin') { d += `L${P(aE + notch, u)}L${P(aE + notch, w)}`; g.push(`<rect ${flip ? `x="${u + 3}" y="${aE + 1}" width="${T - 6}" height="${notch - 5}"` : `x="${aE + 1}" y="${u + 3}" width="${notch - 5}" height="${T - 6}"`} fill="${l.reach === 'thin' ? '#fff' : YEL}" stroke="${INK}" stroke-width="${l.reach === 'thin' ? 0 : 2}" stroke-dasharray="4 3"/>`); if (l.reach === 'thin') g.push(`<rect ${flip ? `x="${tb(l.m) - 2.5}" y="${aE}" width="5" height="${notch}"` : `x="${aE}" y="${tb(l.m) - 2.5}" width="${notch}" height="5"`} fill="${INK}"/>`); } else d += `L${P(aE, u)}L${P(aE, w)}`; });
  d += `L${P(['thin', 'cut'].includes(line[N - 1].reach) ? aE + notch : aE, h1 - 1)}L${P(L, h1 - 1)}L${P(L, h0 + 1)}Z`;
  g.push(`<path d="${d}" fill="${INK}"/>`);
  const eb = flip ? { left: h0 + 20, top: aE + notch, width: h1 - h0 - 40, height: endA - notch } : { left: aE + notch + (plain ? 10 : 16), top: h0, width: endA - notch - (plain ? 16 : 28), height: h1 - h0 };
  const big = plain ? 19 : flip ? 24 : Math.min(f * 2, (endA - notch - 28) / 3.1 / K);
  html.push(`<div class="end" style="${px({ ...eb, 'font-size': big })}">${flip ? '내 계좌' : '내 계좌'}</div>`);
  box.innerHTML = `<svg class="draw" role="img" aria-label="자료에서 판단까지 이어지는 길">${defs}${g.join('')}</svg>` + html.join('');
  box.prepend(...box.querySelectorAll('.col')); // 누르는 바탕은 길 아래에 깐다
}
// 휴대폰: 고른 자료의 길만 세로로
const stops = l => `<ol class="stops">${A.map(a => { const c = cell[a.i][l.m], x = (a.cut || []).some(c => c.m === l.m); if (!c && !x) return ''; const w = !c ? '이어야 함' : x ? '조금 들어옴, 더 이어야 함' : !c.ok ? '확인 못 함' : c.show ? '화면에만 보여 줌' : c.thin ? '요약이나 신호만' : c.via ? `${A[c.path[c.path.length - 1]].n}${jong(A[c.path[c.path.length - 1]].n) ? '을' : '를'} 거쳐 들어옴` : '바로 들어옴';
  return `<li class="${!c ? 'gone' : c.thin ? 'thin' : ''}"><svg width="34" height="34" viewBox="0 0 34 34">${!c ? fix(17, 17, 13) : x ? half(17, 17, 15) : node(17, 17, c.show ? 8 : 14, c)}</svg><button data-app="${a.i}"><b>${no(a.no)}${a.n}</b><small>${w}</small></button></li>`; }).join('')}</ol>`;
const appCols = () => A.map(a => ({ n: a.n, v: a.v, s: a.s, id: a.i, at: m => cell[a.i][m], fix: m => (a.cut || []).some(c => c.m === m) }));
const stageCols = () => D.stages.map((n, s) => ({ n, s, id: s, fix: () => false, at: m => { const c = A.filter(a => a.s === s).map(a => cell[a.i][m]).filter(Boolean); return c.length ? { via: c.some(x => !x.via) ? 0 : 1, ok: c.some(x => x.ok) ? 1 : 0, thin: c.every(x => x.thin) ? 1 : 0 } : null; } }));

/* ── 앱 하나 ───────────────────────────── */
function flows(box, a, f) {
  const phone = mode === 'p', W = box.clientWidth, g = [], html = [];
  const rows = D.mats.map((n, m) => ({ n, m, c: cell[a.i][m], x: (a.cut || []).find(c => c.m === m) })).filter(r => r.c || r.x)
    .sort((p, q) => rank(p) - rank(q));
  function rank(r) { return r.x ? 9 : (r.c.ok ? 0 : 5) + r.c.path.length; }
  const outs = a.end ? [{ end: 1, ok: 1 }] : a.out.length ? a.out : [{ none: 1 }];
  const pad = phone ? 16 : mode === 'v' ? 24 : 32;
  let H, inH, bx, bw, ox, oy, oh;
  const lw = pad + (phone ? 5.6 : 8) * f * K + 12;
  if (phone) {
    const rr = 76; inH = rows.length * rr + 24; oh = outs.length * 60; H = inH + 44 + oh; box.style.height = H + 'px';
    bw = 64; bx = W - bw; ox = 0;
  } else { H = box.clientHeight; inH = H - f * .9; bw = Math.max(W * .14, ((mode === 'v' ? Math.max(...a.n.split(' ').map(s => s.length)) : a.n.length) * f * 1.75) * K + 72); bx = Math.min(W * (mode === 'v' ? .56 : .6), W - bw - W * .07 - 9 * f * K - 44); }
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
    if (!R.c && R.x.at == null) { const e = line[R.m].end; path = [...cell[e][R.m].path, e].filter(k => k < a.i); }
    html.push(`<button class="lab" data-line="${R.m}" style="${px({ left: 0, top: y - rh * .4, width: lw - 8, height: rh * .8, 'padding-left': pad, 'font-size': f * 1.06 })}">${phone ? '' : noM(R.m + 1)}${R.n}</button>`);
    const slot = (a1 - a0) / (path.length + (reach ? 0 : 1.25) || 1), sx = k => a0 + slot * (k + .5);
    if (reach) {
      const bad = R.c.ok ? -1 : R.c.bad, slim = R.c.thin && bad < 0, ax = slim ? (R.c.at > 0 || path.length ? sx(Math.min(R.c.at, path.length - 1)) : a0) : bad < 0 ? a1 : bad === 0 ? a0 : sx(bad - 1);
      if (slim) o.band(ax, a1 + 1, y, 3);
      if (bad >= 0) o.band(ax, a1 + 1, y, t, 'maybe');
      o.band(a0 - 4, ax + 1, y, t); o.flare(a1, bx + 1, y, ty(i), slim ? 3 : t, slim ? 6 : T - 2.5, bad >= 0 ? 'maybe' : null);
    } else {
      const s = path.length ? sx(path.length - 1) + slot * (mode === 'h' ? .62 : .78) : a0 + (a1 - a0) * .4; o.band(a0 - 4, s, y, t); o.dots(s + 16, a1, y); o.flare(a1, bx, y, ty(i), 0, 0, 'gone'); o.stop(s, y, Math.min(rh * .5, 38));
      if (mode === 'h' && rh > f * 3.6 * K) html.push(`<div class="fixt" style="${px({ left: s - 6, top: y + Math.min(rh * .25, 19) + 5, 'font-size': f * .9 })}">여기서 끊겼습니다</div>`);
      o.fix(bx + notch * .5, ty(i), Math.min(T * .3, notch * .42));
    }
    path.forEach((p, k) => {
      const bad = c && !c.ok && c.bad <= k;
      o.node(sx(k), y, r, { via: 1, ok: 1 });
      html.push(`<button class="stn" data-app="${p}" style="${px({ left: sx(k), top: y + r + 3, 'font-size': mode === 'h' ? f * .93 : Math.max(12.5, Math.min(f * .93, slot * .94 / 3 / K)), padding: '2px 0 5px' })}">${mode !== 'h' ? '' : no(A[p].no)}${mode !== 'h' && path.length > 1 ? A[p].n.replace(' ', '<br>') : A[p].n}</button>`);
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
    const nm = q0.end ? '내 계좌' : A[q0.to].n, sm = q0.end ? '' : [...new Set(q0.ms)].map(m => D.mats[m]), tx = oe + t * 1.7 + 10;
    const fit = Math.floor((W - tx - 12) / (f * .84 * K)), two = sm.length ? pack(sm, fit) : '';
    html.push(`<button class="out" ${q0.end ? 'data-home' : `data-app="${q0.to}"`} style="${px({ left: tx, top: y, 'font-size': f * 1.06, padding: '4px 4px' })};transform:translateY(-50%)"><b>${q0.end ? '' : no(A[q0.to].no)}${nm}</b>${two ? `<small style="font-size:${f * .86}px">${two}</small>` : ''}</button>`);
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
    none: [s(34, B), '지나감(쓰지 않음)'], thin: [s(34, `<path d="M0 12H34" stroke="${INK}" stroke-width="3"/>`), '요약이나 신호만 전해짐'], maybe: [s(34, `<rect x="1" y="7" width="32" height="10" fill="url(#hat)" stroke="${INK}" stroke-width="2"/>`), '아직 확인 못 함'],
    q: [s(24, node(12, 12, 11, { via: 1, ok: 0 })), '확인 못 한 연결'],
    stop: [s(34, `<path d="M0 12H14" stroke="${INK}" stroke-width="8"/><rect x="14" y="1.5" width="12" height="21" rx="2" fill="url(#bar)" stroke="${INK}" stroke-width="2"/>`), '끊긴 곳'], fix: [s(24, fix(12, 12, 10)), '이어야 할 곳'], half: [s(24, half(12, 12, 11)), '조금 들어옴, 더 이어야 함'], show: [s(34, B + node(17, 12, 6, { via: 0, ok: 1 })), '화면에만 보여 줌']
  };
  $('#key').innerHTML = kinds.map(k => `<span>${all[k][0]}${all[k][1]}</span>`).join('');
};
const names = ls => ls.map((l, i) => i === ls.length - 1 ? `<b>${l.n}</b>` : i === ls.length - 2 ? `<b>${l.n}</b>${jong(l.n) ? '과' : '와'} ` : `<b>${l.n}</b>, `).join('');
const J = (s, w, a, b) => s + (jong(w) ? a : b);


// 막힌 곳 목록. 번호를 그대로 부르면 어디인지 안다
const holes = (n = innerHeight < 800 || $('#warn').offsetHeight > 40 ? 3 : 5) => `<h3>끊긴 곳 ${D.holes.length}</h3>` + D.holes.slice(0, n).map(h => `<button data-go2="hole"><b>끊${h.no} ${h.s}</b><span>${h.t}</span></button>`).join('') + (D.holes.length > n ? `<button data-go2="hole"><b>${D.holes.length - n}곳 더 보기</b></button>` : '');
/* ── 한 바퀴 ─────────────────────────────
   위쪽 길은 매일, 아래쪽 길은 매주. 자료 가닥이 모여 판단이 되고, 규칙 가닥이 걸러져 다시 분석으로 들어간다. */
const GA = '가나다라마바사';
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
  const mats = line.map(l => l.reach === 'cut' ? { stop: .62, cut: 1 } : {}), rs = Array.from({ length: D.test.first }, (_, i) => (i * 5 + 2) % D.test.first < D.test.pass ? {} : { stop: .5 + (i % 3) * .16 }), live = D.test.pass;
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
    const fl = R * .3; if (D.test.live) g.push(`<path d="M${xj - fl} ${y1 + R / 2 - 1}Q${xj} ${y1 + R / 2} ${xj} ${y1 + R / 2 + fl}H${xj + 2}V${y1 + R / 2 - 1}Z" fill="${INK}"/>`);
    // 돌아오는 길
    g.push(`<path d="M${xr - c} ${y1}Q${xr} ${y1} ${xr} ${y1 + c}V${y2 - c}Q${xr} ${y2} ${xr - c} ${y2}H${X[4] - rr * .6 - 1}" fill="none" stroke="${INK}" stroke-width="${R}"/>`);
    strands(o, X[4] - rr * .6, X[5], y2, R, rs, R * .7, 0);
    const alive = rs.map((k, i) => k.stop == null ? i : -1).filter(i => i >= 0), T9 = R / rs.length, TL = R / live;
    alive.forEach((i, k) => { const ya = y2 + (i - (rs.length - 1) / 2) * T9, yb = y2 + (k - (live - 1) / 2) * TL, xm = X[5] - R * .7, t = T9 * .52; o.flare(X[5] + 1, xm, ya, yb, t, t * 1.2); o.band(X[6] + R * .7, xm + 1, yb, t * 1.2); o.flare(X[6] + R * .7 + 1, X[6], yb, yb, t * 1.2, TL + .6); });
    const back = D.test.live > 0;   // 바뀐 로직이 없으면 빈 길
    if (back) g.push(`<path d="M${X[6] + 1} ${y2}H${xj + R / 2 + c}Q${xj + R / 2} ${y2} ${xj + R / 2} ${y2 - c}V${y1}" fill="none" stroke="${INK}" stroke-width="${R}"/>`);
    else { const d = `M${X[6] + rr} ${y2}H${xj + R / 2 + c}Q${xj + R / 2} ${y2} ${xj + R / 2} ${y2 - c}V${y1 + R / 2 + 6}`; g.push(`<path d="${d}" fill="none" stroke="${INK}" stroke-width="${R - 1}"/><path d="${d}" fill="none" stroke="#fff" stroke-width="${R - 7}"/>`); html.push(`<div class="tag" style="${px({ left: xj, width: R, 'text-align': 'center', top: (y1 + y2) / 2 + R * .28, 'font-size': f })}">아직<br><b>0개</b></div>`); }
    const chev = (x, y, dir, col = '#fff') => { const [a, b] = { r: [1, 0], l: [-1, 0], d: [0, 1], u: [0, -1] }[dir], s = R * .15; g.push(`<path d="M${x - a * s - b * s * 1.5} ${y - b * s - a * s * 1.5}L${x + a * s} ${y + b * s}L${x - a * s + b * s * 1.5} ${y - b * s + a * s * 1.5}" fill="none" stroke="${col}" stroke-width="${R * .07}" stroke-linecap="round" stroke-linejoin="round"/>`); };
    // 장기기억
    const cy1 = y1 + R / 2, cy2 = y2 - R / 2, gap = cy2 - cy1, ml = X[1] + 58, mr = X[3] - 50, n = D.mems.length, sel = f * 1.7 * K, hh = Math.min((gap - sel - 64) / n, f * 2.1 * K), my = cy1 + 30 + (gap - sel - 64 - hh * n) / 2;
    const mt = my, mb = my + hh * n, mw = mr - ml, tw = Math.min(mw * .46, f * 13 * K);
    g.push(`<path d="M${ml + tw + 1} ${mt + 1}H${mr - 1}V${mb - 1}H${ml + tw + 1}Z" fill="#fff" stroke="${INK}" stroke-width="3"/>`);
    D.mems.forEach((x, i) => { const y = mt + hh * i; if (i) g.push(`<path d="M${ml + tw} ${y}H${mr}" stroke="${INK}" stroke-width="1.5"/>`); html.push(`<button class="mem" data-go2="rule" style="${px({ left: ml + tw + 2, top: y + 2, width: mw - tw - 4, height: hh - 4, 'font-size': f, padding: '0 10px' })}">${x.n}${x.v != null ? `<i class="mv">${x.v}</i>` : ''}</button>`); });
    html.push(`<button class="info" data-go2="rule" style="${px({ left: ml, top: mt, width: tw - 12, 'font-size': f })};min-height:${mb - mt}px;justify-content:center"><b style="font-size:${f * 1.5}px">장기기억</b><span>${D.memRule.t}, ${D.memRule.who}</span>${hh * n > f * 6.6 * K ? `<span>${D.memRule.rule}</span>` : ''}</button>`);
    const ends = { 1: ml + tw * .0 - 24, 2: ml + tw + (mw - tw) * .22, 3: X[3], 5: ml + tw + (mw - tw) * .22 };
    S.forEach((s, i) => { if (!s.mem) return; const k = memKind(s.mem), up = i < 4;
      if (k.dir === 'w') { const y = (mt + mb) / 2; g.push(pipe(`M${X[i]} ${cy1 - 2}V${y - 14}Q${X[i]} ${y} ${X[i] - 14} ${y}H${mr + 14}`)); g.push(tip(mr + 13, y, 'l')); html.push(`<div class="tag" style="${px({ left: X[i] + 12, top: cy1 + 8, 'font-size': f * .94 })}">적음</div>`); return; }
      if (i === 1) { const y = (mt + mb) / 2, x = X[1]; g.push(pipe(`M${ml - 14} ${y}H${x + 14}Q${x} ${y} ${x} ${y - 14}V${cy1 + 15}`, k.ask ? 'maybe' : 0)); g.push(tip(x, cy1 + 14, 'u')); html.push(`<div class="tag" style="${px({ left: x + 16, top: cy1 + 8, 'font-size': f * .94 })}">${S[i].tag || '꺼내 봄'}</div>`); return; }
      const x = X[i], a = up ? mt - 1 : mb + 1, b = up ? cy1 : cy2, dir = up ? 'u' : 'd', sg = up ? -1 : 1;
      if (k.bad) { const st = a + sg * Math.min(12, Math.abs(b - a) * .4); g.push(pipe(`M${x} ${a}V${st}`)); g.push(pipe(`M${x} ${st + sg * 14}V${b}`, 'gone')); const q0 = pen(true); q0.stop(st, x, 34); g.push(q0.o[0]); g.push(fix(x + 32, b - sg * 14, 11)); html.push(`<div class="tag" style="${px({ left: x + 50, top: b - sg * 14 - f * .66 * K, 'font-size': f * .94 })}">꺼내 보지 않음</div>`); }
      else { g.push(pipe(`M${x} ${a}V${b - sg * 15}`, k.ask ? 'maybe' : 0)); g.push(tip(x, b - sg * 14, dir)); }
    });
    html.push(`<div class="tag" style="${px({ left: X[5] + 26, top: cy2 - f * 1.55 * K, 'font-size': f })}"><b>자연선택</b> 새 기준 ${D.test.all}개, 1차 ${D.test.first}개, 마지막 ${live}개</div>`);
    // 번호와 글
    S.forEach((s, i) => { const y = i < 4 ? y1 : y2, w = Math.min(i === 3 || i === 4 ? W - X[i] + rr - 14 : W * .222, f * 14.5 * K); g.push(''); html.push(num(X[i], y, rr, GA[i]));
      const left = i === 0 ? 32 * Math.min(1, W / 1376) : X[i] - rr; html.push(info(s, i, f, w, `left:${left}px;${i < 4 ? `bottom:${H - y1 + R * .5 + 8}px` : `top:${y2 + R / 2 + 8}px`}`)); });
    html.push(`<div class="holes" style="${px({ left: 32 * Math.min(1, W / 1376), top: yf + R * .7 + 22, width: xj - 32 * Math.min(1, W / 1376) - 14, 'font-size': f * .96 })}">${holes()}</div>`);
    chev((X[1] + X[2]) / 2, y1, 'r'); chev((X[2] + X[3]) / 2, y1, 'r'); chev(xr, (y1 + y2) / 2, 'd'); chev(xj + R / 2, (y1 + y2) / 2, 'u', back ? '#fff' : INK);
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
    g.push(`<path d="M${x1} ${yb - 3}V${yb}Q${x1} ${yb + c} ${(x1 + xb) / 2} ${yb + c}T${xb} ${yb}V${y2 + c * .9}Q${xb} ${y2 + 4} ${x1 - R * .6} ${y2 + 4}" fill="none" stroke="#fff" stroke-width="${rb + 5}"/><path d="M${x1} ${yb - 3}V${yb}Q${x1} ${yb + c} ${(x1 + xb) / 2} ${yb + c}T${xb} ${yb}V${y2 + c * .9}Q${xb} ${y2 + 4} ${x1 - R * .4} ${y2 + 4}" fill="none" stroke="${INK}" stroke-width="${rb}"/>${D.test.live ? '' : `<path d="M${x1} ${yb + rr * .4}Q${x1} ${yb + c} ${(x1 + xb) / 2} ${yb + c}T${xb} ${yb}V${y2 + c * .9}Q${xb} ${y2 + 4} ${x1 - R * .55} ${y2 + 4}" fill="none" stroke="#fff" stroke-width="${rb - 6}"/>`}`);
    const s0 = rb * .22, ym = (Y[3] + Y[4]) / 2; g.push(`<path d="M${xb - s0 * 1.3} ${ym + s0}L${xb} ${ym - s0}L${xb + s0 * 1.3} ${ym + s0}" fill="none" stroke="${D.test.live ? '#fff' : INK}" stroke-width="${rb * .12}" stroke-linecap="round" stroke-linejoin="round"/>`);
    S.forEach((s, i) => { g.push(disc(x1, Y[i], rr)); html.push(num(x1, Y[i], rr, GA[i])); html.push(info(s, i, f, phone ? W - tx - 12 : W * .31, `left:${tx}px;top:${Y[i]}px;transform:translateY(-50%)`));
      if (phone && W > 350 && s.mem) { const k = memKind(s.mem); html.push(`<div class="tag" style="${px({ right: 14, top: Y[i] - f * 2.1 * K, 'font-size': 14 })}">${k.bad ? '<b>기억 안 봄</b>' : k.dir === 'w' ? '기억에 적음' : k.ask ? '기억 확인 전' : '기억 꺼내 봄'}</div>`); } });
    if (!phone) {
      const mx = W * .7, mr = W - 24, mt = Y[1] + f * 7.2 * K, hh = Math.max(44, f * 2.5 * K), n = D.mems.length, mb = mt + hh * n;
      html.push(`<button class="info" data-go2="rule" style="${px({ left: mx, top: Y[1] + f * 2.1 * K, width: mr - mx, 'font-size': f })}"><b style="font-size:${f * 1.5}px">장기기억</b><span>${D.memRule.t}, ${D.memRule.who}</span></button>`);
      g.push(`<path d="M${mx} ${mt}H${mr}V${mb}H${mx}Z" fill="#fff" stroke="${INK}" stroke-width="5"/>`);
      D.mems.forEach((x, i) => { const y = mt + hh * i; if (i) g.push(`<path d="M${mx + 14} ${y}H${mr - 14}" stroke="${RAIL}" stroke-width="1.5"/>`); html.push(`<button class="mem" data-go2="rule" style="${px({ left: mx + 2, top: y + 2, width: mr - mx - 4, height: hh - 4, 'font-size': f, padding: '0 8px' })}">${x.n}${x.v != null ? `<i class="mv">${x.v}</i>` : ''}</button>`); });
      const xe = tx + W * .315, mid = (i) => Math.min(Math.max(Y[i], mt + 18), mb - 18);
      const ins = [1, 2, 3, 5].filter(i => S[i].mem), sl = ins.map((_, k) => mt + (mb - mt) * (k + 1) / (ins.length + 1)), xv = ins.map((_, k) => mx - 22 - (k === 0 || k === ins.length - 1 ? 0 : 0));
      ins.forEach((i, k) => { const q0 = memKind(S[i].mem), y = Y[i], ye = sl[k], up = ins.filter((_, z) => Y[ins[z]] < sl[z] - 2), xm = mx - 26 - 18 * Math.max(0, up.indexOf(i)); const d = Math.abs(y - ye) < 2 ? `M${mx} ${ye}H${xe}` : `M${mx} ${ye}H${xm}V${y}H${xe + 8}`;
        if (q0.bad) { g.push(pipe(`M${mx} ${ye}H${mx - 12}`)); g.push(pipe(`M${mx - 32} ${ye}H${xm}V${y}H${xe}`, 'gone')); const p0 = pen(false); p0.stop(mx - 18, ye, 34); g.push(p0.o[0]); g.push(fix(xe - 6, y, 11)); }
        else if (q0.dir === 'w') { g.push(pipe(`M${xe - 14} ${y}H${xm}V${ye}H${mx - 14}`)); g.push(tip(mx - 13, ye, 'r')); }
        else { g.push(pipe(d, q0.ask ? 'maybe' : 0)); g.push(tip(xe + 6, y, 'l')); } });
      html.push(`<div class="tag" style="${px({ left: mx, top: Y[5] + f * 1.4 * K, 'font-size': f })}"><b>자연선택</b><br>새 기준 ${D.test.all}개, 1차 ${D.test.first}개,<br>마지막 ${live}개</div>`);
    }
  }
  box.innerHTML = `<svg class="draw" role="img" aria-label="자료에서 추천까지 갔다가 채점과 규칙 고침을 거쳐 돌아오는 한 바퀴">${defs}${g.join('')}</svg>` + html.join('');
}


/* ── 글로 짜는 화면들 ── */
const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const X = D.x, nn = X.byId, tagApp = id => { const n = nn[id]; return !n ? esc(id) : n.kind === 'app' ? `<button class="tb" data-app="${n.idx}">${no(n.no)}${esc(n.short)}</button>` : `<span class="tb0">${esc(n.name)}</span>`; };
const md = d => d ? `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일` : '';
const ckc = { ok: '확인함', weak: '약함', none: '확인 없음' };

function lifeView(box) {
  const L = X.life, max = L.flow[0].v;
  const row = (s, i) => `<li class="${s.st}"><b class="lv">${s.v.toLocaleString()}<i>${s.u}</i></b><div class="lb"><i style="width:${Math.max(s.v / max * 100, s.v ? 1.2 : 0)}%"></i></div><div class="ln"><b>${esc(s.n)}</b><small>${esc(s.s)}</small></div><div class="lw"><b>${esc(s.who)}</b><small>${s.cut ? '뺀 것: ' + esc(s.cut) : ''}</small></div><div class="lc"><em class="${s.st}">${ckc[s.st]}</em><span>${esc(s.ck)}</span></div></li>`;
  const kind = k => `<tr><th>${X.matIds.map((m, i) => m === k.id ? noM(i + 1) : '').join('')}<br>${esc(nn[k.id].name)}</th><td>${esc(k.made)}<small>${esc(k.time)}</small></td><td>${esc(k.work)}<small>${esc(k.by)}</small></td><td><ul>${k.check.map(c => `<li><em class="${c[1]}">${ckc[c[1]]}</em>${esc(c[0])}</li>`).join('')}</ul></td><td><ul class="us">${k.use.map(u => `<li>${tagApp(u[0])}<span>${esc(u[1])}</span></li>`).join('')}</ul></td></tr>`;
  const ex = `<h2 class="ext">${esc(L.ex.title)}</h2><ol class="trace">${L.ex.steps.map((s, i) => `<li class="${i === L.ex.steps.length - 1 ? 'halt' : ''}"><b>${esc(s[0])}</b><p>${esc(s[1])}</p></li>`).join('')}</ol><div class="pair"><section><h3>들어온 글</h3><small>${esc(L.ex.raw.who)}</small><p>${esc(L.ex.raw.t)}</p></section><section><h3>정리한 카드</h3><p>${esc(L.ex.card.t)}</p><dl>${L.ex.card.f.map(f => `<div><dt>${esc(f[0])}</dt><dd>${esc(f[1])}</dd></div>`).join('')}</dl></section></div><p class="find"><b>따라가다 찾은 문제</b> ${esc(L.ex.find)}. <br><b>고치는 법</b> ${esc(L.ex.fix)}.</p>`;
  const one = L.kinds[state.pick || 0], few = mode !== 'h' || innerHeight < 860 || K > 1.05;
  const all = few ? `<div class="seg sub">${L.kinds.map((k, i) => `<button data-pick="${i}" ${i === (state.pick || 0) ? 'aria-current="true"' : ''}>${esc(nn[k.id].name)}</button>`).join('')}</div><div class="one4"><section><h3>어디서 만들어지나</h3><p>${esc(one.made)}</p><small>${esc(one.time)}</small></section><section><h3>어떻게 가공되나</h3><p>${esc(one.work)}</p><small>${esc(one.by)}</small></section><section><h3>어떻게 확인하나</h3><ul>${one.check.map(c => `<li><em class="${c[1]}">${ckc[c[1]]}</em>${esc(c[0])}</li>`).join('')}</ul></section><section><h3>어디에 쓰이나</h3><ul>${one.use.map(u => `<li>${tagApp(u[0])}<span>${esc(u[1])}</span></li>`).join('')}</ul></section></div>` : `<div class="fill"><table class="kinds"><thead><tr><th>자료</th><th>어디서 만들어지나</th><th>어떻게 가공되나</th><th>어떻게 확인하나</th><th>어디에 쓰이나</th></tr></thead><tbody>${L.kinds.map(kind).join('')}</tbody></table></div>`;
  box.innerHTML = `<div class="life"><div class="seg">${['글 하나의 하루', '실제 글 따라가기', '자료마다의 길'].map((t, i) => `<button data-seg="${i}" ${i === state.seg ? 'aria-current="true"' : ''}>${esc(t)}</button>`).join('')}</div>${[`<ol class="flow">${L.flow.map(row).join('')}</ol>`, ex, all][state.seg] || all}</div>`;
}
function appsView(box) {
  const mx = Math.max(...A.map(a => a.all.length), 1), L = [...A].sort((a, b) => !!b.end - !!a.end || b.all.length - a.all.length || a.no - b.no);
  box.innerHTML = `<table class="apps"><thead><tr><th>앱</th><th>맡은 물음</th><th>지금 답</th><th>멈추면 함께 흔들리는 앱</th><th>계좌 추천에</th></tr></thead><tbody>${L.map(a => `<tr data-app="${a.i}" tabindex="0"><th>${no(a.no)}${esc(a.full)}${bad(a.id)}</th><td>${esc(a.does)}</td><td><b>${esc(a.now?.a || '')}</b><small>${md(a.now?.d)}</small></td><td>${a.end ? '모든 앱이 향하는 곳' : `<i class="wb" style="width:${a.all.length / mx * 60}%"></i><b>${a.all.length}</b>`}</td><td>${a.end ? '' : a.goal ? '닿음' : X.edges.some(e => e.f === 'acct' && e.t === a.id) ? '추천을 받아 보냄' : D.holes.some(h => h.f === a.id) ? '<em class="none">이어야 함</em>' : '보여 주기만'}</td></tr>`).join('')}</tbody></table>`;
}
const seg = T => `<div class="seg">${T.map((t, k) => `<button data-seg="${k}" ${k === state.seg ? 'aria-current="true"' : ''}>${esc(t)}</button>`).join('')}</div>`;
function seatView(box) {
  const shut = /꺼짐/.test(nn.acct.now?.a || ''), S0 = X.sig, M = X.move;
  const seats = () => `<table class="seats"><thead><tr><th>언제</th><th>판단하는 앱</th><th>누가 정하나</th><th>기준</th><th>어디로 전해지나</th></tr></thead><tbody>${X.seats.map(s => { const ai = /→|클로드|오퍼스|아스트라|AI/.test(s[3]), n = nn[s[0]]; return `<tr data-app="${n.idx}" tabindex="0"><td><i class="dot ${ai ? 'ai' : ''}"></i>${esc(s[1])}${s[0] === 'acct' && shut ? '<small>저절로 열기는 꺼짐</small>' : ''}</td><th>${no(n.no)}${esc(n.short)}</th><td>${esc(s[3])}</td><td>${esc(s[4])}</td><td>${esc(s[5])}</td></tr>`; }).join('')}</tbody></table>`;
  const lane = (t, k, L) => `<section class="${k}"><h3>${t}</h3><ul>${L.map(x => `<li${x.st === 'off' ? ' class="off"' : ''}><div><b>${esc(x.t)}</b><small>${esc(x.w)}</small></div><span>${x.s ? tagApp(x.s) : ''}</span><i></i></li>`).join('')}</ul></section>`;
  const sig = () => `<div class="sig"><div class="lanes">${lane('바로 회의를 여는 신호', 'now', S0.now)}${lane('토요일 정기 회의로 모으는 신호', 'week', S0.week)}${lane('아직 신호가 되지 못하는 것', 'none', S0.none)}</div><button class="room ${shut ? 'shut' : ''}" data-go2="app:acct"><b>계좌 회의</b>${shut ? '<em class="none">저절로 열기 꺼짐</em><span>신호가 와도 줄만 서고, 사람이 엽니다. 그동안 그 계좌의 매수 안내는 멈춥니다.</span>' : '<span>신호가 오면 저절로 열립니다.</span>'}<span>페이블, 아스트라, 네온이 따로 의견을 내고, 뮤즈·피클·그록의 의견까지 들은 뒤 페이블이 정합니다. 아스트라가 다시 봅니다.</span></button></div>`;
  const split = () => `<table class="split"><thead><tr><th>앱</th><th><i class="dot"></i>코드가 하는 일</th><th><i class="dot ai"></i>AI가 판단하는 일</th></tr></thead><tbody>${[...A].sort((a, b) => a.no - b.no).map(a => { const p = nn[a.id].split || ['', '']; return `<tr data-app="${a.i}" tabindex="0"><th>${no(a.no)}${esc(a.n)}</th><td>${esc(p[0])}</td><td>${/^없음/.test(p[1]) ? `<span class="nil">${esc(p[1])}</span>` : esc(p[1])}</td></tr>`; }).join('')}</tbody></table>`;
  const mv = (t, k, L) => `<section><h3>${t}</h3><ol>${L.map((x, i) => `<li><i class="hz">${k}${i + 1}</i><div>${x[4] ? `<small>${esc(x[4])}</small>` : ''}${tagApp(x[0])}<b>${esc(x[1])}</b><p>${esc(x[2])}</p><p class="fx">${esc(x[3])}</p></div></li>`).join('')}</ol></section>`;
  const move = () => `<div class="mv2">${mv('코드로 바꾸면 더 빠르고 정확한 곳', '코', M.code)}${mv('코드에만 맡겨 판단이 빠진 곳', '판', M.ai)}</div>`;
  box.innerHTML = `<div class="life">${seg(['누가 언제 정하나', '회의를 여는 신호', '코드와 AI의 몫', '몫을 바꿀 곳'])}<div class="fill">${([seats, sig, split, move][state.seg] || seats)()}</div></div>`;
}
const md2 = d => { const t = d.slice(0, 10).split('-').map(Number); return `${t[0] === +X.built.slice(0, 4) ? '' : t[0] + '년 '}${t[1]}월 ${t[2]}일`; };
function planView(box) { // 앱마다 새 기준을 찾고, 시험하고, 바꾸는 계획
  const P = X.plan, L = [...A].filter(a => P.apps[a.id]).sort((a, b) => a.no - b.no), a = L[state.pick || 0] || L[0], v = P.apps[a.id], C = v.cands || [], nx = (v.next || []).filter(n => !C.some(c => n.what.startsWith(c.name))); // 후보마다의 날짜는 후보 칸에 있다
  const gauge = c => c.need ? c.need <= 12 ? `<i class="sq" role="img" aria-label="${c.need}번 중 ${c.done || 0}번">${Array.from({ length: c.need }, (_, i) => `<u${i < (c.done || 0) ? ' class="on"' : ''}></u>`).join('')}</i>` : `<i class="br" role="img" aria-label="${c.need}건 중 ${c.done || 0}건"><u style="width:${Math.min(100, (c.done || 0) / c.need * 100)}%"></u></i>` : '';
  const cd = c => `<li${c.late ? ' class="late"' : ''}><b>${esc(c.name)}</b>${gauge(c)}<small>${[/겨루는 중$/.test(c.state) ? '' : c.state, c.need ? `${c.done || 0}/${c.need}` : '', c.say || '', c.next ? `${md2(c.next)}${c.what ? ' ' + c.what : ''}` : c.what || ''].filter(Boolean).map(esc).join(' · ')}</small></li>`;
  const st = [['찾기', v.find_at, v.find_by, v.find], ['과거로 시험', v.test_at, v.test_by, v.test], ['실제로 기록', '매일', '서버', v.live], ['바꾸기', v.first ? `빠르면 ${md2(v.first)}` : '', v.ask ? '석스님께 여쭌 뒤' : v.swap_by, v.swap], ['내리기와 되돌리기', '', '', [v.drop, v.back].filter(Boolean).join('. ')]].filter(s => s[3]);
  box.innerHTML = `<div class="life">${seg(['앱마다 새 기준 찾기', '다섯 단계와 장기기억'])}<div class="pv"><nav class="pl" aria-label="앱">${L.map((x, i) => { const n = (P.apps[x.id].cands || []).length; return `<button data-pick="${i}" ${x === a ? 'aria-current="true"' : ''}>${no(x.no)}<span>${esc(x.n)}</span><small>${n || ''}</small></button>`; }).join('')}</nav>
  <section class="pd"><h3>${esc(a.full)}${v.judge ? `<small>${esc(v.judge)}</small>` : ''}</h3><ol class="ps">${st.map(s => `<li><h4>${esc(s[0])}</h4>${s[1] ? `<b>${esc(s[1])}</b>` : ''}${s[2] ? `<small>${esc(s[2])}</small>` : ''}<p>${esc(s[3])}.</p></li>`).join('')}</ol>
  ${C.length ? `<h4 class="pg">겨루거나 시험하는 후보 <i>${C.length}</i></h4><ul class="pc${C.length > 9 ? ' many' : ''}">${C.map(cd).join('')}</ul>` : `<p class="cap">지금 겨루는 후보가 없습니다.</p>`}
  ${v.waiting?.length ? `<p class="pw"><b>과거 시험을 기다리는 기준</b> ${v.waiting.map(esc).join(', ')}</p>` : ''}
  ${nx.length ? `<ol class="pn">${nx.slice(0, 5).map(n => `<li><b>${esc(md2(n.d))}</b><span>${esc(n.what)}</span></li>`).join('')}</ol>` : ''}</section></div></div>`;
  const pl = box.querySelector('.pl'), on = pl?.querySelector('[aria-current],[aria-pressed="true"],[aria-selected="true"],.on'); // 휴대폰에서는 앱 줄이 옆으로 넘어가, 고른 앱이 보이게 맞춘다
  if (on) pl.scrollLeft = on.offsetLeft - pl.offsetLeft - 16;
}
function ruleView(box) {
  if (X.plan && !state.seg) return planView(box);
  const E = [...X.evo].sort((a, b) => a.first < b.first ? -1 : 1), day = 864e5, now = +new Date(X.built.slice(0, 10)), t0 = now - Math.max(...E.map(e => e.logged || 0)) * day, t1 = +new Date('2028-05-31'), p = d => (d - t0) / (t1 - t0) * 100;
  const mk = { '답': '답을 바꿈', '참고': '글에만', '끊김': '끊김', '없음': '안 씀' }, M = X.mem, val = { ...D.test, graded: E.reduce((a, e) => a + (e.graded || 0), 0) };
  box.innerHTML = `<div class="life">${X.plan ? seg(['앱마다 새 기준 찾기', '다섯 단계와 장기기억']) : ''}<ol class="steps">${X.steps.map((s, i) => `<li class="${val[s[4]] ? '' : 'zero'}"><h3>${esc(s[0])}</h3><b class="big">${val[s[4]]}<small>${esc(s[5])}</small></b><p><b>${esc(s[1])}</b></p><p>${esc(s[2])}</p><p>${esc(s[3])}</p></li>`).join('')}</ol>
  <p class="cap">판단 기준과 자산관리사의 로직은 이 다섯 단계를 넘어도 석스님께 여쭌 뒤에만 바꿉니다.</p>
  <div class="rm"><section><h3>언제부터 바꿀 수 있나</h3><p class="cap">검은 부분이 지금까지 쌓인 날, 점이 바꿀 수 있는 첫날입니다.</p><div class="race">${E.map(e => `<div class="rr"><b>${esc(e.name)}</b><div class="rt"><s style="width:${p(+new Date(e.first))}%"></s><i style="width:${Math.max(p(t0 + (e.logged || 0) * day), 1.2)}%"></i><u style="left:${p(+new Date(e.first))}%"></u><span style="${p(+new Date(e.first)) > 90 ? `right:${103 - p(+new Date(e.first))}%` : `left:${p(+new Date(e.first)) + 3}%`}">${e.first.slice(0, 4)}년 ${+e.first.slice(5, 7)}월</span></div><small>${e.alive}가지가 겨룸</small></div>`).join('')}</div></section>
  <section><h3>장기기억: 되풀이된 연결만 남깁니다</h3><div class="ftest"><span><b>${M.short?.n ?? '?'}</b>짧은 기억</span><i>›</i><span><b>${M.trials?.n ?? '?'}</b>과거로 시험</span><i>›</i><span class="z"><b>${(M.long?.n ?? 0) - (M.long?.hand ?? 0)}</b>저절로 굳은 기억</span></div>
  <p class="cap">서로 다른 ${esc(nn.mem.vals?.find(v => /날 수/.test(v.n))?.v ?? '?')}일에 되풀이해 보이면 과거 자료로 시험하고, 통과하면 굳힙니다. 매일 밤 11시 30분에 다시 보고, 안 보이면 잊습니다. 사람이 써 넣은 연결은 ${M.long?.hand ?? 0}개입니다.</p><ul class="mu">${X.memuse.map(u => `<li class="${{ '답': 'a', '참고': 'r', '끊김': 'c', '없음': 'z' }[u[1]]}"><em>${mk[u[1]]}</em>${tagApp(u[0])}<span>${esc(u[2])}</span></li>`).join('')}</ul></section></div></div>`;
}
const weaks = () => Object.values(nn).flatMap(n => (n.weak || []).map(w => ({ n, t: w[0], fix: w[1], no: w[2] }))).sort((a, b) => a.no - b.no);
/* 매크로 뷰: 판단의 맨 앞 단계. 글과 축은 모두 자료(X.macro)에서 온다 */
const vday = t => esc(String(t || '').replace(/^(\d+)-0?(\d+)-0?(\d+)$/, '$1년 $2월 $3일'));
const vpart = k => { for (const a of X.macro.axes) { const p = a.parts.find(p => p.k === k); if (p) return { a, p }; } return {}; };
const vlog = () => X.macro.day?.log || [], VST = { '바뀜': '오늘 바뀌었습니다', '그대로': '오늘은 그대로입니다', '확인 중': '바꿀 만한 글이 나와 오늘 밤 판단합니다', '읽음': '오늘 글을 읽었고 밤에 정리합니다', '아직': '오늘 점검은 아직입니다', '빠짐': '점검을 빠뜨렸습니다' };
const vmove = r => { const n = v => v == null ? '안 냄' : v + '%'; return `<b class="mvn">${n(r.from)} → ${n(r.to)}</b>`; };
const hasHow = () => !!(X.macro?.how?.length || X.macro?.howbad), mseg = () => hasHow() ? seg(['지금 뷰', '만들고 바꾸는 법']) : '';
const vbar = (n, was) => n == null ? '<b class="pc no">안 냄</b><i class="pb0"></i>' : `<b class="pc">${n}%</b><i class="pb0">${was > n ? `<s style="width:${was}%"></s>` : ''}<u style="width:${n}%"></u></i>`;
function vmoves() { // 바뀐 것: 무엇이 무엇으로, 왜, 무엇을 보고. 까닭의 갈래는 원본에 적힌 것만 붙이고 짐작하지 않는다
  const b = X.macro.base, m = b?.move, on = (m?.by || []).filter(x => x.on);
  const L = vlog().slice(0, 2).map(r => ({ day: r.day, mv: vmove(r), t: vpart(r.key).p?.t || r.key, tag: r.src?.from ? '새 근거를 보고 고침' : '', why: esc(r.why), src: r.src?.from }));
  if (m) L.push({ day: m.day, mv: `<b class="mvn">${esc(m.from)} → ${esc(m.to)}</b>`, t: '바닥: ' + b.name, tag: m.fresh ? '비어 있던 자료가 들어옴' : on.length ? '시장 자료가 움직임' : '', why: `${m.was ? `「${esc(m.was)}」에서 ` : ''}「${esc(b.look || m.to)}」\u2060로 바꿨습니다.${m.fresh ? ' 빠져 있던 자료가 처음 이어져 다시 판정한 결과이고, 이날 시장이 변한 것이 아닙니다.' : on.length ? '' : ' 이유는 기록에 없습니다.'}`, src: on.map(x => x.what + (x.dir ? ` ${x.dir}` : '')).join(', ') });
  return L.map(x => `<li><div>${x.mv}<b>${esc(x.t)}</b></div><p data-textfit="off">${x.tag ? `<em>${x.tag}</em>` : ''}${x.why}</p><small>${mdS(x.day)}${x.src ? `, 본 것: ${esc(x.src)}` : ''}</small></li>`).join('');
}
const vbtn = () => { const M = X.macro; return `<span class="vf">${M.differ?.length ? `<button data-differ>석스님과 다르게 보는 곳 ${M.differ.length}</button>` : ''}${hasHow() ? '<button data-seg="1">만들고 바꾸는 법</button>' : ''}</span>`; };
function macroView(box) { // 주인공은 뷰 자체다. 다섯 방향의 확신, 근거, 반대 근거, 틀렸다고 볼 신호를 누르지 않아도 보이게 한다
  if (state.seg === 1 && hasHow()) return howView(box);
  const M = X.macro, d = M.day?.days?.[0], chg = vmoves(), was = p => vlog().find(r => r.key === p.k)?.from;
  const ev = v => v[0] ? `<p>${esc(v[0].t)}</p><small>${esc(v[0].from)}, ${mdS(v[0].day)}</small>` : '<p>아직 없음</p>';
  const wr = a => { const w = a.wrong.find(w => w.hit) || a.wrong.find(w => w.hit == null) || a.wrong[0]; return w ? `<p>${esc(w.if)}</p><small>${w.hit ? '<b>틀림</b>, ' : ''}${vday(w.by)}까지</small>` : '<p>아직 없음</p>'; };
  box.innerHTML = `<div class="mac on">${M.bad ? '<p class="find"><b>방향 축을 읽지 못했습니다.</b> 원본을 확인하는 중입니다.</p>' : ''}<div class="mtop"><section class="mline"><p>${esc(M.line || M.sub)}</p>${M.say ? `<div>${esc(M.say)}</div>` : ''}${M.floor ? `<div class="flo">${esc(M.floor)}</div>` : ''}</section>
  <section class="mchg"><h4>바뀐 것${d ? `<small>${VST[d.state] || esc(d.state)}</small>` : ''}</h4>${chg ? `<ul>${chg}</ul>` : '<p>처음 세운 뒤로 아직 바뀐 것이 없습니다.</p>'}</section></div>
  ${M.axes.length ? `<table class="vt" data-textfit="off"><thead><tr><th>방향</th><th>얼마나 믿나</th><th>이렇게 보는 근거</th><th>반대 근거</th><th>틀렸다고 볼 신호</th></tr></thead><tbody>${M.axes.map(a => `<tr><th><button data-axis="${esc(a.id)}">${esc(a.name)}</button><small>${esc(a.where)}</small></th><td><ul class="pp">${a.parts.map(p => `<li class="${p.late ? 'late' : ''}">${vbar(p.p, was(p))}<span>${esc(p.t)}${p.late ? '<small>매주 점검이 밀렸습니다</small>' : ''}</span></li>`).join('')}</ul></td><td>${ev(a.why)}</td><td>${ev(a.against)}</td><td>${wr(a)}</td></tr>`).join('')}</tbody></table>` : ''}</div>`;
}
function differSheet() {
  const dl = $('#sheet');
  dl.innerHTML = `<div class="sh"><header><h2>석스님과 다르게 보는 곳</h2><button data-close aria-label="닫기">닫기</button></header>${X.macro.differ.map(x => `<h3>${esc(x.on)}</h3><p><b>석스님</b> ${esc(x.you)}</p><p><b>우리</b> ${esc(x.we)}</p>`).join('')}${X.macro.floor ? `<h3>이 뷰의 바닥</h3><p>${esc(X.macro.floor)}</p>` : ''}</div>`; dl.showModal();
}
/* 만들고 바꾸는 법: 규칙의 글은 모두 자료(X.macro.how)에서 온다. 규칙이 있다는 것과 실제로 돌았다는 것을 섞지 않는다 */
const undone = g => g.items.filter(x => x.s !== '지금 씀').length;
const hlist = (g, mid = '') => { // 쓰는 규칙을 먼저, 정하지 않은 조건은 따로 묶어 제안이 규칙으로 읽히지 않게 한다
  const on = g.items.filter(x => x.s === '지금 씀'), un = g.items.filter(x => x.s !== '지금 씀');
  return `${on.length ? `<ul class="hr">${on.map(x => `<li>${esc(x.t)}</li>`).join('')}</ul>` : ''}${mid}${un.length ? `<div class="hu"><h4>아직 정하지 않은 조건 ${un.length}<small>제안은 지금 쓰지 않습니다</small></h4><ul>${un.map(x => `<li>${esc(x.t)}<p><b>제안, 27일에 정함</b>${esc(x.propose)}</p></li>`).join('')}</ul></div>` : ''}`;
};
const hcount = g => { const u = undone(g), n = g.items.length - u; return [n && `쓰는 규칙 ${n}`, u && `정하지 않음 ${u}`].filter(Boolean).join(', '); };
const hat = x => x.at ? `${mdS(kst(x.at))} ${kst(x.at).slice(11, 16)}` : mdS(x.day);
function hflow() { // 우리 글에서 추천까지. 점마다 마지막으로 실제로 돈 때를 적고, 기록이 없으면 첫 실행 전이라고 적는다
  const M = X.macro, D = M.day || {}, R = D.runs || {}, none = '첫 실행 전', rd = (D.days || []).find(x => x.read?.length), isB = r => /계정 B/.test(r?.by || '');
  const did = ['아침', '저녁'].filter(k => isB(R[k])), st = D.end && (D.days || []).find(x => x.day === D.end.day)?.state;
  const B = did.length ? ['아침', '저녁'].map(k => `${k} ${isB(R[k]) ? hat(R[k]) : none}`) : ['계정 B는 ' + none, ...['아침', '저녁'].filter(k => R[k]).map(k => `${mdS(R[k].day)} ${k}은 ${esc(String(R[k].by || '').replace('스레드', '담당'))}이 함`)];
  const S = [['우리 글 여덟 가지', '날마다 새로 나온 글', rd ? [`${mdS(rd.day)} ${rd.read.length}가지 읽음`] : [none], rd], ['계정 B가 견줌', '아침 09:40, 저녁 18:40', B, did.length, did.length === 1], ['클로드 오퍼스가 정함', '밤 22:20쯤', [D.end ? `${hat(D.end)}${st ? ', ' + esc(st) : ''}` : none], D.end], ['석스님과 맞춤', '일요일 10:00', [M.live ? '뷰를 확정함' : none], M.live], ['협의체가 추천에 참고', '계좌별 추천 회의', [M.live ? '확정한 뷰를 읽음' : '지금 뷰는 초안'], M.live]];
  return `<ol class="hf">${S.map(([t, w, a, on, half], i) => `<li class="${on ? 'did' : ''}${half ? ' half' : ''}">${i === 3 ? '<i>저절로 바뀌지 않음</i>' : ''}<b>${t}</b><span>${w}</span><small>${D.bad ? '기록을 읽지 못함' : a.join('<br>')}</small></li>`).join('')}</ol>`;
}
function howView(box) {
  const M = X.macro, G = Object.fromEntries((M.how || []).map(g => [g.id, g])), r = vlog()[0], p = r && vpart(r.key).p;
  const ex = r ? `<div class="hex"><h4>가장 최근에 바뀐 예<small>${hat(r)}${r.src?.from ? `, 본 글: ${esc(r.src.from)}` : ''}</small></h4><div>${vmove(r)}<p><b>${esc(p ? p.t : r.key)}</b></p></div><p>${esc(r.why)}</p></div>` : '<div class="hex"><h4>아직 움직인 기록이 없습니다</h4></div>';
  const w = M.axes.flatMap(a => a.wrong.filter(x => x.hit == null).map(x => ({ ...x, n: a.name }))).sort((a, b) => a.by < b.by ? -1 : 1)[0], nx = w ? `<div class="hnx"><h4>가장 먼저 확인할 신호<small>${vday(w.by)}까지, ${esc(w.n)}</small></h4><p>${esc(w.if)}</p></div>` : '';
  const big = (g, add = '') => `<section class="h-${g.id}"><h3><span>${esc(g.h)}</span></h3>${hlist(g, add)}</section>`;
  box.innerHTML = `<div class="mac how">${mseg()}${M.how?.length ? `${hflow()}<div class="hb">${big(G.move, ex)}${big(G.drop, nx)}</div><div class="hs">${['make', 'read', 'when', 'use'].map(k => `<button data-how="${k}"><b>${esc(G[k].h)}</b><span>${hcount(G[k])}</span></button>`).join('')}</div>` : '<p class="find"><b>규칙의 글을 읽지 못했습니다.</b> 원본을 확인하는 중입니다.</p>'}</div>`;
  if (mode === 'v') for (let s = 21; s > 16 && (box.style.fontSize = s + 'px', box.scrollHeight > box.clientHeight + 1);) box.style.fontSize = (s -= .5) + 'px'; // 세운 화면은 자리가 남으니 글자를 키워 채운다
}
function howSheet(id) {
  const g = X.macro.how.find(g => g.id === id), dl = $('#sheet'); if (!g) return;
  dl.innerHTML = `<div class="sh"><header><h2>${esc(g.h)}</h2><button data-close aria-label="닫기">닫기</button></header>${hlist(g)}</div>`; dl.showModal();
}
/* 축 하나의 자세한 내용 */
function axisSheet(id) {
  const a = X.macro.axes.find(x => x.id === id), dl = $('#sheet'); if (!a) return;
  const ev = v => `<ul class="ev">${v.map(x => `<li>${esc(x.t)}<small>${/^https:\/\//.test(x.url || '') ? `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.from)}</a>` : esc(x.from)}, ${vday(x.day)}</small></li>`).join('')}</ul>`;
  const hs = (X.macro.day?.days || []).flatMap(d => (d.hits || []).filter(h => h.key.split('#')[0] === id).map(h => ({ ...h, d: d.day }))).slice(0, 8), lg = vlog().filter(r => r.key.split('#')[0] === id);
  dl.innerHTML = `<div class="sh"><header><h2>${esc(a.name)}</h2><button data-close aria-label="닫기">닫기</button></header><p class="one">${esc(a.say || a.where)}</p><div class="shg"><div>${a.why.length ? `<h3>이렇게 보는 근거</h3>${ev(a.why)}` : ''}${a.against.length ? `<h3>반대 근거</h3>${ev(a.against)}` : ''}</div><div class="io">${lg.length ? `<h3>바뀐 것</h3><ul class="ev">${lg.map(r => `<li>${vmove(r)} ${esc(vpart(r.key).p?.t || '')}<small>${vday(r.day)}. ${esc(r.why)}</small></li>`).join('')}</ul>` : ''}<h3>이러면 틀린 것</h3><ul>${a.wrong.map(w => `<li><em class="${w.hit ? 'weak' : ''}">${w.hit == null ? '보는 중' : w.hit ? '틀림' : '넘김'}</em><span>${esc(w.if)} (${vday(w.by)}까지)</span></li>`).join('')}</ul>${hs.length ? `<h3>요즘 본 글</h3><ul class="ev">${hs.map(h => `<li><b>${{ '강하게': '힘을 싣는 것', '약하게': '맞서는 것' }[h.dir] || '방향 모름'}</b> ${esc(h.what)}<small>${esc(h.why)}. ${esc(h.from)}, ${vday(h.d)}</small></li>`).join('')}</ul>` : ''}${a.parts.filter(p => p.p == null).map(p => `<h3>확률을 내지 않은 것</h3><p>${esc(p.t)}. ${esc(p.why)}</p>`).join('')}<h3>돈이 가는 곳</h3><p>${esc(a.money)}</p><h3>찾는 흔적</h3><p>${esc(a.traces)}</p><h3>마지막 점검</h3><p>${vday(a.parts.map(p => p.at).sort()[0])}</p></div></div></div>`;
  dl.showModal();
}
/* 바뀐 것과 점검 기록 */
const LOGF = [['모두'], ['보고', '보고'], ['추천과 뷰', '추천', '결정', '뷰'], ['로직과 자료', '로직', '자료', '감시'], ['화면', '화면'], ['고장과 고침', '고장', '고침'], ['점검', '점검']];
const nmx = id => ({ map: '노선도', '금융 앱 노선도': '노선도', server: '서버와 컴퓨터' })[id] || nm(id);
function trouble() { // 고장 감시가 찾은 것과 풀린 것도 같은 줄에 놓는다
  const now = fresh ? IS.filter(x => x.lv !== '지켜봄' && x.since).map(x => ({ at: kst(x.since).slice(0, 16) + '+09:00', kind: '고장', id: x.id, what: x.what, why: '아직 풀리지 않았습니다.', big: true })) : [];
  return now.concat((hp?.recent || hp?.done || []).filter(x => x.until).map(x => ({ at: kst(x.until).slice(0, 16) + '+09:00', kind: '고침', id: x.id, what: `${x.what} → 풀림`, big: true })));
}
const logRow = x => `<li class="${x.big ? '' : 'sm'}"><time>${x.at.slice(11, 16)}</time><em class="k k-${{ '고장': 'bad', '추천': 'y', '결정': 'y', '뷰': 'y', '점검': 'c' }[x.kind] || 'n'}">${esc(x.kind)}</em><b>${nmx(x.id)}</b><span>${esc(x.what)}${x.n > 1 ? ` <b class="xn">${x.n}건</b>` : ''}${x.off ? ' <u>아직 켜지 않음</u>' : ''}${x.res ? `<small><b>결과</b> ${esc(x.res)}</small>` : ''}${x.why ? `<small>${esc(x.why)}</small>` : ''}${x.kind === '점검' && x.by ? `<small>점검한 곳: ${esc(x.by)}</small>` : ''}</span></li>`;
function logView(box) {
  const all = X.feed.concat(trouble()).sort((a, b) => a.at < b.at ? 1 : -1), f = LOGF[state.seg] || LOGF[0], v = f.length > 1 ? all.filter(x => f.includes(x.kind)) : all, days = [...new Set(v.map(x => x.at.slice(0, 10)))];
  const chk = all.filter(x => x.kind === '점검').slice(0, 12), n = k => k.length > 1 ? all.filter(x => k.includes(x.kind)).length : all.length;
  const one = d => { const g = v.filter(x => x.at.slice(0, 10) === d), big = f.length > 1 ? g : g.filter(x => x.big), sm = f.length > 1 ? [] : g.filter(x => !x.big); return `<h3>${mdS(d)}</h3><ol class="lg">${big.map(logRow).join('')}</ol>${sm.length ? `<details><summary>작은 고침 ${sm.length}건</summary><ol class="lg">${sm.map(logRow).join('')}</ol></details>` : ''}`; };
  box.innerHTML = `<div class="life"><div class="seg">${LOGF.map((t, k) => `<button data-seg="${k}" ${t === f ? 'aria-current="true"' : ''}>${t[0]} ${n(t)}</button>`).join('')}</div><div class="logg${f.length > 1 ? ' one' : ''}"><div class="lgm">${v.length ? days.map(one).join('') : '<p class="empty">최근 이레 동안 없습니다.</p>'}</div>${f.length > 1 ? '' : `<aside><h3>점검 기록</h3>${chk.length ? `<ol class="ck">${chk.map(x => `<li><time>${hm(x.at)}</time><b>${esc(x.what)}</b>${x.res ? `<p>${esc(x.res)}</p>` : ''}${x.by ? `<small>${esc(x.by)}</small>` : ''}</li>`).join('')}</ol>` : '<p>아직 없습니다.</p>'}</aside>`}</div></div>`;
}
function holeView(box) {
  const h1 = `<ol class="holeL">${D.holes.map(h => `<li><i class="hz">끊${h.no}</i><div><b>${esc(h.t)}</b><small>${esc(h.from)} → ${esc(h.app)}</small></div><p>${esc(h.why)}</p><p class="fx">${esc(h.fix)}</p></li>`).join('')}</ol>`;
  const h2 = `<ol class="holeL wk">${weaks().map(w => `<li><i class="hz">약${w.no}</i><div>${tagApp(w.n.id)}</div><p>${esc(w.t)}</p><p class="fx">${esc(w.fix)}</p></li>`).join('')}</ol>`;
  box.innerHTML = `<div class="life">${seg([`끊긴 곳 ${D.holes.length}`, `약한 곳 ${weaks().length}`])}<div class="fill">${state.seg ? h2 : h1}</div></div>`;
}
function moreView(box) {
  const T = ['시장 방향 일곱', ...X.rules.map(r => r[0]), '보는 순서', '마지막으로 바뀐 코드'], i = state.seg;
  let h = '';
  if (i === 0) h = `<table class="tb1"><thead><tr><th>누가</th><th>지금 답</th><th>바뀌는 기준</th><th>닿는 곳</th></tr></thead><tbody>${X.dirs.map(d => { const n = nn[d[0]]; return `<tr><th>${n ? esc(n.name) : esc({ ta_market: '타점의 시장 스위치', brief_regime: '브리프 총평', turn: '차트의 시장 꼭지 점수' }[d[0]])}</th><td><b>${esc((n || nn[{ ta_market: 'ta' }[d[0]]])?.now?.a || X.say?.[d[0]]?.a || '읽지 못함')}</b></td><td>${esc(d[1])}</td><td>${esc(d[2])}</td></tr>`; }).join('')}</tbody></table>`;
  else if (i <= X.rules.length) h = `<table class="tb1"><tbody>${X.rules[i - 1][1].map(r => `<tr><th>${esc(r[0])}</th><td><b>${esc(r[1])}</b></td><td>${esc(r[2])}</td></tr>`).join('')}</tbody></table>`;
  else if (i === X.rules.length + 1) h = `<div class="ord">${X.order.map(o => `<section><h3>${esc(o[0])}</h3><ol>${o[1].map(r => `<li><time>${esc(r[1])}</time>${tagApp(r[0])}<span>${esc(r[2])}</span></li>`).join('')}</ol></section>`).join('')}</div>`;
  else {
    const C = A.filter(a => a.changed).sort((a, b) => a.changed.at < b.changed.at ? 1 : -1), row = (t, id, w, y) => `<tr><th>${esc(t.slice(5, 16).replace('T', ' '))}</th><td>${tagApp(id)}</td><td>${esc(w)}${y ? `<small>${esc(y)}</small>` : ''}</td></tr>`;
    h = `<p class="cap"><b>채점으로 바뀐 로직 ${D.test.live}개.</b> 아래는 사람과 AI가 직접 고친 것입니다.</p><table class="tb1"><tbody>${C.map(a => row(a.changed.at, a.id, a.changed.what)).join('')}</tbody></table>`;
  }
  box.innerHTML = `<div class="life"><div class="seg">${T.map((t, k) => `<button data-seg="${k}" ${k === i ? 'aria-current="true"' : ''}>${esc(t)}</button>`).join('')}</div><div class="fill">${h}</div></div>`;
}
/* 앱 하나의 자세한 로직 */
function sheet(a) {
  const dl = $('#sheet'), n9 = nn[a.id], ed = X.edges, io = (f, k) => ed.filter(e => e[f] === a.id && !e.aside).map(e => `<li><em class="${{ '끊김': 'weak', '화면': '', '참고': '' }[e.r] ?? 'ok'}">${{ '답': '판단에 씀', '문': '막는 데 씀', '회의': '회의 자료', '화면': '화면에만', '참고': '참고만', '끊김': '끊김' }[e.r]}</em>${tagApp(e[k])}<span>${esc(e.w)}</span></li>`).join('') || '<li>없음</li>', old = (f, k) => { const v = ed.filter(e => e[f] === a.id && e.aside).map(e => nm(e[k])); return v.length ? `<p>지금은 쓰지 않는 연결: ${v.join(', ')}</p>` : ''; };
  dl.innerHTML = `<div class="sh"><header><h2>${X.frame?.apps.some(f => f.id === a.id) ? nm(a.id) : no(a.no) + esc(a.full)}</h2><button data-close aria-label="닫기">닫기</button></header><p class="one">${esc(a.one)}</p>${a.pending ? `<p class="find">${md(a.pending)}에 코드가 바뀌어 이 설명을 다시 확인하고 있습니다.</p>` : ''}
  <div class="shg"><div>${(a.calc || []).map(c => `<h3>${esc(c[0])}</h3><ul>${c[1].map(t => `<li>${esc(t)}</li>`).join('')}</ul>`).join('')}${(a.weak || []).length ? `<h3>약한 곳과 보강</h3><ul>${a.weak.map(w => `<li><b>${esc(w[0])}</b><br>${esc(w[1])}</li>`).join('')}</ul>` : ''}</div>
  <div class="io"><h3>받는 것</h3><ul>${io('t', 'f')}</ul>${old('t', 'f')}<h3>넘기는 곳</h3><ul>${io('f', 't')}</ul>${old('f', 't')}${n9.cron?.length ? `<h3>코드에서 읽은 도는 시각</h3><p>${[...new Set(n9.cron.map(c => c.t))].map(esc).join('<br>')}</p>` : ''}${n9.vals?.length ? `<h3>코드에서 읽은 기준</h3><ul>${n9.vals.map(v => `<li>${esc(v.n)} <b>${esc(v.v ?? '읽지 못함')}${esc(v.v ? v.u : '')}</b></li>`).join('')}</ul>` : ''}${a.changed ? `<h3>마지막으로 바뀐 코드</h3><p>${md(a.changed.at)} ${a.changed.at.slice(11, 16)}<br>${esc(a.changed.what)}</p>` : ''}${a.url ? `<p><a href="${esc(a.url)}">앱 열기</a></p>` : ''}</div></div></div>`;
  dl.showModal();
}

/* 고장 감시. 상태를 못 받으면 정상으로 보이지 않게 한다 */
let hp, fresh, hs9, IS;
let cut = false;
function take(h) {
  hp = h; fresh = !cut && !!h && Date.now() - new Date(h.at) < (h.every_min || 5) * 3 * 6e4; hs9 = {}; if (h) (h.items || []).forEach(x => hs9[x.id] = x);
  IS = fresh ? (h.issues || []).filter(x => nn[x.id] || x.id === 'server') : [];
  if (fresh) h.items.filter(x => nn[x.id] && ['고장', '늦음'].includes(x.state) && !IS.some(s => s.id === x.id)).forEach(x => IS.push({ key: 'i-' + x.id, id: x.id, lv: x.state === '고장' ? '급함' : '오늘', what: x.what || (x.state === '고장' ? '작업이 실패했습니다' : '새 자료가 아직 나오지 않았습니다'), since: x.since, held: x.held, by: x.by }));
  if (fresh) IS.forEach(x => { if (x.id !== 'server' && x.lv !== '지켜봄' && !['고장', '늦음'].includes(hs9[x.id]?.state)) hs9[x.id] = { ...hs9[x.id], id: x.id, state: x.lv === '급함' ? '고장' : '늦음' }; });
  IS.sort((a, b) => LV.indexOf(a.lv) - LV.indexOf(b.lv) || (b.id === 'server') - (a.id === 'server') || !!b.you - !!a.you || String(a.since || '').localeCompare(b.since || ''));
}
const LV = ['급함', '오늘', '지켜봄'];
take(X.health);
const stOf = id => !fresh ? '모름' : hs9[id]?.state || '모름';
const bad = id => ['고장', '늦음'].includes(stOf(id)) ? `<em class="brk${stOf(id) === '늦음' ? ' late' : ''}">${stOf(id)}</em>` : '';
const nm = id => id === 'server' ? '서버' : esc(X.frame?.apps.find(a => a.id === id)?.name || nn[id]?.short || nn[id]?.name || id), goOf = id => !nn[id] ? 'now' : nn[id].kind === 'app' ? 'app:' + id : nn[id].kind === 'mat' ? 'way' : 'rule';
const kst = d => new Date(+new Date(d) + 9 * 36e5).toISOString(), today = d => kst(d).slice(0, 10) === kst(Date.now()).slice(0, 10), mdS = d => `${+d.slice(5, 7)}/${+d.slice(8, 10)}`;
const hm = d => (today(d) ? '' : mdS(kst(d)) + ' ') + kst(d).slice(11, 16);
const ago = d => { const m = Math.max(0, Math.floor((Date.now() - new Date(d)) / 6e4)); return m < 60 ? `${m}분째` : m < 2880 ? `${Math.floor(m / 60)}시간째` : `${Math.floor(m / 1440)}일째`; };
/* 새 틀(X.frame)이 켜져 있으면 첫 화면은 켜진 앱과 재료만 센다. 접어 둔 옛 칸도 켜져 있다가 고장 나면 센다 */
const FR = X.frame, fold = new Set(FR?.fold || []), seen9 = () => Object.keys(nn).filter(i => !fold.has(i) || ['늦음', '고장'].includes(stOf(i)));
const cnt = s => seen9().filter(i => stOf(i) === s).length, runs = () => seen9().length - cnt('모름') - cnt('쉼');
const noSt = () => { const v = seen9().filter(i => stOf(i) === '모름').map(nm); return v.length > 3 ? v.slice(0, 2).join(', ') + ' 등' : v.join(', '); };
const old = () => (Date.now() - new Date(X.built)) / 36e5;
/* 빠짐 점검. 서버와 따로 도는 점검(core/map/watch.py)의 결과를 깃허브에서 바로 읽는다. 서버가 멈춰도 여기서 드러난다 */
let WT, wt = 0;
const WURL = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/map-watch/watch.json';
async function getWatch() {
  if (window.FWATCH !== undefined) WT = window.FWATCH;
  else { if (Date.now() - wt < 24e4) return; wt = Date.now(); try { const r = await fetch(WURL, { cache: 'no-store' }); WT = r.ok ? await r.json() : WT || null; } catch { WT = WT || null; } }
  if (live()) window.MAPLIVE(); else warn();
}
const wOn = () => WT && Date.now() - new Date(WT.at) < 90 * 6e4, wAll = () => Object.values(WT.n || {}).reduce((n, x) => n + x.all, 0);
const wSay = () => wOn() && !WT.missing ? `보고와 변화 ${wAll().toLocaleString()}건이 모두 실렸습니다(${WT.veil ? `이 가운데 ${WT.veil}건은 내용 가림, ` : ''}${hm(WT.at)} 점검).` : '';
function wLines() {
  if (WT === undefined) return [];
  const P = [];
  if (!wOn()) P.push(['', `<em class="none">모름</em>${WT ? `빠진 보고가 있는지 세는 점검이 ${hm(WT.at)} 뒤로 멈췄습니다.` : '빠진 보고가 있는지 세는 점검의 결과를 받지 못했습니다.'}`]);
  else if (WT.missing) P.push(['miss', `<em class="brk">아직 반영 안 됨</em>${WT.missing}건. ${esc(WT.miss[0]?.what || '')}${WT.missing > 1 ? ` 외 ${WT.missing - 1}건` : ''}`]);
  if (wOn() && WT.off) P.push(['', `<em class="brk late">늦음</em>서버의 노선도 만들기가 ${WT.server ? hm(WT.server) + ' 뒤로 ' : ''}멈췄습니다.${WT.stop ? '' : ' 깃허브가 대신 만들고 있습니다.'}`]);
  return P;
}
function missSheet() {
  const dl = $('#sheet'), g = WT.n || {};
  dl.innerHTML = `<div class="sh"><header><h2>아직 반영 안 됨 ${WT.missing}건</h2><button data-close aria-label="닫기">닫기</button></header><p class="one">${hm(WT.at)}에 노선도와 따로 세어 본 결과입니다. 다음에 만들 때 저절로 채워지고, 45분이 넘으면 금융팀과 전략실에 편지가 갑니다.</p><ol class="lg ms">${WT.miss.slice().reverse().map(x => `<li><time>${hm(x.at)}</time><em class="k k-n">${esc(x.src)}</em><span>${esc(x.what)}</span></li>`).join('')}</ol><h3>센 것</h3><ul>${Object.entries(g).map(([k, v]) => `<li>${esc(k)} ${v.all}건 가운데 ${v.ok}건 실림</li>`).join('')}${WT.veil ? `<li>가림 ${WT.veil}건. 계좌 이야기가 든 장부 기록은 내용 없이 올렸다는 사실만 싣습니다</li>` : ''}</ul></div>`;
  dl.showModal();
}
/* 다른 화면의 맨 위에 붙는 한 줄. 자세한 것은 '지금' 화면이 보인다 */
function warn() {
  const P = [], top = IS.filter(x => x.lv !== '지켜봄');
  if (!fresh) P.push(`<em class="none">모름</em>${hp ? hm(hp.at) + ' 뒤로 고장 감시 상태를 받지 못했습니다.' : '고장 감시 상태를 받지 못했습니다.'} 고장이 없다는 뜻이 아닙니다.`);
  else if (top.length) P.push(`<em class="brk${top[0].lv === '급함' ? '' : ' late'}">${lvW(top[0])}</em>${nm(top[0].id)}: ${esc(top[0].what)}${top.length > 1 ? ` 외 ${top.length - 1}건` : ''}`);
  if (old() > .75) P.push(`<em class="brk late">늦음</em>이 노선도의 내용이 ${ago(X.built)} 새로 고쳐지지 않았습니다.`);
  const L = wLines(), at0 = state.view === 'now' && state.app == null;   // 첫 화면에는 고장 목록이 따로 있어 빠짐만 보인다
  $('#warn').innerHTML = L.map(([k, t]) => k ? `<button data-miss>${t}</button>` : `<span class="wl">${t}</span>`).concat(at0 ? [] : P.map(t => `<button data-go2="now">${t}</button>`)).join(''); $('#warn').hidden = !$('#warn').innerHTML;
}
/* 지금. 앱마다의 상태와 문제 */
const COL = [['자료', n => n.kind === 'mat'], ['앱의 분석', n => n.kind === 'app' && n.stage === 0], ['시장 방향', n => n.stage === 1], ['고르기', n => n.stage === 2], ['계좌', n => n.stage === 3], ['채점과 기억', n => n.kind === 'sys']];
function tile(n) {
  const s = stOf(n.id), x = hs9[n.id] || {}, c = D.holes.filter(h => h.to === n.id).length;
  const sub = [x.day && `${mdS(x.day)} 자료`, x.ran && `마지막 성공 ${today(x.ran) ? kst(x.ran).slice(11, 16) : mdS(kst(x.ran))}`].filter(Boolean).join(', ');
  return `<button class="nt s-${{ '정상': 'ok', '늦음': 'late', '고장': 'bad' }[s] || 'un'}" data-nt="${n.id}" data-go2="${goOf(n.id)}"><b>${nm(n.id)}</b>${s === '정상' ? '' : `<strong>${s}</strong>`}<span>${sub || (s === '모름' ? '상태를 받지 못함' : '')}</span>${c ? `<i title="끊긴 곳">끊긴 곳 ${c}</i>` : ''}</button>`;
}
const live = () => $('#nav') && ['now', 'old'].includes(state.view) && state.app == null;
/* 딱지는 급한 정도가 아니라 상태로 말한다. 문제가 된 그 검사의 판정을 먼저 본다 */
const lvW = x => { if (x.lv === '지켜봄') return x.lv; const s = hs9[x.id]?.checks?.[+String(x.key || '').split('-').pop()]?.state; return ['고장', '늦음'].includes(s) ? s : x.id !== 'server' && ['고장', '늦음'].includes(stOf(x.id)) ? stOf(x.id) : x.lv === '급함' ? '고장' : '늦음'; };
/* 고장이 번지는 범위. 글(영향)과 그림(칸의 테두리)이 이 하나를 함께 쓴다. 쉬는 앱은 지금 영향을 받지 않고, 다시 켤 때 확인할 곳이다 */
const hit4 = id => { const v = FR.ways.filter(w => w.f === id && FR.apps.some(a => a.id === w.t)).map(w => w.t), off = v.filter(i => ['쉼', '모름'].includes(stOf(i))); return { on: v.filter(i => !off.includes(i)), off }; };
const jong4 = t => { const c = t.trim().slice(-1), n = c.charCodeAt(0) - 44032; return n >= 0 && n < 11172 ? n % 28 > 0 : /[013678lmn]/i.test(c); };
const list9 = v => v.map((t, i) => t + (i === v.length - 1 ? '' : i === v.length - 2 ? (jong4(t) ? '과 ' : '와 ') : ', ')).join('');
const say4 = id => { const { on, off } = hit4(id), o = off.map(nm); return nn[id]?.kind !== 'mat' ? '' : !on.length && !off.length ? '없음. 아직 이 자료를 받는 앱이 없습니다.' : `${on.map(nm).join(', ') || '지금은 없음'}${o.length ? `. ${list9(o)}${jong4(o[o.length - 1]) ? '은' : '는'} 쉬는 중이라 다시 켤 때 확인` : ''}`; };
/* 글 속의 2027-01-01T00:00 같은 때를 1월 1일 00:00으로 */
const day9 = t => esc(t).replace(/\d{4}-(\d\d)-(\d\d)T(\d\d:\d\d)(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:?\d\d)?/g, (_, m, d, h) => `${+m}월 ${+d}일 ${h}`);
function issue(x) {
  const aff = x.id === 'server' ? ['서버에서 도는 모든 금융 앱'] : FR ? [say4(x.id)].filter(Boolean) : (nn[x.id].weight?.all || []).map(nm), u = x.you;
  return `<li class="is ${{ '고장': 'l1', '늦음': 'l2' }[lvW(x)] || 'l3'}" data-is="${x.id}"><p class="ih"><em>${lvW(x)}</em><button data-go2="${goOf(x.id)}">${nm(x.id)}</button>${x.since ? `<time>${ago(x.since)}</time>` : ''}</p><p class="iw">${day9(x.what)}</p>${x.why && x.why !== x.what ? `<p>${day9(x.why)}</p>` : ''}${x.since ? `<p><b>언제부터</b> ${hm(x.since)}</p>` : ''}${x.held ? `<p><b>멈춘 판단</b> ${esc(x.held)}</p>` : ''}${aff.length ? `<p><b>영향</b> ${aff.length > 6 ? aff.slice(0, 5).join(', ') + ` 외 ${aff.length - 5}곳` : aff.join(', ')}</p>` : ''}${u ? `<p class="you"><b>석스님이 하실 일</b> ${esc(u.do)}${/^https:\/\//.test(u.url || '') ? ` <a href="${esc(u.url)}">바로 가기</a>` : ''}</p>` : `<p><b>고치는 곳</b> ${esc(x.by || '담당을 정하는 중')}. 하실 일은 없습니다.</p>`}</li>`;
}
function nowView(box) {
  const main = IS.filter(x => x.lv !== '지켜봄'), low = IS.filter(x => x.lv === '지켜봄'), done = (fresh && hp.done || []).filter(x => nn[x.id] || x.id === 'server'), op = [...document.querySelectorAll('.ipan details[open]')].map(d => d.dataset.k);
  const fold9 = (k, t, v, f) => v.length ? `<details data-k="${k}" ${op.includes(k) ? 'open' : ''}><summary>${t} ${v.length}</summary><ul>${v.map(f).join('')}</ul></details>` : '';
  const dn = x => `<li class="dn"><time>${x.since ? hm(x.since) : ''}~${hm(x.until)}</time><span><b>${nm(x.id)}</b> ${esc(x.what)}</span></li>`;
  box.innerHTML = `<div class="nowg">${FR && state.view === 'now' ? board4() : `<div class="bd">${COL.map(([t, f], i) => [t, n => f(n) && (!FR || fold.has(n.id)), i]).filter(([, f]) => Object.values(nn).some(f)).map(([t, f, i]) => `<section class="c${i}"><h3>${t}</h3><div>${Object.values(nn).filter(f).sort((a, b) => (a.no || 0) - (b.no || 0)).map(tile).join('')}</div></section>`).join('')}</div>`}
  <aside class="ipan">${main.length ? `<ul>${main.map(issue).join('')}</ul>` : `<p class="calm">${!fresh ? '문제가 있는지 지금은 알 수 없습니다.' : cnt('쉼') && runs() ? `${FR ? '켜진' : '도는'} ${runs()}곳에는 문제가 없습니다` : cnt('모름') ? '확인한 곳에서는 문제가 없습니다.' : WT?.missing || WT?.off ? '앱에는 문제가 없습니다.' : '지금 문제가 없습니다.'}</p>`}${fresh && hp.devices?.length ? `<div class="dv"><b>일하는 컴퓨터</b>${hp.devices.map(d => `<p class="${d.on ? 'on' : ''}"><i></i><b>${esc(d.name)}</b><span>${esc(!d.on ? '꺼짐' : (d.busy || []).slice(0, 2).join(', ') || d.note || '켜져 있고 쉬는 중')}</span></p>`).join('')}</div>` : ''}${brief9()}${fold9('low', '지켜보는 것', low, issue)}${fold9('done', '오늘 풀린 문제', done, dn)}</aside></div>`;
  lines4(box); spread(box);
  if (FR && mode === 'h') { const p = box.querySelector('.ipan'), trim = () => { const L = [...box.querySelectorAll('.jc li')]; while (L.length && p.isConnected && p.scrollHeight > p.clientHeight + 1) L.pop().remove(); if (!L.length) box.querySelector(".jc")?.remove(); }; trim(); document.fonts?.ready.then(() => requestAnimationFrame(trim)); setTimeout(trim, 800); }   // 남는 자리만큼만 보이고, 잘린 줄을 남기지 않는다
}
/* 새 틀의 첫 화면. 자료에서 앱으로 가는 길은 코드와 대조한 연결(FR.ways)만 그리고, 아직 잇지 않은 앱 사이의 길은 점선이다 */
const WAY = { on: '실선은 지금 이어진 길', bad: '굵은 빨간 줄은 고장으로 막힌 길', late: '노란 줄은 늦은 길', no: '점선은 쉬거나 아직 잇지 않은 길' };
const path4 = (c, d) => (c === 'late' ? `<path class="edge" d="${d}"/>` : '') + `<path class="${c}" d="${d}"/>`;   // 늦은 길은 검은 테두리를 두른 노란 줄
const way9 = (f, t, live) => !live(f) || !live(t) ? 'no' : stOf(f) === '고장' ? 'bad' : stOf(f) === '늦음' ? 'late' : 'on', join9 = (f, t) => X.edges.some(e => e.f === f && e.t === t && e.st === 'ok' && !e.aside && e.r !== '끊김');   // 앱 사이의 길도 코드에서 확인된 연결이면 실선
const ways4 = () => { const live = i => nn[i] && stOf(i) !== '쉼' && stOf(i) !== '모름'; return [...FR.ways.filter(w => w.t === FR.apps[0].id).map(w => ({ ...w, c: way9(w.f, w.t, live) })), ...(FR.next || []).map(([f, t]) => ({ f, t, c: join9(f, t) ? way9(f, t, live) : 'no' }))]; };   // 양쪽이 다 돌 때만 실선. 한쪽이라도 쉬거나 아직 없으면 점선. 재료에서 기업 앱으로 가는 길은 브리프 뒤를 지나 브리프가 보내는 것처럼 보여서 그리지 않고 칸 안에 글로 적는다
function board4() {
  const COLS = [['변화', [FR.apps[0]]], ['기업', FR.apps.slice(1, -1)], ['자산', FR.apps.slice(-1)]], S = { '정상': 'ok', '늦음': 'late', '고장': 'bad' };
  const at4 = d => (today(d) ? '' : mdS(kst(d)) + ' ') + kst(d).slice(11, 16), nx = x => x.next && new Date(x.next) > Date.now() ? `다음 ${at4(x.next)} 시작` : '';   // 지난 것은 마지막, 올 것은 시작. 이미 지나 버린 다음 시각은 적지 않는다
  const when = (x, d = '자료') => ['고장', '늦음'].includes(x.state) && x.day && x.ran ? `${mdS(x.day)} ${d}에서 멈춤</span><span>작업은 ${today(x.ran) ? kst(x.ran).slice(11, 16) : mdS(kst(x.ran))} 성공` : [[x.day && `${mdS(x.day)} ${d}`, x.ran && `마지막 성공 ${today(x.ran) ? kst(x.ran).slice(11, 16) : mdS(kst(x.ran))}`].filter(Boolean).join('</span><span>'), nx(x)].filter(Boolean).join('</span><span>');
  const m9 = id => { const s = stOf(id); return `<button class="nt mt s-${S[s] || 'un'}" data-nt="${id}" data-mat="${id}"><b>${nm(id)}</b><strong>${s === '정상' ? '대기' : s}</strong>${nn[id].rule1 ? `<u>${esc(nn[id].rule1)}</u>` : ''}${FR.ways.some(w => w.f === id && w.t === FR.apps[0].id) ? '' : `<u>${(v => v.length > 1 ? `앱 ${v.length}곳이 쓰는 자료` : v.length ? `${list9(v)}${jong4(v[v.length - 1]) ? '이' : '가'} 쓸 자료` : '아직 받는 앱 없음')(FR.ways.filter(w => w.f === id).map(w => nm(w.t)))}</u>`}<span>${when(hs9[id] || {}) || (s === '모름' ? '상태를 받지 못함' : '')}</span></button>`; };
  const a9 = a => { const s = a.new ? '쉼' : stOf(a.id), w = FR.ways.filter(x => x.t === a.id).map(x => x.f), off = s === '쉼' ? [] : w.filter(i => stOf(i) === '쉼'), got = w.filter(i => !off.includes(i)).map(nm); return `<button class="nt ap s-${S[s] || 'un'}" data-nt="${a.id}" ${a.new ? 'disabled' : `data-sheet="${a.id}"`}><b>${esc(a.name)}</b><em>${esc(a.q)}</em><strong>${s === '정상' ? '대기' : a.new ? '아직 만들지 않음' : s === '쉼' && a.rest ? `쉼, ${esc(a.rest)}` : s}</strong><span>${a.new ? '' : when(hs9[a.id] || {}, a === FR.apps[0] ? '호' : '자료')}</span>${w.length ? `<small>${s === '쉼' ? '받을' : '받는'} 자료: ${got.join(', ') || '없음'}${off.length ? `<br>쉬는 자료: ${off.map(nm).join(', ')}` : ''}</small>` : ''}</button>`; };
  return `<div class="b4"><svg aria-hidden="true"></svg><section class="m4"><h3>재료</h3><div>${FR.mats.map(m9).join('')}</div></section>${COLS.map(([t, v]) => `<section><h3>${t}</h3><div>${v.map(a9).join('')}</div></section>`).join('')}<p class="wk">${Object.keys(WAY).filter(c => ways4().some(w => w.c === c)).map(c => `<span><svg viewBox="0 0 34 8" aria-hidden="true">${path4(c, 'M1 4H33')}</svg>${WAY[c]}</span>`).join('')}<span>다른 앱이 받는 자료는 칸 안에</span></p></div>`;
}
function lines4(box) {
  const b = box.querySelector('.b4'), g = b?.querySelector('svg'); if (!b || getComputedStyle(g).display === 'none') return;
  const R = b.getBoundingClientRect(), at = id => { const r = b.querySelector(`[data-nt="${id}"]`).getBoundingClientRect(); return { l: r.left - R.left, r: r.right - R.left, t: r.top - R.top, h: r.height }; }, into = {}, W = ways4();
  W.forEach(w => (into[w.t] = into[w.t] || []).push(w));
  g.innerHTML = Object.entries(into).flatMap(([t, v]) => { const y0 = at(t); return v.sort((a, c) => at(a.f).t - at(c.f).t).map((w, i) => { const p = at(w.f), x1 = p.r, y1 = p.t + p.h / 2, x2 = y0.l, y2 = y0.t + y0.h * (i + 1) / (v.length + 1), c = x2 - Math.min(110, (x2 - x1) / 2); return path4(w.c, `M${x1} ${y1}C${x1 + (x2 - x1) * .35} ${y1} ${c} ${y2} ${x2} ${y2}`); }); }).join('');
}
function matSheet(id) {
  const n = nn[id], dl = $('#sheet'), use = FR.ways.filter(w => w.f === id);
  dl.innerHTML = `<div class="sh"><header><h2>${esc(n.name)}</h2><button data-close aria-label="닫기">닫기</button></header><p class="one">${esc(n.one)}</p>${n.rule ? `<h3>모으는 규칙</h3><ul>${n.rule.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}<h3>쓰는 앱</h3><ul>${use.map(w => `<li><b>${nm(w.t)}</b> ${esc(w.w)}</li>`).join('') || '<li>아직 없음</li>'}</ul>${(hs9[id]?.checks || []).length ? `<h3>자료마다의 상태</h3><ul>${hs9[id].checks.map(c => `<li>${esc(c.why)}</li>`).join('')}</ul>` : ''}</div>`;
  dl.showModal();
}
function brief9() { // 첫 화면에서 뷰와 방금 바뀐 것을 바로 본다
  const M = X.macro, c = X.feed.filter(x => x.big && x.kind !== '점검' && !(FR && (x.kind === '보고' || fold.has(x.id) || /→.*(다시 맞음|코드에서 사라짐)$/.test(x.what)))).slice(0, FR && mode === 'h' ? 9 : 4), vw = vlog().find(r => Date.now() - new Date(r.at || r.day) < 3 * 864e5), vp = vw && vpart(vw.key).p;
  return `${M?.line ? `<button class="vw" data-go2="macro"><b>매크로 뷰${vw ? `<em>${mdS(vw.day)} 바뀜</em>` : ''}</b><span>${esc(M.line)}</span>${vp ? `<span class="vc">${vmove(vw)} ${esc(vp.t)}</span>` : ''}</button>` : ''}${c.length ? `<div class="jc"><b>방금 바뀐 것</b><button data-go2="log">모두 보기</button><ul>${c.map(x => `<li><time>${hm(x.at)}</time><span>${String(x.line || x.what).startsWith(nn[x.id]?.name || nmx(x.id)) ? '' : `<b>${nmx(x.id)}</b> `}${esc(x.line || x.what)}</span></li>`).join('')}</ul></div>` : ''}`;
}
function spread(box) { // 문제가 난 곳의 자료를 곧바로 받아 쓰는 앱
  IS.filter(x => x.lv !== '지켜봄').forEach(x => (FR && state.view === 'now' ? hit4(x.id).on.map(t => ({ t })) : X.edges.filter(e => e.f === x.id && ['답', '문', '회의'].includes(e.r) && !e.back)).forEach(e => {
    const b = box.querySelector(`[data-nt="${e.t}"]`); if (!b || b.matches('.s-bad,.s-late')) return;
    if (x.lv === '급함') { b.classList.remove('hit2'); b.classList.add('hit'); } else if (!b.matches('.hit')) b.classList.add('hit2'); const s9 = b.querySelector('strong'); if (!s9) b.insertAdjacentHTML('beforeend', '<strong>영향</strong>'); else if (s9.textContent === '대기') s9.textContent = '대기, 영향 받음';
  }));
}
/* app.js가 1분마다 새 상태를 넘긴다. 못 받아도 불러서 멈춘 것을 드러낸다 */
window.MAPLIVE = (h, off) => { cut = !!off; take(h !== undefined ? h : hp); if (live()) { const m = $('#map'), y = m.scrollTop; render(); m.scrollTop = y; } else warn(); };
const lost = X.edges.filter(e => e.r !== '끊김' && e.st !== 'ok').length, unk = lost ? ['maybe', 'q'] : [];
let state = { view: 'now', app: null, line: null, seg: 0 };
const VIEWS = [['now', '지금'], ...(X.macro ? [['macro', '매크로 뷰']] : []), ...(X.feed.length ? [['log', '바뀐 것']] : []), ['loop', '한 바퀴'], ['way', '자료 길'], ['life', '정보의 일생'], ['acct', '앱'], ['sched', '판단'], ['rule', '규칙'], ['hole', '끊긴 곳'], ['more', '더 보기'], ...(FR ? [['old', '옛 앱']] : [])];
const NEWV = ['now', 'macro', 'log', 'old'], OLDV = () => FR && (state.app != null || !NEWV.includes(state.view) || state.view === 'old');   // 옛 앱의 화면들은 지우지 않고 '옛 앱' 안에 접어 둔다
function render() {
  const W = innerWidth, H = innerHeight;
  mode = W < 600 ? 'p' : W / H < 1.12 ? 'v' : 'h';
  document.body.className = { p: 'phone', v: 'tall', h: '' }[mode];
  const u = mode === 'h' ? Math.min(Math.max(Math.min(W / 1376, H / 945 * Math.min(Math.max(W / H / 1.456, 1), 1.2)), .74), 1.4) : 1;
  document.documentElement.style.setProperty('--u', u);
  K = Math.max(1, $('#probe').getBoundingClientRect().height / 100);
  const f = mode === 'h' ? Math.max(15, 18 * u) : mode === 'v' ? 17 : 16;
  const map = $('#map'), more = $('#more'); map.style.height = map.style.fontSize = ''; more.innerHTML = ''; map.innerHTML = ''; map.className = '';
  document.querySelectorAll('.sum,#app>h2').forEach(e => e.remove());
  $('#nav').innerHTML = VIEWS.filter(([k]) => !FR || OLDV() || NEWV.includes(k)).map(([k, n]) => `<button data-go2="${k}" ${state.view === k && state.app == null ? 'aria-current="page"' : ''}>${n}</button>`).join('') + (state.app != null ? `<button data-go="-1" aria-label="앞 앱">‹</button><button data-go="1" aria-label="다음 앱">›</button>` : '');
  const say = (h1, sub) => { $('#h1').innerHTML = h1; $('#sub').innerHTML = sub; }, html = fn => { map.className = 'txt'; key([]); map.style.fontSize = ''; fn(map); map.scrollTop = 0; map.querySelectorAll('table').forEach(t => { const H1 = [...t.querySelectorAll('thead th')].map(x => x.textContent); t.querySelectorAll('tbody tr').forEach(r => [...r.children].forEach((d, i) => { if (H1[i] && d.tagName === 'TD') d.dataset.k = H1[i]; })); }); if (mode === 'h') for (let s = parseFloat(getComputedStyle(map).fontSize); map.scrollHeight > map.clientHeight + 1 && s > 15;) map.style.fontSize = (s -= .5) + 'px'; };
  warn();
  if (state.app != null) {
    const a = A[state.app], me = `앱 ${a.no} ${a.full}`, s = X.seats.find(s => s[0] === a.id), hs = D.holes.filter(h => h.to === a.id && !h.soft);
    say(`${no(a.no)}${esc(a.full)}${bad(a.id)}`, `${esc(a.does)}? ${a.now?.a ? `<b>지금 답: ${esc(a.now.a)}</b>` : ''}`);
    more.innerHTML = `<dl><div><dt>언제</dt><dd>${esc(s ? s[1] : (a.judge || [])[0])}</dd></div><div><dt>누가 정하나</dt><dd>${esc(s ? s[3] : (a.judge || [])[1])}</dd></div><div><dt>기준</dt><dd>${esc(s ? s[4] : (a.judge || [])[2])}</dd></div><div><dt>멈추면 함께 흔들리는 앱</dt><dd>${a.all.length ? a.all.map(i => esc(nn[i].short)).join(', ') : '없음'}</dd></div></dl>`
      + hs.slice(0, 2).map(h => `<p><b>끊${h.no} ${esc(h.t)}.</b> ${esc(h.fix)}.</p>`).join('') + `<p class="news"><b>이 앱에 걸린 바뀐 것</b> ${(nn[a.id].news || []).slice(0, 2).map(h => `${h.at.slice(5, 16).replace('T', ' ')} ${h.id === a.id ? '' : esc(nn[h.id]?.short || nn[h.id]?.name || h.id) + ': '}${esc(h.what)}`).join(' / ') || '아직 없음'}</p><button class="deep" data-deep>자세한 로직과 근거 보기</button>`;
    const ks = ['via']; if (D.mats.some((_, m) => cell[a.i][m]?.thin)) ks.push('thin'); if ((a.cut || []).some(c => !cell[a.i][c.m])) ks.push('stop', 'fix');
    key(ks); if (mode === 'p') map.style.height = '10px'; flows(map, a, f);
  } else if (state.view === 'old') { const oa = A.filter(a => fold.has(a.id)).length; say(`접어 둔 옛 칸 ${fold.size}개`, `앱 ${oa}개${fold.size > oa ? `와 채점, 기억 칸 ${fold.size - oa}개` : ''}입니다. 켜진 앱만 첫 화면에 두면서 접어 두었습니다. 지우지 않았고, 설명은 다시 켤 때 맞춥니다.`); key([]); map.className = 'txt'; nowView(map);
  } else if (state.view === 'now') {
    const b = cnt('고장'), l = cnt('늦음'), un = cnt('모름'), of = cnt('쉼'), ys = IS.filter(x => x.you).length, sv = IS.find(x => x.id === 'server' && x.lv !== '지켜봄');
    say(!fresh ? (cut ? '<span class="red">연결이 끊겨 지금 상태를 알 수 없습니다</span>' : hp ? `<span class="red">${hm(hp.at)} 뒤로 갱신이 멈췄습니다</span>` : '고장 감시 상태를 받지 못했습니다') : b || l ? [sv && (sv.lv === '급함' ? '<span class="red">서버 문제</span>' : '서버 문제'), b && `<span class="red">고장 ${b}곳</span>`, l && `늦음 ${l}곳`].filter(Boolean).join(', ') : IS.some(x => x.lv !== '지켜봄') ? `문제 ${IS.filter(x => x.lv !== '지켜봄').length}건` : of && FR ? `${runs()}곳 대기, ${of}곳 쉼${FR.apps.some(a => a.new) ? `, ${FR.apps.filter(a => a.new).length}곳은 만들기 전` : ''}` : of ? (runs() ? `${of}곳은 쉬고, ${runs()}곳은 정상입니다` : `${of}곳이 쉬고 있습니다`) : un ? `확인한 ${runs()}곳은 정상입니다` : WT?.missing ? `앱은 정상, 아직 반영 안 됨 ${WT.missing}건` : WT?.off ? '앱은 정상, 노선도 만들기 멈춤' : '모두 정상입니다',
      `${ys ? `<b>석스님이 하실 일 ${ys}가지.</b> ` : ''}${fresh && of ? `${FR ? '쉬는 곳은 일부러 멈춘 곳입니다.' : `금융 앱을 다시 만들려고 ${of}곳을 일부러 멈췄습니다.`} ${un ? `${noSt()} ${un}곳은 상태를 알 수 없습니다. ` : ''}${hm(hp.at)}에 확인했고, ${FR ? '1분마다 스스로 바뀝니다. 대기는 켜져 있고 다음 시각을 기다린다는 뜻입니다.' : '칸의 시각은 마지막으로 돈 때입니다.'}` : fresh ? `${hm(hp.at)}에 확인했습니다. 1분마다 스스로 바뀌고, 칸의 시각은 마지막으로 돈 때입니다.${un ? ` 상태를 받지 못한 곳 ${un}곳.` : ''}` : '고장이 없다는 뜻이 아닙니다. 다시 받아지면 저절로 바뀝니다.'}${!FR && wSay() ? ' ' + wSay() : ''}${old() > .75 ? ` <b>노선도의 다른 화면은 ${hm(X.built)} 내용입니다.</b>` : ''}`);
    key([]); map.className = 'txt'; nowView(map);
  } else if (state.view === 'macro' && state.seg === 1 && hasHow()) { const n = (X.macro.how || []).reduce((n, g) => n + undone(g), 0); say('뷰를 만들고 바꾸는 법', `빈 점은 아직 돌지 않은 단계입니다.${n ? ` <b>정하지 않은 조건 ${n}개는 점선 안에 있습니다.</b>` : ''}`); html(macroView);
  } else if (state.view === 'macro') { say('우리의 매크로 뷰', `${vbtn()}${X.macro.live ? '' : `<b>${esc(X.macro.state || '초안')}.</b> `}이 방향에서 회사를 고릅니다. 방향을 누르면 근거가 모두 나옵니다.`); html(macroView);
  } else if (state.view === 'log') { const t = X.feed.filter(x => x.big && x.kind !== '점검' && today(x.at)); say(`오늘 큰 변화 ${t.length}건`, `로직, 추천, 뷰, 화면, 고장과 점검을 일어난 순서로 남깁니다. ${hm(X.built)}까지 모았습니다.${wSay() ? ' ' + wSay() : ''}`); html(logView);
  } else if (state.view === 'loop') {
    say(`매일 판단, 바꾼 로직 ${D.test.live}개`, `금융 앱 ${A.length}개가 자료를 읽고, 판단하고, 스스로 고칩니다.${D.test.live ? '' : ' 빈 길은 아직 지나간 것이 없습니다.'}${X.macro && !X.macro.live ? ` 맨 앞의 매크로 뷰는 ${X.macro.axes.length ? '초안' : '만드는 중'}입니다.` : ''}${lost ? ` <b>확인 못 한 연결 ${lost}곳.</b>` : ''}`);
    key(['stop', 'fix', ...unk]);
    if (mode !== 'h') more.innerHTML = `<div class="holes">${holes(mode === 'v' ? 2 : 6)}</div>`;
    loop(map, f);
  } else if (state.view === 'way') {
    const l = state.line != null ? line[state.line] : null, g = by('ok'), th = by('thin'), ct = by('cut');
    const names = v => v.map(x => esc(x.n)).join(', ');
    if (!l) say(th.some(x => x.m === 0) ? '글은 요약으로만 계좌에 닿습니다' : `${NUM[N]} 중 ${NUM[g.length]}${jong(NUM[g.length]) ? "이" : "가"} 계좌에 닿습니다`, `${th.length ? `<b>${names(th)}</b>${jong(th[th.length - 1].n) ? '은' : '는'} 요약이나 신호만 전해집니다.` : ''}${ct.length ? ` <b>${names(ct)}</b>${jong(ct[ct.length - 1].n) ? '은' : '는'} 계좌에 닿지 않습니다.` : ''}${lost ? ` <b>확인 못 한 연결 ${lost}곳.</b>` : ''}`);
    else say(`${esc(l.n)}: ${l.reach === 'cut' ? `${A[l.end].full}에서 끊깁니다` : l.reach === 'ok' ? `앱 ${l.col.length}곳에 쓰입니다` : `${A[l.full].full}까지만 제대로 갑니다`}`, `쓰는 앱: ${l.col.filter(i => !cell[i][l.m].thin).map(i => A[i].n).join(', ')}.${l.col.some(i => cell[i][l.m].thin) ? ` 약하게 닿는 앱: ${l.col.filter(i => cell[i][l.m].thin).map(i => A[i].n).join(', ')}.` : ''}`);
    key(['direct', 'via', 'show', 'none', 'thin', 'stop', 'fix', 'half', ...unk]);
    if (mode === 'p') {
      const s = document.createElement('section'); s.className = 'sum'; s.style.height = Math.max(330, Math.min(400, H - $('header').offsetHeight - 24)) + 'px'; map.before(s);
      routes(s, stageCols(), { flip: false, f: 15, on: state.line, plain: true });
      map.className = 'txt'; map.innerHTML = l ? stops(l) : '<p class="cap">자료를 누르면 그 자료가 지나는 앱이 차례로 나옵니다.</p>'; s.scrollIntoView({ block: 'nearest' });
    } else routes(map, appCols(), { flip: mode !== 'h', f, on: state.line });
  } else if (state.view === 'life') {
    say('정보 하나가 추천에 닿기까지', state.seg === 0 ? `${X.life.day}에 실제로 들어온 글입니다. 오른쪽은 단계마다 무엇으로 확인했는지입니다.` : state.seg === 1 ? `${X.life.day}에 앱에 실린 소식 하나를 처음부터 끝까지 따라갔습니다.` : '노란 표시는 확인이 약하거나 없는 단계입니다. 쓰이는 곳은 주된 앱만 적었고, 전체는 자료 길에 있습니다.'); html(lifeView);
  } else if (state.view === 'acct') { say(`앱 ${A.length}개의 지금 답과 중요도`, '중요도는 그 앱이 멈추면 판단이 함께 흔들리는 앱의 수입니다. 누르면 들어오고 나가는 길이 열립니다.'); html(appsView); }
  else if (state.view === 'sched') { const none = Object.values(nn).filter(n => n.kind === 'app' && !X.seats.some(s => s[0] === n.id)).map(n => n.short).join(', '), T = [['언제, 누가, 무엇을 보고 정하나', '<i class="dot"></i>프로그램이 정함 &nbsp; <i class="dot ai"></i>AI가 함께 정함. 페이블·오퍼스는 클로드, 아스트라는 GPT, 네온은 제미나이입니다. ' + none + '은 판단하지 않고 자료를 보여 주는 앱이라 뺐습니다.'], ['회의를 여는 신호는 프로그램이 봅니다', esc(X.sig.when) + ' 사고파는 결정은 하지 않습니다.'], ['코드는 셈하고, AI는 판단합니다', '빠르고 정확해야 하는 일은 코드가, 읽고 가려야 하는 일은 AI가 맡습니다.'], ['코드와 AI의 몫을 바꿀 곳', '번호로 말씀하시면 그곳부터 고칩니다.']][state.seg]; say(...T); html(seatView); }
  else if (state.view === 'rule' && X.plan && !state.seg) { const S = X.plan.sum; S.bad ? say('시험한 후보의 수를 지금은 알 수 없습니다', `<b>${esc(S.bad)}.</b> 앱을 누르면 읽을 수 있는 기록까지는 나옵니다.`) : say(`후보 ${S.live}가지가 지금 방법과 겨룹니다`, `지금까지 ${S.tried}가지를 과거 자료로 시험해 ${S.passed}가지가 넘었고, ${S.waiting}가지가 시험을 기다립니다.${S.late ? ` <b>늦은 일 ${S.late}건.</b>` : ''} 앱을 누르면 찾는 곳부터 되돌리는 조건까지 나옵니다.`); html(ruleView); }
  else if (state.view === 'rule') { say('로직은 다섯 단계를 넘어야 바뀝니다', D.test.live ? `채점으로 바뀐 로직은 ${D.test.live}개입니다.` : '지금은 네 번째 단계입니다. 결과가 모이는 중이라 채점으로 바뀐 로직은 아직 없습니다.'); html(ruleView); }
  else if (state.view === 'hole') { say(state.seg ? `이어졌지만 약한 곳 ${weaks().length}개` : `끊긴 곳 ${D.holes.length}개`, '번호로 말씀하시면 그곳부터 고칩니다.'); html(holeView); }
  else { say('세부 규칙과 기록', '시장 방향을 말하는 일곱 곳, 자료가 부딪칠 때의 규칙, 보는 순서, 바뀐 로직입니다.'); html(moreView); }
}
const hash = () => state.app != null ? 'a' + A[state.app].no : state.line != null ? 'l' + (state.line + 1) : state.view + (state.seg ? state.seg : '');
document.addEventListener('click', e => {
  if (e.target.id === 'sheet') return e.target.close();
  const b = e.target.closest('button,tr[data-app]'); if (!b) return; const d = b.dataset, dl = $('#sheet'); if (d.axis) return axisSheet(d.axis); if (d.how) return howSheet(d.how); if ('differ' in d) return differSheet(); if ('miss' in d) return missSheet();
  if ('close' in d) return dl.close();
  if ('deep' in d) return sheet(A[state.app]); if (d.sheet) return sheet(A[nn[d.sheet].idx]); if (d.mat) return matSheet(d.mat);
  if ('home' in d) state = { view: 'acct', app: null, line: null, seg: 0 };
  else if (d.seg != null) state = { ...state, seg: +d.seg, pick: 0 };
  else if (d.pick != null) state = { ...state, pick: +d.pick };
  else if (d.go2) { const [v, x] = d.go2.split(':'); state = v === 'app' ? { view: 'way', app: nn[x].idx, line: null, seg: 0 } : { view: v, app: null, line: null, seg: +x || 0 }; }
  else if (d.app != null) state = { view: 'way', app: +d.app, line: null, seg: 0 };
  else if (d.go) state = { ...state, app: (state.app + +d.go + A.length) % A.length };
  else if (d.line != null) state = { view: 'way', app: null, line: state.app == null && state.line === +d.line ? null : +d.line, seg: 0 };
  else return;
  if (dl.open) dl.close();
  if ('#' + hash() !== location.hash) history.pushState(null, '', '#' + hash()); render(); if (mode === 'p') scrollTo(0, 0);
});
document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('tr[data-app]')) e.target.click(); });
const read = () => {
  const h = location.hash.slice(1), hm = h.match(/^([al])(\d+)$/), hv = h.match(/^([a-z]+)(\d*)$/); state = { view: 'now', app: null, line: null, seg: 0 };
  if (hm) { state.view = 'way'; const k = hm[1] === 'a' ? A.findIndex(a => a.no === +hm[2]) : +hm[2] - 1; if (k >= 0 && k < (hm[1] === 'a' ? A.length : N)) state[hm[1] === 'a' ? 'app' : 'line'] = k; } else if (hv && VIEWS.some(v => v[0] === hv[1])) { state.view = hv[1]; state.seg = +hv[2] || 0; }
};
read(); addEventListener('popstate', () => { if ($('#sheet').open) $('#sheet').close(); read(); render(); });
let tm; addEventListener('resize', () => { clearTimeout(tm); tm = setTimeout(render, 80); });
render(); getWatch(); setInterval(getWatch, 3e5); document.addEventListener('visibilitychange', () => { if (!document.hidden) getWatch(); });
new ResizeObserver(() => { clearTimeout(tm); tm = setTimeout(render, 30); }).observe($('#probe'));
};
