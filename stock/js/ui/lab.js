// 전략 실험실·노후 설계 새 화면이 함께 쓰는 그림(SVG)과 서랍
import { APP_VERSION } from '../version.js';
import { $, $$, el } from './dom.js';
import { esc, fmtMoney, fmtMoneyShort } from './format.js';

export const NEW_UI = () => { const c = document.documentElement.classList; return c.contains('only-lab') || c.contains('only-retire'); };
export const C = { me: '#5b34d1', mkt: '#666b72', alt: '#b84e00', altf: '#ee8a2c', good: '#0c6b36', mid: '#8a5800', bad: '#c4262e', line: '#ddd7ee', t1: '#1b1530', t2: '#4b4560', t3: '#686279', s2: '#e8e1fb', pen: '#a9a3bb' };
/** 0.123 → 12.3% (마이너스는 U+2212) */
export const P = (v, d = 1) => (v == null || !isFinite(v) ? '–' : `${v < -5e-5 ? '−' : ''}${Math.abs(v * 100).toFixed(d)}%`);
/** 화면에 쓰는 금액: 5,782만원 · 1억 2,000만원 · $3.4만 */
export const won = (v, cur = 'KRW') => { if (cur === 'USD' && Math.abs(v) < 1e6) return fmtMoney(Math.round(v), cur); const t = fmtMoneyShort(v, cur); return cur === 'KRW' && !/원$/.test(t) && t !== '–' ? `${t}원` : t; };
/** 원화를 만원 자리까지: 4억 9,158만원 */
export const wonF = (v) => { const a = Math.round(Math.abs(v) / 1e4), e = Math.floor(a / 1e4), m = a % 1e4; if (!a) return Math.abs(v) >= 1 ? `${Math.round(v).toLocaleString('ko-KR')}원` : '0원'; return `${v < 0 ? '−' : ''}${[e ? `${e.toLocaleString('ko-KR')}억` : '', m ? `${m.toLocaleString('ko-KR')}만` : ''].filter(Boolean).join(' ')}원`; };
/** 숫자와 조사가 줄 끝에서 떨어지지 않게 */
export const keep = (s) => s.replace(/%(?=[가-힣])/g, '%\u2060');
export const isNarrow = () => matchMedia('(max-width: 640px)').matches;

export function nice(lo, hi, k = 5) {
  const span = hi - lo || 1, raw = span / k, m = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((x) => x * m).find((x) => x >= raw - 1e-12) || 10 * m;
  const out = [];
  for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-6; v += step) out.push(+v.toPrecision(12));
  return out;
}
/** 이름표가 겹치지 않게 아래위로 벌리기: [{y}] → y를 고침 */
export function spread(a, gap, lo, hi) {
  a.sort((p, q) => p.y - q.y);
  for (let i = 1; i < a.length; i++) if (a[i].y - a[i - 1].y < gap) a[i].y = a[i - 1].y + gap;
  const over = a.length ? a[a.length - 1].y - hi : 0;
  if (over > 0) { a[a.length - 1].y -= over; for (let i = a.length - 2; i >= 0; i--) if (a[i + 1].y - a[i].y < gap) a[i].y = a[i + 1].y - gap; }
  if (a.length && a[0].y < lo) { a[0].y = lo; for (let i = 1; i < a.length; i++) if (a[i].y - a[i - 1].y < gap) a[i].y = a[i - 1].y + gap; }
  return a;
}
export const tx = (x, y, s, o = {}) => `<text x="${(+x).toFixed(1)}" y="${(+y).toFixed(1)}" text-anchor="${o.a || 'start'}"${o.c ? ` style="fill:${o.c}"` : ''} class="${o.k || ''}"${o.x ? ' data-x' : ''}>${esc(s)}</text>`;
const N = (v) => (Math.round(v * 10) / 10).toString();

const live = new Map(); // 그린 칸 → 다시 그리는 함수(창 크기가 바뀔 때)
/** 칸 크기에 맞춰 SVG를 그린다. draw(W, H) → svg 안쪽 문자열 */
export function svgIn(box, draw, label = '') {
  const paint = () => {
    const W = box.clientWidth, H = box.clientHeight;
    if (W < 40 || H < 40) return;
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">${draw(W, H)}</svg>`;
    tidy(box); backing(box);
    box._after?.(W, H);
  };
  box._after = null;
  live.set(box, paint);
  paint();
  return paint;
}
let rz;
window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { for (const [b, f] of live) { if (!b.isConnected) live.delete(b); else f(); } }, 80); });
/** 가로 눈금 글이 겹치면 뒤엣것을 숨김 */
function tidy(box) {
  let right = -1e9;
  $$('text[data-x]', box).map((t) => ({ t, r: t.getBBox() })).sort((a, b) => a.r.x - b.r.x).forEach(({ t, r }) => { if (r.x < right + 10) t.remove(); else right = r.x + r.width; });
}

/**
 * 선 그래프
 * o = { series: [{ d: [[x, y]…], c, w, dash, name, val, area, z }], xt: [[x, 글]], yf: 눈금 글, y0, y1, right: 오른쪽 이름표 폭,
 *       fill: [i, j] 두 선 사이, bands: [{x0, x1, c, t}], marks: [{x, y, t, c, a}], hx: 짚을 때 붙을 x 목록, tip: (x) → html, label }
 */
export function plot(box, o) {
  let G = null;
  const draw = (W, H) => {
    const narrow = W < 560;
    const ser = o.series.filter((s) => s.d?.length);
    const all = ser.flatMap((s) => s.d.map((p) => p[1])).filter(isFinite);
    let y0 = o.y0 ?? Math.min(...all), y1 = o.y1 ?? Math.max(...all);
    if (y1 - y0 < 1e-9) y1 = y0 + 1;
    const x0 = o.x0 ?? Math.min(...ser.map((s) => s.d[0][0])), x1 = o.x1 ?? Math.max(...ser.map((s) => s.d[s.d.length - 1][0]));
    const ticks = nice(y0, y1, H < 300 ? 3 : 4);
    const lw = Math.max(...ticks.map((t) => o.yf(t).length)) * 8.6 + 10;
    const R = narrow ? Math.min(o.right || 12, 100) : (o.right || 12);
    const L = Math.min(lw, 104), T = o.top ?? 18, B = H - 28;
    const X = (v) => L + ((v - x0) / (x1 - x0 || 1)) * (W - L - R), Y = (v) => B - ((v - y0) / (y1 - y0)) * (B - T);
    G = { L, R, T, B, W, X, x0, x1 };
    let s = '';
    for (const b of o.bands || []) { const a = X(Math.max(x0, b.x0)), z = X(Math.min(x1, b.x1)); if (z > a) { s += `<rect x="${N(a)}" y="${T}" width="${N(z - a)}" height="${N(B - T)}" fill="${b.c}"/>`; if (b.t && z - a > b.t.length * 11) s += tx((a + z) / 2, T + 18, b.t, { a: 'middle', c: b.tc || C.t2 }); } }
    for (const t of ticks) s += `<line x1="${L}" x2="${W - R}" y1="${N(Y(t))}" y2="${N(Y(t))}" stroke="${t === 0 && y0 < 0 ? C.t3 : C.line}"/>` + tx(L - 8, Y(t) + 5, o.yf(t), { a: 'end' });
    for (const [v, t] of o.xt || []) if (v >= x0 && v <= x1) s += tx(X(v), H - 6, t, { a: X(v) < L + 20 ? 'start' : X(v) > W - R - 20 ? 'end' : 'middle', x: 1 });
    const path = (d) => d.map((p, i) => `${i && d[i - 1][1] != null && isFinite(d[i - 1][1]) ? 'L' : 'M'}${N(X(p[0]))} ${N(Y(p[1]))}`).join('');
    if (o.fill) { const a = o.series[o.fill[0]].d, b = o.series[o.fill[1]].d; if (a?.length && b?.length) s += `<path d="${path(a)}${[...b].reverse().map((p) => `L${N(X(p[0]))} ${N(Y(p[1]))}`).join('')}Z" fill="${o.fillc || C.me}" opacity=".2"/>`; }
    for (const q of ser) {
      if (q.area) s += `<path d="${path(q.d)}L${N(X(q.d[q.d.length - 1][0]))} ${N(Y(Math.max(y0, 0)))}L${N(X(q.d[0][0]))} ${N(Y(Math.max(y0, 0)))}Z" fill="${q.c}" opacity="${q.area}"/>`;
      if (q.w !== 0) s += `<path d="${path(q.d)}" fill="none" stroke="${q.c}" stroke-width="${q.w || 2}" stroke-linejoin="round" stroke-linecap="round"${q.dash ? ` stroke-dasharray="${q.dash}"` : ''}/>`;
    }
    for (const m of o.marks || []) {
      const mx = X(m.x), my = Y(m.y), w = m.t ? m.t.length * 12 : 0;
      s += `<circle cx="${N(mx)}" cy="${N(my)}" r="6" fill="#fff" stroke="${m.c || C.me}" stroke-width="3"/>`;
      if (m.t && m.side) { const lf = mx + 14 + w > W - R; s += tx(mx + (lf ? -14 : 14), my + 5, m.t, { a: lf ? 'end' : 'start', c: m.c || C.me, k: 'b halo' }); } else if (m.t) { const a = m.a || (mx + w / 2 > W - R ? 'end' : mx - w / 2 < L ? 'start' : 'middle'); s += tx(mx + (a === 'start' ? 4 : a === 'end' ? -4 : 0), my + (m.dy ?? -14), m.t, { a, c: m.c || C.me, k: 'b' }); }
    }
    if (o.extra) s += o.extra(X, Y, { L, R, T, B, W, H });
    // 오른쪽 이름표
    const lb = ser.filter((q) => q.name && (o.right || 0) > 40).map((q) => ({ y: Y(q.d[q.d.length - 1][1]), q }));
    spread(lb, narrow || lb.every((l) => !l.q.val) ? 38 : 42, T + 12, B - 22).forEach(({ y, q }) => { const lx = W - R + 10; s += tx(lx, y + 3, q.name, { c: q.c }) + (q.val ? tx(lx, y + 22, q.val, { c: q.c, k: 'b' }) : ''); });
    return s;
  };
  svgIn(box, draw, o.label);
  if (o.tip) scrub(box, () => G, o);
}
/** 손가락·마우스로 짚은 곳의 값 */
function scrub(box, geo, o) {
  const xs = o.hx || o.series[0].d.map((p) => p[0]);
  const off = () => { $$('.tip, .hair', box).forEach((x) => x.remove()); };
  const move = (e) => {
    const G = geo(); if (!G) return;
    const px = e.clientX - box.getBoundingClientRect().left;
    if (px < G.L - 10 || px > G.W - G.R + 10) { off(); return; }
    const v = G.x0 + ((px - G.L) / (G.W - G.L - G.R)) * (G.x1 - G.x0);
    let k = 0; for (let i = 1; i < xs.length; i++) if (Math.abs(xs[i] - v) < Math.abs(xs[k] - v)) k = i;
    off();
    const html = o.tip(xs[k], k); if (!html) return;
    const x = G.X(xs[k]);
    box.append(el(`<i class="hair" style="left:${x}px;top:${G.T}px;height:${G.B - G.T}px"></i>`));
    const t = el(`<div class="tip">${html}</div>`); box.append(t);
    t.style.left = `${Math.max(0, Math.min(G.W - t.offsetWidth, x > G.W / 2 ? x - t.offsetWidth - 12 : x + 12))}px`;
  };
  box.onpointermove = move; box.onpointerdown = move; box.onpointerleave = off;
}
export function clearChart(box, html, kind = 'wait') { live.delete(box); box.onpointermove = box.onpointerdown = box.onpointerleave = null; box.innerHTML = `<div class="${kind}">${html}</div>`; }

// ------------------------------------------------------------------ 서랍
let openD = null;
/** 화면(view) 안에 서랍을 하나 만든다. body: 문자열 또는 노드. 반환 {root, open, close} */
export function drawer(host, { id, title, wide = false, body = '', onClose = null, onOpen = null }) {
  const d = el(`<section class="dw${wide ? ' wide' : ''}" id="${id}" role="dialog" aria-modal="true" aria-label="${esc(title)}" hidden><div class="dwh"><h2>${esc(title)}</h2><button class="nxb line" type="button" data-x>닫기</button></div><div class="dwc"></div></section>`);
  const back = el('<div class="dwb" hidden></div>');
  const c = $('.dwc', d);
  if (typeof body === 'string') c.innerHTML = body; else c.append(body);
  host.append(back, d);
  let prev = null;
  const api = {
    root: d, body: c, title: (t) => { $('.dwh h2', d).textContent = t; },
    open(focus) { if (openD && openD !== api) openD.close(); prev = document.activeElement; openD = api; d.hidden = back.hidden = false; document.body.style.overflow = 'hidden'; d.scrollTop = 0; onOpen?.(); let t = focus && $(focus, d); t = t?.closest('.field') || t; if (t) t.scrollIntoView({ block: 'start' }); if (t) d.scrollTop = Math.max(0, d.scrollTop - 84); $('[data-x]', d).focus({ preventScroll: true }); },
    close(silent) { if (d.hidden) return; d.hidden = back.hidden = true; document.body.style.overflow = ''; openD = null; if (silent !== true) onClose?.(); prev?.isConnected && prev.focus({ preventScroll: true }); },
  };
  back.onclick = api.close; $('[data-x]', d).onclick = api.close;
  return api;
}
document.addEventListener('keydown', (e) => {
  if (!openD || document.querySelector('.overlay, .pop')) return;
  if (e.key === 'Escape') openD.close();
  if (e.key === 'Tab') {
    const f = $$('button, [href], input, select, textarea, summary', openD.root).filter((x) => !x.disabled && x.offsetParent);
    if (!f.length) return;
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  }
});
export const closeDrawer = () => openD?.close(true);

// ------------------------------------------------------------------ 노후 설계 눈금
/** defs: [{k, name, lo, hi, step, fmt}] → {set(값들, 기준값들, 도움말들)} */
export function sliders(host, defs, { input, fit }) {
  host.innerHTML = defs.map((d) => `<div class="s" data-s="${d.k}"><label for="sl-${host.id}-${d.k}"><span>${d.name}</span><output></output></label><input type="range" id="sl-${host.id}-${d.k}" min="${d.lo}" max="${d.hi}" step="${d.step}">${fit ? '<div class="hint"></div>' : ''}</div>`).join('');
  const row = (k) => $(`[data-s="${k}"]`, host);
  for (const d of defs) $('input', row(d.k)).oninput = (e) => input(d.k, +e.target.value);
  return {
    set(v, base, hints = {}) {
      for (const d of defs) {
        const r = row(d.k), i = $('input', r), lo = Math.min(d.lo, v[d.k], base[d.k]), hi = Math.max(d.hi, v[d.k], base[d.k]);
        i.min = lo; i.max = hi; if (document.activeElement !== i || Math.abs(+i.value - v[d.k]) > d.step) i.value = v[d.k];
        i.style.setProperty('--p', `${((v[d.k] - lo) / (hi - lo || 1)) * 100}%`); i.setAttribute('aria-valuetext', d.fmt(v[d.k]));
        $('output', r).textContent = d.fmt(v[d.k]); r.classList.toggle('ch', Math.abs(v[d.k] - base[d.k]) > 1e-9);
        if (fit) { const h = $('.hint', r), x = hints[d.k] || {}; h.innerHTML = `<span>${x.t || ''}</span>${x.fit != null ? `<button class="fit" type="button">맞추기</button>` : ''}`; if (x.fit != null) $('.fit', h).onclick = () => fit(d.k, x.fit); }
      }
    },
  };
}
window.addEventListener('hashchange', closeDrawer);

/** 점이 많은 그림에서 .bk 글자 뒤에 바탕색을 깐다 */
/** 화면 맨 아래 버전. 새 버전 안내와 새로고침 단추는 app.js의 #appVer가 따로 띄운다 */
export const verText = () => ` · 버전 ${APP_VERSION}`;
/** 좁은 화면의 작은 설명 글은 낱말 가운데에서 끊기지 않게 정렬 맞춤을 끈다 */
export const soft = () => (isNarrow() ? ' data-textfit="off"' : '');
function backing(box) {
  $$('text.bk', box).forEach((t) => { const b = t.getBBox(), r = document.createElementNS('http://www.w3.org/2000/svg', 'rect'); for (const [k, v] of Object.entries({ x: b.x - 4, y: b.y, width: b.width + 8, height: b.height, fill: C.s1 || '#f6f3fe', opacity: 0.9 })) r.setAttribute(k, v); t.before(r); });
}
