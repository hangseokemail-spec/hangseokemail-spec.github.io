/* 화면 한 장에서 글자가 겹치거나 잘리거나 갈라진 곳을 찾는다. 페이지 안에서 도는 함수 하나이고 크롬과 사파리 엔진에서 똑같이 돈다.
   돌려주는 것: [{lv:'막음'|'알림', k:종류, a:자리, b:부딪친 자리, t:글, t2:글, px, box:[x,y,w,h]}]
   막음은 배포를 막고, 알림은 목록에만 적는다. 종류와 까닭은 README.md. */
window.__scan = function (opt) {
  opt = opt || {};
  const out = [], VW = innerWidth, VH = innerHeight, CS = new Map(), cs = e => CS.get(e) || (CS.set(e, getComputedStyle(e)), CS.get(e));
  const nm = e => { if (!e || e.nodeType !== 1) return ''; const c = (e.getAttribute('class') || '').trim().split(/\s+/).filter(c => c && !/^(on|sel|active|buy|wait|avoid|sell|hold|up|dn|down|good|bad|ok|no|tf-\S*)$/.test(c)).slice(0, 2).join('.'); return e.tagName.toLowerCase() + (e.id && !/\d/.test(e.id) ? '#' + e.id : '') + (c ? '.' + c : ''); };
  const at = e => { const p = e.parentElement; return (p && p !== document.body && p !== document.documentElement ? nm(p) + '>' : '') + nm(e); };
  const skip = opt.skip ? e => !!e.closest(opt.skip) : () => false;
  const alpha = c => { if (!c || c === 'transparent') return 0; const m = c.match(/^rgba\(.*,\s*([\d.]+)\)$/) || c.match(/\/\s*([\d.]+)\s*\)$/); return m ? +m[1] : 1; };
  /* 뒤집는 카드의 돌아선 면은 눈에 보이지 않는다. 3차원으로 이어진 조상의 회전까지 곱해 앞을 보는지 가른다 */
  const away = e => { if (cs(e).backfaceVisibility !== 'hidden') return false; let m = new DOMMatrix(), a = e; do { const t = cs(a).transform; if (t !== 'none') m = new DOMMatrix(t).multiply(m); a = a.parentElement; } while (a && cs(a).transformStyle === 'preserve-3d'); return m.m33 < 0; };
  const shown = new Map(), vis = e => { if (!e || e === document.documentElement) return true; if (shown.has(e)) return shown.get(e); const s = cs(e); const v = s.display !== 'none' && +s.opacity > .08 && (s.display === 'contents' || s.contentVisibility !== 'hidden') && !away(e) && vis(e.parentElement); shown.set(e, v); return v; };
  const see = e => vis(e) && cs(e).visibility === 'visible' && e.checkVisibility(); // 접힌 details 속은 checkVisibility만 안다
  const X = (a, b) => Math.min(a.r, b.r) - Math.max(a.l, b.l), Y = (a, b) => Math.min(a.b, b.b) - Math.max(a.t, b.t), cut = (a, b) => ({ l: Math.max(a.l, b.l), t: Math.max(a.t, b.t), r: Math.min(a.r, b.r), b: Math.min(a.b, b.b) });
  const R4 = r => ({ l: r.left, t: r.top, r: r.right, b: r.bottom });
  const add = (lv, k, el, t, px, box, el2, t2) => out.push({ lv, k, a: at(el), b: el2 ? at(el2) : '', t: (t || '').trim().replace(/\s+/g, ' ').slice(0, 40), t2: (t2 || '').trim().replace(/\s+/g, ' ').slice(0, 40), px: Math.round(px * 10) / 10, box: box ? [box.l, box.t, box.r - box.l, box.b - box.t].map(Math.round) : null });

  /* 위에 뜬 창이 있으면 그 창만 본다. 뒤에 깔린 화면은 창을 닫은 상태에서 따로 본다 */
  const pops = [...document.querySelectorAll('dialog[open],[aria-modal=true],[role=dialog]')].filter(e => { const r = e.getBoundingClientRect(); return see(e) && r.width > 40 && r.height > 40 && r.right > 0 && r.left < VW && r.bottom > 0 && r.top < VH; });
  const root = pops.length ? pops[pops.length - 1] : document.body;
  const se = document.scrollingElement, oy = e => cs(e).overflowY, hidden = v => /hidden|clip/.test(v), rolls = v => /auto|scroll/.test(v);
  const locked = !!pops.length || hidden(oy(document.documentElement) === 'visible' ? oy(document.body) : oy(document.documentElement)) || se.scrollHeight <= VH + 1;

  /* 글자 한 줄마다 실제로 먹이 닿는 네모. 줄 상자(line-height)가 아니라 글꼴의 획 높이로 잰다 */
  const cv = document.createElement('canvas').getContext('2d'), MC = new Map();
  const ink = (s, str) => { const f = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`, k = f + '|' + str; if (MC.has(k)) return MC.get(k); cv.font = f; const m = cv.measureText(str), v = { A: m.fontBoundingBoxAscent, D: m.fontBoundingBoxDescent, a: m.actualBoundingBoxAscent, d: m.actualBoundingBoxDescent }; MC.set(k, v); return v; };
  /* 조상들이 자르는 테두리. sc: 가장 가까운 스크롤 칸 */
  const CL = new Map(), holder = e => { let a = e.parentElement; while (a && a !== document.body && cs(a).position === 'static' && cs(a).transform === 'none') a = a.parentElement; return a || document.body; };
  const clip = e => {
    if (CL.has(e)) return CL.get(e);
    let v = { box: { l: -1e6, t: -1e6, r: 1e6, b: 1e6 }, in: null, sc: null, fixed: false, by: null, ell: null };
    if (e && e !== document.documentElement && e !== document.body) {
      const s = cs(e), up = s.position === 'fixed' ? { box: { l: 0, t: 0, r: VW, b: VH }, in: null, sc: null, fixed: true, by: 'fixed', ell: null } : clip(s.position === 'absolute' ? holder(e) : e.parentElement);
      v = Object.assign({}, up); if (s.position === 'sticky') v.sticky = e;
      const r = R4(e.getBoundingClientRect()), hx = s.overflowX !== 'visible', hy = s.overflowY !== 'visible';
      if ((hx || hy) && s.display !== 'inline' && !(e instanceof SVGElement && e.tagName !== 'svg')) {
        const bw = n => parseFloat(s['border' + n + 'Width']) || 0, own = { l: hx ? r.l + bw('Left') : -1e6, t: hy ? r.t + bw('Top') : -1e6, r: hx ? r.r - bw('Right') : 1e6, b: hy ? r.b - bw('Bottom') : 1e6 };
        if (rolls(s.overflowY) && e.scrollHeight > e.clientHeight + 1 || rolls(s.overflowX) && e.scrollWidth > e.clientWidth + 1) { v.sc = e; v.in = { l: -1e6, t: -1e6, r: 1e6, b: 1e6 }; v.inBy = null; }
        else if (v.in) { v.in = cut(v.in, own); }
        v.box = cut(v.box, own); v.chain = (up.chain || []).concat([{ e, own, y: s.overflowY, x: s.overflowX, ell: s.textOverflow === 'ellipsis' || s.webkitLineClamp && s.webkitLineClamp !== 'none' }]);
      }
    }
    CL.set(e, v); return v;
  };

  /* 기울거나 돌린 글자: 화면이 돌려주는 네모는 기운 글자를 감싼 큰 칸이라 닿지 않은 글도 겹쳐 보인다(12/29 우르릉 사냥단 제목).
     조상의 회전을 모두 곱해 글자와 함께 기운 네모의 네 귀를 만든다. 돌리지 않은 글과 3차원으로 눕힌 글은 null을 받아 전처럼 잰다 */
  const TN = new Map(), turn = e => {
    if (!e || e.nodeType !== 1) return new DOMMatrix(); if (TN.has(e)) return TN.get(e);
    let m = turn(e.parentElement); const s = cs(e);
    if (s.display !== 'inline' && s.display !== 'contents') {
      const o = /^(?:z )?(-?[\d.]+)deg$/.exec(s.rotate || ''), z = (s.scale || 'none') === 'none' ? null : s.scale.split(' ').map(Number);
      if (m && s.rotate && s.rotate !== 'none') m = o ? m.rotate(+o[1]) : null; if (m && z) m = m.scale(z[0], z[1] ?? z[0]); if (m && s.transform !== 'none') { const t = new DOMMatrix(s.transform); m = t.is2D ? m.multiply(t) : null; }
    }
    TN.set(e, m); return m;
  };
  const tilt = (p, q, s, str) => {
    if (p.localName === 'textPath') return null; const o = p instanceof SVGElement && p.ownerSVGElement, m = o ? turn(o)?.multiply(p.getCTM() || new DOMMatrix()) : turn(p); if (!m || Math.abs(m.b) < .01 * Math.hypot(m.a, m.b) && Math.abs(m.c) < .01 * Math.hypot(m.c, m.d)) return null;
    const f = ink(s, str), h = f.A + f.D, [a, b, c, d] = [m.a, m.b, m.c, m.d].map(Math.abs); if (!(h > 0)) return null;
    const w = a >= b ? (q.width - c * h) / a : (q.height - d * h) / b; if (!(w > 0)) return null; // 네모의 너비에서 글자 높이가 차지한 몫을 빼면 글줄의 길이가 남는다
    const x = (q.left + q.right) / 2, y = (q.top + q.bottom) / 2, at = (u, v) => [x + m.a * u + m.c * v, y + m.b * u + m.d * v], t = f.A - f.a - h / 2, e = f.A + f.d - h / 2;
    return [at(-w / 2, t), at(w / 2, t), at(w / 2, e), at(-w / 2, e)];
  };
  const hull = q => ({ l: Math.min(...q.map(p => p[0])), t: Math.min(...q.map(p => p[1])), r: Math.max(...q.map(p => p[0])), b: Math.max(...q.map(p => p[1])) }), quad = r => [[r.l, r.t], [r.r, r.t], [r.r, r.b], [r.l, r.b]];
  /* 기운 네모 둘이 가장 얕게 파고든 깊이. 어느 한 방향에서라도 떨어져 있으면 0보다 작다 */
  const sink = (P, Q) => { let v = 1e6; for (const K of [P, Q]) for (let i = 0; i < 2; i++) { const x = K[i + 1][0] - K[i][0], y = K[i + 1][1] - K[i][1], n = Math.hypot(x, y) || 1, on = L => L.map(p => (p[0] * x + p[1] * y) / n), a = on(P), b = on(Q); v = Math.min(v, Math.min(Math.max(...a), Math.max(...b)) - Math.max(Math.min(...a), Math.min(...b))); } return v; };
  /* 두 네모가 함께 덮은 자리의 가운데 */
  const mid = (P, Q) => { const turnd = Math.sign((Q[1][0] - Q[0][0]) * (Q[2][1] - Q[1][1]) - (Q[1][1] - Q[0][1]) * (Q[2][0] - Q[1][0])) || 1; let L = P; for (let i = 0; i < 4 && L.length; i++) { const [a, b] = [Q[i], Q[(i + 1) % 4]], g = p => turnd * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])), o = []; L.forEach((p, k) => { const q = L[(k + 1) % L.length], u = g(p), v = g(q); if (u >= 0) o.push(p); if (u * v < 0) o.push([p[0] + (q[0] - p[0]) * u / (u - v), p[1] + (q[1] - p[1]) * u / (u - v)]); }); L = o; } return L.length ? hull(L) : null; };

  const T = [], blocks = new Map(), NO = /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|OPTION|TITLE|TEXTAREA)$/i, rg = document.createRange();
  const inl = e => /^(inline|contents|ruby)/.test(cs(e).display) && cs(e).display !== 'inline-block' && cs(e).display !== 'inline-flex' && cs(e).display !== 'inline-grid';
  const blk = e => { while (e.parentElement && inl(e) && !/absolute|fixed/.test(cs(e).position) && cs(e).float === 'none' && !/flex|grid/.test(cs(e.parentElement).display)) e = e.parentElement; return e; };
  const tw = document.createTreeWalker(root, 4); let n;
  while (n = tw.nextNode()) {
    const s = n.data, p = n.parentElement; if (!s.trim() || !p || NO.test(p.tagName) || !see(p) || skip(p)) continue;
    const c = clip(p), st = cs(p), fs = parseFloat(st.fontSize); if (fs < 4 || alpha(st.color) < .05 && alpha(st.webkitTextFillColor) < .05) continue;
    if (c.box.r - c.box.l <= 2 || c.box.b - c.box.t <= 2 || (st.clip && st.clip !== 'auto' && st.position === 'absolute')) continue; // 읽어 주는 기계만 듣는 글
    rg.selectNodeContents(n); const svg = p instanceof SVGElement, L = [];
    for (const q of rg.getClientRects()) if (q.width > .8 && q.height > .8) L.push(q); if (!L.length) continue;
    const up = /vertical/.test(st.writingMode), M = up || svg && p.closest('[transform*=rotate]') ? null : ink(st, s.trim());
    const B = svg ? p : blk(p); if (!svg && !up) { if (!blocks.has(B)) blocks.set(B, []); blocks.get(B).push(n); }
    for (const q of L) {
      const k = M && M.A + M.D > 0 ? q.height / (M.A + M.D) : 0, base = q.top + (k ? M.A * k : 0), r = k ? { l: q.left, t: base - M.a * k, r: q.right, b: base + M.d * k } : { l: q.left, t: q.top + q.height * .15, r: q.right, b: q.bottom - q.height * .15 }, z = up ? null : tilt(p, q, st, s.trim()); if (z) Object.assign(r, hull(z));
      T.push({ n, p, B, s, r, fs, c, svg, glyph: svg && p.localName === 'textPath' ? L.indexOf(q) : -1, parts: L.length, seen: cut(r, c.box), inn: c.in ? cut(r, c.in) : null, base, z });
    }
  }

  /* 1. 잘림: 칸이 자르거나(넘친 글을 숨김) 화면 바닥과 옆이 자른 글 */
  for (const x of T) if (/(^|[^\w.])(undefined|NaN|null|[-+−]?Infinity|\[object )(?![\w.])|\[object /.test(x.s) && !x.gone) add('막음', '빈 값이 글자로 나옴', x.p, x.s, 0, x.r);
  for (const h of document.querySelectorAll('h1,h2')) { // 자리는 있는데 글이 없는 제목
    if (h.textContent.trim() || h.querySelector('img,svg,canvas,input') || !see(h) || skip(h)) continue;
    const q = h.getBoundingClientRect(); if (q.width > 8 && q.height > 8 && q.bottom > 0 && q.top < innerHeight) add('막음', '제목이 비어 있음', h, '(빈 제목)', 0, { l: q.left, t: q.top, r: q.right, b: q.bottom });
  }
  const once = new Set(), first = k => !once.has(k) && once.add(k);
  for (const x of T) {
    const { r, c, p, s } = x, w = r.r - r.l, h = r.b - r.t; let gone = false;
    for (const a of (c.chain || []).slice().reverse()) {
      const v = a.own, dy = Math.max(v.t - r.t, r.b - v.b), dx = Math.max(v.l - r.l, r.r - v.r);
      const out_ = r.b < v.t + 1 || r.t > v.b - 1 || r.r < v.l + 1 || r.l > v.r - 1;
      if (rolls(a.y) && dy > 0 || rolls(a.x) && dx > 0) { gone = true; break; } // 밀어서 볼 수 있다
      if (out_) { gone = true; if (!a.ell && hidden(a.y) && r.t > v.b - 1 && a.e.scrollHeight > a.e.clientHeight + 4 && first('g' + at(a.e))) add('알림', '칸에 다 못 담음', p, s, a.e.scrollHeight - a.e.clientHeight, r, a.e); break; }
      if (dy > Math.max(1.5, h * .12)) { if (first('v' + at(p) + at(a.e))) add(a.ell ? '알림' : '막음', a.ell ? '말줄임' : '위아래로 잘림', p, s, dy, r, a.e); gone = true; break; }
      if (dx > Math.max(2, x.fs * .15)) { if (first('h' + at(p) + at(a.e))) add(a.ell ? '알림' : '막음', a.ell ? '말줄임' : '옆이 잘림', p, s, dx, r, a.e); gone = true; break; }
    }
    x.gone = gone; if (gone) continue;
    if (!x.svg && x.p.closest) { let a = p; while (a && a !== root && !cs(a).textOverflow.includes('ellipsis')) a = cs(a).display === 'inline' ? a.parentElement : null; if (a && a.scrollWidth > a.clientWidth + 1 && first('e' + at(a))) add('알림', '말줄임', p, s, a.scrollWidth - a.clientWidth, r, a); }
    const Yb = locked || c.fixed ? VH : 1e9, sy = locked || c.fixed ? 0 : scrollY;
    if (r.t < Yb - 1 && r.b > Yb + 1.5 && !(c.sc && !c.fixed && false)) add('막음', '화면 바닥에서 잘림', p, s, r.b - Yb, r);
    else if (r.t >= Yb - 1 && !c.sc && first('u' + at(p))) add('막음', '화면 아래로 사라짐', p, s, r.b - Yb, r);
    if (r.t < -1.5 && r.b > 0 && (locked || c.fixed) || r.t + sy < -1.5 && r.b + sy > 0) add('막음', '화면 위에서 잘림', p, s, -r.t - sy, r);
    if ((r.r > VW + 1.5 && r.l < VW - 1 || r.l < -1.5 && r.r > 1) && first('w' + at(p))) add('막음', '화면 옆으로 넘침', p, s, Math.max(r.r - VW, -r.l), r);
  }

  /* 두 자리가 화면에서 정말 함께 보이는지: 그 점을 보이게 밀어 놓고 위아래 순서를 본다 */
  const pe = document.createElement('style'); pe.textContent = '*{pointer-events:auto!important}'; document.head.append(pe);
  const back = []; const roll = e => { let a = e.parentElement; for (; a; a = a.parentElement) if (a.scrollHeight > a.clientHeight + 1 || a.scrollWidth > a.clientWidth + 1) back.push([a, a.scrollTop, a.scrollLeft]); e.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' }); };
  const undo = () => { while (back.length) { const [a, y, x] = back.pop(); a.scrollTop = y; a.scrollLeft = x; } };
  const solid = e => { if (/^(IMG|VIDEO|IFRAME|INPUT|SELECT)$/.test(e.tagName)) return true; if (e instanceof SVGElement) return false; const s = cs(e); return alpha(s.backgroundColor) > .5 || /url\(|gradient/.test(s.backgroundImage); };
  /* 점 (x,y)에서 e 위에 불투명한 것이 덮여 있으면 그것을 돌려준다 */
  const over = (x, y, e) => { const st = document.elementsFromPoint(x, y); for (const q of st) { if (q === e || q.contains(e) || e.contains(q)) return null; if (solid(q)) return q; } return null; };
  const here = (el, r, f) => { // el을 보이게 민 뒤 r의 새 자리에서 f(dx,dy)
    const b0 = el.getBoundingClientRect(); const o = { x: b0.left, y: b0.top }; const inV = r.t > 2 && r.b < VH - 2; if (!inV) roll(el); const b1 = el.getBoundingClientRect(); let v; try { v = f(b1.left - o.x, b1.top - o.y); } finally { undo(); } return v; };
  const POP = '[role=listbox],[role=tooltip],[role=menu],[popover]', layer = e => { for (let a = e; a && a !== root; a = a.parentElement) { const s = cs(a); if (s.position === 'fixed' || s.position === 'sticky' || a.matches(POP) || s.position === 'absolute' && +s.zIndex > 0 && (s.boxShadow !== 'none' || solid(a) && a.offsetWidth >= 160 && a.offsetHeight >= 100)) return a; } return null; }; // 위에 띄운 큰 칸은 여닫는 창으로 본다
  /* 같은 스크롤 칸 안이면 밀어서 보일 곳까지, 아니면 지금 보이는 만큼만 견준다 */
  const pair = (a, b) => a.c.sc === b.c.sc && a.inn && b.inn ? [a.inn, b.inn] : [a.seen, b.seen];

  /* 2. 글자끼리 겹침 */
  const U = T.filter(x => !(x.gone && !x.c.sc)).sort((a, b) => a.r.t - b.r.t), dup = new Set();
  for (let i = 0; i < U.length; i++) for (let j = i + 1; j < U.length && U[j].r.t < U[i].r.b + 1; j++) {
    const A = U[i], B = U[j]; if (A.n === B.n && Math.abs(A.base - B.base) < 2) continue;
    // 곡선 위 한 낱말은 Chromium이 글자별로 기울어진 경계 상자를 돌려준다.
    // 같은 textPath의 인접 글자만 진행 방향의 실제 간격으로 확인한다. 다른 라벨·줄은 그대로 검사한다.
    if (A.n === B.n && A.svg && A.p.localName === 'textPath' && A.glyph !== B.glyph) {
      const p = A.p, i0 = Math.min(A.glyph, B.glyph), i1 = Math.max(A.glyph, B.glyph);
      if (p.childNodes.length === 1 && p.getNumberOfChars() === A.parts && A.n.length === A.parts) {
        const chars = A.n.data;
        if (/\s/.test(chars[i0]) || /\s/.test(chars[i1])) continue; // 공백에는 잉크가 없다.
        if (!chars.slice(i0 + 1, i1).trim()) {
          const a = p.getStartPositionOfChar(i0), b = p.getStartPositionOfChar(i1);
          const advance = p.getSubStringLength(i0, i1 - i0), em = parseFloat(cs(p).fontSize);
          if (advance > 0 && Math.hypot(b.x - a.x, b.y - a.y) >= Math.max(.8 * advance, .55 * em)) continue;
        }
      }
    }
    const [ra, rb] = pair(A, B), ox = X(ra, rb), deep = A.z || B.z ? sink(A.z || quad(ra), B.z || quad(rb)) : null, o = deep ?? Y(ra, rb); if (ox < 2.5 || Y(ra, rb) < 1.5 || o < Math.max(1.5, Math.min(A.fs, B.fs) * .1)) continue;
    if (layer(A.p) !== layer(B.p) || A.s === B.s && Math.abs(A.r.l - B.r.l) < 2 && Math.abs(A.r.t - B.r.t) < 2) continue; // 그림자용으로 겹쳐 쓴 같은 글
    const key = at(A.p) + '|' + at(B.p); if (dup.has(key)) continue;
    const m = { l: Math.max(ra.l, rb.l), t: Math.max(ra.t, rb.t), r: Math.min(ra.r, rb.r), b: Math.min(ra.b, rb.b) }; if (deep !== null) Object.assign(m, mid(A.z || quad(ra), B.z || quad(rb))); const mx = (m.l + m.r) / 2, my = (m.t + m.b) / 2;
    const hid = here(A.p, m, (dx, dy) => over(mx + dx, my + dy, A.p) || over(mx + dx, my + dy, B.p)); if (hid && layer(hid)) continue;
    dup.add(key); add(A.svg && B.svg && o < Math.min(A.fs, B.fs) * .3 ? '알림' : '막음', '글자끼리 겹침', A.p, A.s, o, m, B.p, B.s);
  }

  /* 3. 선이 글자를 지나감: 테두리, 얇은 막대, 꾸밈(::before), 그림 속 선 */
  const S = [], line = (e, l, t, r, b, kind) => { const c = clip(kind === 'own' ? e : e.parentElement || e), q = { l, t, r, b }; S.push({ e, r: q, c, seen: cut(q, c.box), inn: c.in ? cut(q, c.in) : null, kind }); };
  for (const e of root.querySelectorAll('*')) {
    if (NO.test(e.tagName) || !see(e) || skip(e)) continue; const s = cs(e);
    if (e instanceof SVGElement) { if (/^(line|path|polyline|rect)$/.test(e.tagName)) { const op = +s.strokeOpacity * +s.opacity, r = e.getBoundingClientRect(), k = s.stroke !== 'none' && op > .15 && alpha(s.stroke) > .15, f = s.fill !== 'none' && alpha(s.fill) > .15 && +s.fillOpacity > .15; if ((k || f && e.tagName === 'rect') && (r.height <= 3 && r.width > 12 || r.width <= 3 && r.height > 12)) line(e, r.left, r.top - .5, r.right, r.bottom + .5, 'svg'); } continue; }
    const r = e.getBoundingClientRect(); if (r.width < 1 && r.height < 1) continue;
    if (s.display !== 'inline') {
      const w = k => s['border' + k + 'Style'] !== 'none' && alpha(s['border' + k + 'Color']) > .06 ? parseFloat(s['border' + k + 'Width']) : 0, t = w('Top'), b = w('Bottom'), l = w('Left'), g = w('Right');
      if (t && r.width > 6) line(e, r.left, r.top, r.right, r.top + t); if (b && r.width > 6) line(e, r.left, r.bottom - b, r.right, r.bottom); if (l && r.height > 6) line(e, r.left, r.top, r.left + l, r.bottom); if (g && r.height > 6) line(e, r.right - g, r.top, r.right, r.bottom);
      if (!e.childElementCount && !e.textContent.trim() && solid(e) && (r.height <= 3 && r.width > 12 || r.width <= 3 && r.height > 12)) line(e, r.left, r.top, r.right, r.bottom);
    }
    for (const q of ['::before', '::after']) { const z = getComputedStyle(e, q); if (!z.content || z.content === 'none' || z.content === 'normal' || z.position !== 'absolute' || z.display === 'none' || s.position === 'static') continue; const w = parseFloat(z.width), h = parseFloat(z.height), l = parseFloat(z.left), t = parseFloat(z.top), bt = parseFloat(z.borderTopWidth) || 0, bl = parseFloat(z.borderLeftWidth) || 0; if (isNaN(w + h + l + t) || z.transform !== 'none') continue; const H = h + bt, W = w + bl; if ((alpha(z.backgroundColor) > .06 || bt && alpha(z.borderTopColor) > .06 || bl && alpha(z.borderLeftColor) > .06) && (H <= 3 && W > 12 || W <= 3 && H > 12)) line(e, r.left + e.clientLeft + l, r.top + e.clientTop + t, r.left + e.clientLeft + l + W, r.top + e.clientTop + t + H, 'own'); }
  }
  S.sort((a, b) => a.r.t - b.r.t);
  for (const x of U) for (const y of S) {
    if (y.r.t > x.r.b) break; if (y.r.b < x.r.t) continue;
    const [ra, rb] = pair(x, y), wide = rb.r - rb.l >= rb.b - rb.t; let deep;
    if (wide) { if (X(ra, rb) < 4) continue; deep = Math.min((rb.t + rb.b) / 2 - ra.t, ra.b - (rb.t + rb.b) / 2); } else { if (Y(ra, rb) < 4) continue; deep = Math.min((rb.l + rb.r) / 2 - ra.l, ra.r - (rb.l + rb.r) / 2); }
    if (deep < (wide ? 1 : 1.5) || layer(x.p) !== layer(y.e)) continue;
    if (/line-through/.test(cs(x.p).textDecorationLine)) continue;
    const key = 'L' + at(x.p) + '|' + at(y.e); if (dup.has(key)) continue; const m = cut(ra, rb), mx = (m.l + m.r) / 2, my = (m.t + m.b) / 2;
    // 글 칸이 제 바탕색으로 선을 끊어 주면(축 이름표) 겹친 것이 아니다
    let bg = null; for (let a = x.p; a && a !== y.e && !a.contains(y.e) && a !== root; a = a.parentElement) if (solid(a)) bg = a;
    if (bg && here(x.p, m, (dx, dy) => { const st = document.elementsFromPoint(mx + dx, my + dy), i = st.indexOf(bg), j = st.indexOf(y.e); return i >= 0 && (j < 0 || i < j); })) continue;
    if (y.kind === 'svg' && x.svg && (cs(x.p).paintOrder.startsWith('stroke') && cs(x.p).stroke !== 'none')) continue; // 글 둘레를 바탕색으로 두른 그림 이름표
    if (here(x.p, m, (dx, dy) => over(mx + dx, my + dy, x.p) || y.kind !== 'svg' && over(mx + dx, my + dy, y.e))) continue;
    dup.add(key); add(y.kind === 'svg' ? '알림' : '막음', y.kind === 'svg' ? '그림 속 선과 겹침' : '선이 글자를 지나감', x.p, x.s, deep, m, y.e);
  }

  /* 4. 단추나 칸이 글자를 덮음 */
  const Q = [...root.querySelectorAll('*')].filter(e => !NO.test(e.tagName) && see(e) && !skip(e) && solid(e) && !(e instanceof SVGElement)).map(e => { const c = clip(e.parentElement || e), r = R4(e.getBoundingClientRect()); return { e, r, c, seen: cut(r, c.box), inn: c.in ? cut(r, c.in) : null }; }).filter(q => q.r.r - q.r.l > 3 && q.r.b - q.r.t > 3);
  for (const x of U) for (const q of Q) {
    if (q.r.t > x.r.b || q.r.b < x.r.t || q.r.l > x.r.r || q.r.r < x.r.l || q.e === x.p || q.e.contains(x.p) || x.p.contains(q.e)) continue;
    const [ra, rb] = pair(x, q), m = cut(ra, rb); if (m.r - m.l < 3 || m.b - m.t < Math.max(1.5, x.fs * .1)) continue;
    const L = layer(q.e); if (L !== layer(x.p)) { if (!(L && cs(L).position === 'fixed' && locked && !L.contains(x.p) && !x.c.sc && !L.matches(POP))) continue; }
    const key = 'C' + at(x.p) + '|' + at(q.e); if (dup.has(key)) continue;
    const pts = [[(m.l + m.r) / 2, (m.t + m.b) / 2], [m.l + 1.5, (m.t + m.b) / 2], [m.r - 1.5, (m.t + m.b) / 2]];
    if (!here(x.p, m, (dx, dy) => pts.some(([a, b]) => over(a + dx, b + dy, x.p) === q.e))) continue;
    dup.add(key); add('막음', '단추나 칸이 글자를 덮음', x.p, x.s, m.b - m.t, m, q.e, q.e.textContent);
  }
  pe.remove();

  /* 5. 제 칸(바탕이나 테두리가 있는 가장 가까운 상자) 밖으로 나간 글 */
  for (const x of U) {
    if (x.svg) continue; let a = x.p; while (a && a !== root && !(cs(a).display !== 'inline' && (solid(a) || ['Top', 'Bottom', 'Left', 'Right'].every(k => parseFloat(cs(a)['border' + k + 'Width']) > 0 && alpha(cs(a)['border' + k + 'Color']) > .06)))) a = cs(a).position === 'absolute' ? null : a.parentElement;
    if (!a || a === root || a === document.body) continue; const b = R4(a.getBoundingClientRect()); if (b.r - b.l < 14 || b.b - b.t < 6) continue;
    const v = x.seen; if (v.r - v.l < 2 || v.b - v.t < 2) continue; const dx = Math.max(b.l - v.l, v.r - b.r), dy = Math.max(b.t - v.t, v.b - b.b); if (dx < 1.5 && dy < 1.5) continue;
    const key = 'O' + at(x.p) + at(a); if (!dup.has(key) && dup.add(key)) add('막음', '글이 제 칸 밖으로 나감', x.p, x.s, Math.max(dx, dy), x.r, a);
  }

  /* 6. 줄이 갈라짐: 문단을 글자 단위로 훑어 빈칸이 아닌 데서 바뀐 줄을 찾는다 */
  const nar = /[([{“‘"'〈《「]/, end = /[)\]}”’»〉》」.,!?%…:;]/, dig = /[\d]/, wordc = /[\p{L}\p{N}]/u;
  for (const [B, ns] of blocks) {
    const all = ns.filter(n => T.some(x => x.n === n && !(x.gone && !x.c.sc))); if (!all.length) continue; const w = document.createTreeWalker(B, 5), ch = []; let q;
    let tall = false; { const fs = parseFloat(cs(B).fontSize), r = B.getBoundingClientRect(); tall = r.height > fs * 1.9; } if (!tall) continue;
    while (q = w.nextNode()) { if (q.nodeType === 1) { if (q.tagName === 'BR' && !/tf-/.test(q.className) || q !== B && !inl(q)) ch.push({ c: '\n' }); continue; } if (!q.data.trim()) { if (/pre/.test(cs(q.parentElement).whiteSpace) && /\n/.test(q.data)) ch.push({ c: '\n' }); else if (q.data) ch.push({ c: ' ' }); continue; } if (!ns.includes(q)) continue; if (blk(q.parentElement) !== B) continue;
      for (let i = 0; i < q.data.length; i++) { const c = q.data[i]; if (/\s/.test(c)) { ch.push({ c: ' ' }); continue; } if (c === '\u200b' || c === '\u2060') { ch.push({ c: '', z: 1 }); continue; } if (/[\udc00-\udfff]/.test(c)) continue; rg.setStart(q, i); rg.setEnd(q, Math.min(q.data.length, i + (/[\ud800-\udbff]/.test(c) ? 2 : 1))); const r = rg.getClientRects()[0]; if (!r || r.width < .1) { ch.push({ c: '', z: 1 }); continue; } ch.push({ c, t: r.top, b: r.bottom, l: r.left, r: r.right, p: q.parentElement }); } }
    const V = ch.filter(x => x.c !== ''), txt = V.map(x => x.c).join('').replace(/\s+/g, ' ').trim(); let lines = 1, bad = 0;
    const isLab = B.closest('button,[role=tab],th,h1,h2,h3,h4,nav a,label,em,.tag,.pill,.badge') || txt.length <= 14;
    for (let i = 1; i < V.length; i++) {
      const b = V[i]; if (b.t == null) continue; let j = i - 1, sp = false, br = false; while (j >= 0 && V[j].t == null) { sp = sp || V[j].c === ' '; br = br || V[j].c === '\n'; j--; } if (j < 0) continue; const a = V[j];
      if (!(b.t > a.t + (a.b - a.t) * .6 && b.l < a.r)) continue; lines++; if (br) continue;
      const box = { l: Math.min(a.l, b.l), t: a.t, r: Math.max(a.r, b.r), b: b.b }, show = txt2(V, j, i);
      if (!sp) {
        let e = i; while (e < V.length && V[e].t != null) e++; const tail = V.slice(i, e).map(x => x.c).join(''), rest = V.slice(i).filter(x => x.t != null).length; let h = j; while (h >= 0 && V[h].t != null) h--; const head = V.slice(h + 1, i).map(x => x.c).join('');
        if (nar.test(a.c) && !/[\p{L}\p{N}]["']$/u.test(head)) add('막음', '여는 괄호 뒤에서 줄이 갈라짐', b.p, show, 0, box);
        else if (end.test(b.c)) add('막음', '줄이 문장 부호로 시작함', b.p, show, 0, box);
        else if (dig.test(a.c) && dig.test(b.c)) add('막음', '숫자 가운데서 줄이 갈라짐', b.p, show, 0, box);
        else if (wordc.test(a.c) && wordc.test(b.c) || end.test(a.c) && wordc.test(b.c) && !/[,;:…]/.test(a.c) || dig.test(b.c) && /[$₩+−-]/.test(a.c)) { if (isLab || rest <= 2) add('막음', '낱말 가운데서 줄이 갈라짐', b.p, show, 0, box); else if (head.length === 1 && a.c !== b.c && false) ; else bad++, first('m' + at(B)) && add('알림', '문단 속 낱말이 줄에서 갈라짐', b.p, show, 0, box); }
      } else if (B.closest('button,[role=tab]') && txt.length <= 5) add('막음', '짧은 단추 글이 두 줄이 됨', b.p, show, 0, box);
      else if (txt.length <= 9 && first('s' + at(B))) add('알림', '짧은 글이 두 줄이 됨', b.p, show, 0, box);
    }
  }
  function txt2(V, j, i) { return V.slice(Math.max(0, j - 9), i).map(x => x.c).join('').trim() + ' / ' + V.slice(i, i + 10).map(x => x.c).join('').trim(); }

  /* 7. 띄어쓰기가 붙어 보임: 자간을 좁혀 빈칸이 글자 크기의 0.17배보다 좁아진 작은 글 */
  for (const x of T) { if (x.svg || x.gone || !/\S \S/.test(x.s)) continue; const s = cs(x.p), ls = parseFloat(s.letterSpacing) || 0, ws = parseFloat(s.wordSpacing) || 0; if (ls >= 0 && ws >= 0) continue; const m = MC.get('sp' + s.font) || (cv.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`, cv.measureText(' ').width); const g = (m + ls + ws) / x.fs; if (g < .17 && first('k' + at(x.p))) add('막음', '띄어쓰기가 붙어 보임', x.p, x.s, g, x.r); }

  /* 8. 너무 붙음: 겹치지는 않아도 위아래 글이나 선과의 사이가 2px이 안 됨 */
  for (let i = 0; i < U.length; i++) { const A = U[i]; if (A.svg) continue; for (let j = i + 1; j < U.length && U[j].r.t < A.r.b + 2; j++) { const B = U[j]; if (B.svg || A.B === B.B || layer(A.p) !== layer(B.p)) continue; const [ra, rb] = pair(A, B); if (ra.b - ra.t < 2 || rb.b - rb.t < 2 || X(ra, rb) < 4) continue; const g = rb.t - ra.b; const key = at(A.p) + '|' + at(B.p); if (g >= -1.5 && g < 2 && !dup.has(key) && dup.add(key)) add('알림', '위아래 글이 붙음', A.p, A.s, g, { l: ra.l, t: ra.t, r: ra.r, b: rb.b }, B.p, B.s); } }
  return { out, n: T.length, locked, pop: !!pops.length, sig: T.map(x => x.s.trim()).join('|').slice(0, 20000), title: document.title };
};
