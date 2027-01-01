/* 탭 높이: 한 앱의 탭은 모두 같은 세로 길이여야 한다. 석스님 2026-12-24 07:20 "탭마다 세로 길이 통일시켜.. 빈 여백없이 잘 배치하고"
   넓은 화면(폭 700px부터)은 모든 탭의 끝선이 같아야 하고, 휴대폰은 길이 대신 탭 줄의 자리와 끝을 본다. 큰 빈칸과 높이에 맞추느라 사라진 글은 어디서나 본다.
   gate.js가 앱과 크기마다 한 번 부른다. 재는 법과 기준은 README.md 「탭 높이」 */
const LIM = { same: 8, wide: 700, bar: 2, blank: .10, bw: 200, bh: 120, phone: .8, ph: 128, cell: 8 }; // same: 끝선 차이(px), blank: 빈 네모가 탭에서 차지하는 몫, phone·ph: 휴대폰은 한 단이라 폭의 8할을 넘고 높이 128px을 넘는 빈칸만

/* 페이지 안에서 돈다. 탭 단추를 찾는다. sel이 없으면 맨 위에 보이는 탭 줄이나 메뉴를 쓴다 */
const find = sel => {
  const see = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 4;
  const stay = e => { const a = e.closest('a[href]'); if (!a) return true; const u = new URL(a.href, location.href); return u.origin === location.origin && u.pathname === location.pathname; };
  const inside = r => [...r.querySelectorAll('[role=tab],a[href],button')].filter(e => see(e) && stay(e) && !e.closest('[role=dialog],dialog'));
  let L = []; if (sel) L = [...document.querySelectorAll(sel)].filter(e => see(e) && stay(e));
  else for (const r of [...document.querySelectorAll('[role=tablist],nav')].filter(see).sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top)) { L = inside(r); if (L.length > 1) break; }
  const name = e => (e.getAttribute('aria-label') || e.textContent).trim().replace(/\d+$/, '').replace(/\s+/g, ' ').slice(0, 24);
  /* 탭 안의 작은 탭: role=tablist로 적은 것만. 같은 화면의 길이를 바꾸는 단추라 함께 잰다 */
  const sub = [...document.querySelectorAll('[role=tablist]')].filter(r => see(r) && !L.some(e => r.contains(e)) && !r.closest('[role=dialog],dialog')).flatMap(r => { const T = inside(r).filter(e => e.matches('[role=tab]')); return T.length > 1 && T.length < 9 ? T : []; });
  window.__tab = L; window.__sub = sub; return { main: L.map(name), sub: sub.map(name) };
};

/* 페이지 안에서 돈다. 지금 탭의 끝선, 탭 줄의 자리, 먹이 있는 네모들, 잘려서 볼 수 없는 글 */
const measure = () => {
  const VW = innerWidth, VH = innerHeight, CS = new Map(), cs = e => CS.get(e) || (CS.set(e, getComputedStyle(e)), CS.get(e)), se = document.scrollingElement;
  const see = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true });
  const alpha = c => { if (!c || c === 'transparent') return 0; const m = c.match(/^rgba\(.*,\s*([\d.]+)\)$/) || c.match(/\/\s*([\d.]+)\s*\)$/); return m ? +m[1] : 1; };
  const roll = v => /auto|scroll/.test(v), hid = v => /hidden|clip/.test(v);
  scrollTo(0, 0);
  /* 화면 거의 전체가 통째로 밀리는 칸은 페이지가 밀리는 것과 같다 */
  const bq = (window.__tab || []).map(e => e.getBoundingClientRect()), bb = Math.max(0, ...bq.map(r => r.bottom)), from = bb && bb < VH * .4 ? bb + 24 : 100; // 그 위에 탭의 제목이 따로 있으면 페이지가 아니라 목록 칸이다
  let page = null; for (const e of document.querySelectorAll('body *')) if (roll(cs(e).overflowY) && e.scrollHeight > e.clientHeight + 1 && e.clientWidth >= VW * .9 && e.clientHeight >= VH * .8 && e.getBoundingClientRect().top <= from && see(e)) { page = e; page.scrollTop = 0; break; }
  const more = page ? page.scrollHeight - page.clientHeight : 0;
  const CL = new Map(), clip = e => { // 조상이 자르는 테두리. 통째로 밀리는 칸은 자르지 않는 것으로 본다
    if (!e || e === document.body || e === document.documentElement) return { l: -1e6, t: -1e6, r: 1e6, b: 1e6, fix: false, by: [] }; if (CL.has(e)) return CL.get(e);
    const s = cs(e), u = clip(e.parentElement), v = { ...u, fix: u.fix || s.position === 'fixed' };
    if (e !== page && !(e instanceof SVGElement && e.tagName !== 'svg') && s.display !== 'inline') { const r = e.getBoundingClientRect(); if (s.overflowY !== 'visible') { v.t = Math.max(v.t, r.top); v.b = Math.min(v.b, r.bottom); v.by = [...u.by, { e, b: r.bottom, h: r.height, hid: hid(s.overflowY), line: s.webkitLineClamp && s.webkitLineClamp !== 'none' }]; } if (s.overflowX !== 'visible') { v.l = Math.max(v.l, r.left); v.r = Math.min(v.r, r.right); } }
    CL.set(e, v); return v;
  };
  const ink = [], box = [], lost = [], put = (L, q, c) => { const l = Math.max(q.left, c.l, 0), r = Math.min(q.right, c.r, VW), t = Math.max(q.top, c.t), b = Math.min(q.bottom, c.b); if (r - l > .5 && b - t > .5) L.push([l, t, r, b].map(Math.round)); };
  const behind = e => { for (let a = e.parentElement; a; a = a.parentElement) if (alpha(cs(a).backgroundColor) > .5) return cs(a).backgroundColor; return 'rgb(255, 255, 255)'; };
  const pops = '[role=dialog],dialog,[popover],[role=tooltip],[role=listbox]', rg = document.createRange();
  for (const e of document.body.querySelectorAll('*')) {
    if (/^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|BR|OPTION)$/i.test(e.tagName) || !see(e) || e.closest(pops)) continue;
    const s = cs(e), c = clip(e.parentElement); if (c.fix || s.position === 'fixed') continue; const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    if (e instanceof SVGElement) { if (e.tagName === 'svg') { if (r.width * r.height > VW * VH * .5) for (const k of e.querySelectorAll('path,rect,circle,ellipse,line,polyline,polygon,text,image')) put(ink, k.getBoundingClientRect(), { ...clip(e), l: Math.max(clip(e).l, r.left), r: Math.min(clip(e).r, r.right) }); else put(ink, r, c); put(box, r, c); } continue; }
    if (/^(IMG|CANVAS|VIDEO|IFRAME|INPUT|SELECT|TEXTAREA|BUTTON|PROGRESS|METER)$/.test(e.tagName)) { if (e.tagName !== 'BUTTON' || r.height < 90) put(ink, r, c); put(box, r, c); }
    const seen = alpha(s.backgroundColor) > .5 && s.backgroundColor !== behind(e) || /url\(|gradient/.test(s.backgroundImage), edge = ['Top', 'Bottom', 'Left', 'Right'].filter(k => parseFloat(s['border' + k + 'Width']) > 0 && s['border' + k + 'Style'] !== 'none' && alpha(s['border' + k + 'Color']) > .06);
    if (seen || edge.length === 4 || s.boxShadow !== 'none') put(box, r, c); else if (edge.includes('Bottom')) put(box, { left: r.left, right: r.right, top: r.bottom - 1, bottom: r.bottom }, c);
    if (seen && !e.childElementCount && !e.textContent.trim() && r.width * r.height < VW * VH * .1) put(ink, r, c); // 막대, 점, 색 칸
    /* 왼쪽 끝에 이름, 오른쪽 끝에 값이 있는 한 줄은 사이가 비어도 줄이다 */
    if (e.childElementCount > 1 && r.height <= 96 && r.width >= 200 && /flex|grid|table-row|block/.test(s.display)) { const K = [...e.children].filter(k => see(k) && (k.textContent.trim() || k.querySelector('svg,img,canvas')) && !/absolute|fixed/.test(cs(k).position)).map(k => { rg.selectNodeContents(k); return rg.getBoundingClientRect(); }).filter(q => q.width > 1); if (K.length > 1 && Math.min(...K.map(q => q.left)) - r.left < r.width * .15 && r.right - Math.max(...K.map(q => q.right)) < r.width * .15) put(ink, r, c); }
    for (const n of e.childNodes) if (n.nodeType === 3 && n.data.trim()) { rg.selectNodeContents(n); const own = clip(e); for (const q of rg.getClientRects()) { if (q.width < 1 || q.height < 1) continue; put(ink, q, own); put(box, q, own);
      /* 아래로 밀 수도 없는데 칸 밖에 있는 글: 높이만 맞추고 내용을 버린 것 */
      let k = null; for (const a of [...own.by].reverse()) { if (q.top < a.b - 2) continue; if (a.hid && !a.line && a.h >= 160) k = a; break; } if (k && q.left < k.e.getBoundingClientRect().right && q.right > k.e.getBoundingClientRect().left && s.position !== 'absolute') lost.push([n.data.trim().slice(0, 40), Math.round(q.bottom - k.b)]); } }
  }
  const T = window.__tab || [], bar = T[0] ? T.map(e => e.getBoundingClientRect()).reduce((a, r) => [Math.min(a[0], r.left), Math.min(a[1], r.top), Math.max(a[2], r.right), Math.max(a[3], r.bottom)], [1e6, 1e6, 0, 0]).map(Math.round) : null;
  const barFix = !!(T[0] && (clip(T[0]).fix || cs(T[0]).position === 'fixed')), end = box.reduce((m, q) => Math.max(m, q[3]), 0);
  const no = /(읽지|불러오지|받지) 못했|불러오는 중|자료가 아직 없|자료 없음/.test(document.body.innerText);
  const read = document.documentElement.hasAttribute('data-read'); // 탭을 누르면 목록 없이 긴 글이 바로 열린 화면. 글의 끝은 글마다 다르므로 길이와 쪽 끝 빈자리는 견주지 않는다
  return { VW, VH, no, read, end, page: Math.max(se.scrollHeight, VH) + more, bar, barFix, ink, lost: lost.sort((a, b) => b[1] - a[1]) };
};

/* 가장 큰 빈 네모. 글줄과 그림의 둘레 12px은 찬 것으로 친다 */
const blank = (ink, R, bw = LIM.bw, bh = LIM.bh) => {
  const k = LIM.cell, W = Math.ceil((R.r - R.l) / k), H = Math.ceil((R.b - R.t) / k); if (W < 2 || H < 2) return null; const g = Array.from({ length: H }, () => new Uint8Array(W)), p = 12;
  for (const [l, t, r, b] of ink) for (let y = Math.max(0, Math.floor((t - p - R.t) / k)); y < Math.min(H, Math.ceil((b + p - R.t) / k)); y++) g[y].fill(1, Math.max(0, Math.floor((l - p - R.l) / k)), Math.max(0, Math.min(W, Math.ceil((r + p - R.l) / k))));
  const h = new Int32Array(W + 1); let best = null, area = 0;
  for (let y = 0; y < H; y++) { for (let x = 0; x < W; x++) h[x] = g[y][x] ? 0 : h[x] + 1; const S = []; for (let x = 0; x <= W; x++) { let s = x; while (S.length && S[S.length - 1][1] >= h[x]) { const [i, q] = S.pop(); if (q * (x - i) > area && q * k >= bh && (x - i) * k >= bw) { area = q * (x - i); best = [R.l + i * k, R.t + (y + 1 - q) * k, (x - i) * k, q * k]; } s = i; } S.push([s, h[x]]); } }
  return best && { box: best, part: best[2] * best[3] / ((R.r - R.l) * (R.b - R.t)) };
};

/* 탭들을 견준다. L: [{name, m}]. 돌려주는 것은 scan.js와 같은 꼴 */
const judge = L => {
  if (L.length < 2) return []; const out = [], { VW, VH } = L[0].m, wide = VW >= LIM.wide, add = (k, x, t, px, box, t2) => out.push({ lv: '알림', k, a: '탭 ' + x.name, b: '', t, t2: t2 || '', px: Math.round(px), box, i: L.indexOf(x), no: x.m.no });
  if (wide) { // 끝선: 가장 많은 탭이 함께 쓰는 길이가 기준이다. 비기면 화면 높이에 가까운 쪽
    const near = v => L.filter(x => Math.abs(x.m.end - v) <= LIM.same).length, base = [...L].sort((a, b) => near(b.m.end) - near(a.m.end) || Math.abs(a.m.end - VH) - Math.abs(b.m.end - VH))[0].m.end;
    for (const x of L) { const d = x.m.end - base; if (Math.abs(d) > LIM.same && !(x.m.read && d > 0)) add('탭의 세로 길이가 다름', x, `${x.m.end}px, 다른 탭은 ${base}px`, Math.abs(d), [0, Math.min(x.m.end, base), VW, Math.abs(d)]); }
  }
  const head = m => m.bar && m.bar[3] < VH * .4 ? m.bar[3] : 0;
  /* 좌우 끝: 탭 줄 아래 내용에서 정하고 양쪽 여백을 같게 본다. 넓은 창의 바깥 여백은 빈칸이 아니지만 한쪽으로 몰린 내용의 반대쪽은 빈칸이다 */
  const side = m => { const B = m.ink.filter(q => q[1] >= head(m)), w = Math.max(0, Math.min(B.reduce((a, q) => Math.min(a, q[0]), VW), VW - B.reduce((a, q) => Math.max(a, q[2]), 0))); return B.length ? [w, VW - w] : [0, VW]; };
  const bar = L.filter(x => x.m.bar), b0 = bar[0]?.m.bar; for (const x of bar.slice(1)) { const d = Math.max(Math.abs(x.m.bar[1] - b0[1]), Math.abs(x.m.bar[3] - b0[3])); if (d > LIM.bar) add('탭 줄이 움직임', x, `${b0[1]}px에서 ${x.m.bar[1]}px로`, d, [x.m.bar[0], x.m.bar[1], x.m.bar[2] - x.m.bar[0], x.m.bar[3] - x.m.bar[1]]); }
  for (const x of L) {
    const m = x.m, top = head(m), [l, r] = side(m), z = blank(m.ink, { l, t: top, r, b: Math.max(m.end, m.barFix && m.bar[1] > VH * .6 ? m.bar[1] - 16 : VH - 16) }, ...(wide ? [] : [(r - l) * LIM.phone, LIM.ph])); x.blank = z;
    /* 긴 페이지에서는 몫이 작아지므로 화면 한 장에 견준 몫도 함께 본다 */
    const part = z ? Math.max(z.part, z.box[2] * z.box[3] / ((r - l) * VH)) : 0; if (z) z.view = part; if (part > LIM.blank && !m.read) add('큰 빈칸', x, `${m.no ? '자료를 못 받은 채 잼, ' : ''}화면 한 장의 ${Math.round(part * 100)}%, ${Math.round(z.box[2])}×${Math.round(z.box[3])}px`, part * 100, z.box);
    if (m.lost.length) add('높이에 맞추느라 글이 사라짐', x, m.lost[0][0], m.lost[0][1], null, `${m.lost.length}줄`);
  }
  return out;
};
/* 페이지 안에서 돈다. 큰 메뉴(main) 말고 화면 안에 보이는 탭 줄을 모두 찾는다. 이름표(role=tablist)나 nav가 없어도, 나란한 단추 가운데 하나만 눌린 줄이면 탭 줄로 본다(weak).
   links: 이 앱 안의 다른 화면으로 가는 링크를 놓인 자리마다 하나씩. picks: 링크가 아닌데 누를 수 있는 같은 줄이 넷 넘게 늘어선 자리 */
const rows = main => {
  const see = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 4, pop = '[role=dialog],dialog,[popover],[role=listbox]';
  const name = e => (e.getAttribute('aria-label') || e.textContent).trim().replace(/\s+/g, ' ').replace(/\s*\d+$/, '').slice(0, 24), here = e => { const a = e.closest('a[href]'); if (!a) return true; const u = new URL(a.href, location.href); return u.origin === location.origin && u.pathname === location.pathname; };
  const on = e => ['aria-selected', 'aria-pressed', 'aria-current'].some(k => e.hasAttribute(k) && e.getAttribute(k) !== 'false'), M = new Set(main), used = new Set(), out = []; window.__rows = {};
  const put = (r, weak) => {
    const I = [...r.querySelectorAll('[role=tab],a[href],button')].filter(e => see(e) && here(e) && !/^(‹|›|←|→|이전|다음|뒤로|닫기)/.test(name(e)) && name(e)); if (I.length < 2 || I.length > 9 || I.some(e => used.has(e)) || r.closest(pop)) return;
    const N = I.map(name); const same = N.filter(n => M.has(n)).length; if (same > N.length / 2 && same > M.size / 2) { I.forEach(e => used.add(e)); return; }
    if (weak && (I.filter(on).length !== 1 || N.some(n => n.length > 14) /* 회사 목록 */ || I.some(e => e.parentElement !== r))) return; I.forEach(e => used.add(e)); const k = N.join('·').replace(/\d+/g, ''); if (!window.__rows[k]) { window.__rows[k] = I; out.push({ k, names: N, weak }); }
  };
  for (const r of document.querySelectorAll('[role=tablist],nav')) if (see(r)) put(r, false);
  for (const r of new Set([...document.querySelectorAll('[aria-selected=true],[aria-pressed=true],[aria-current]')].map(e => e.parentElement))) if (see(r)) put(r, true);
  const sg = e => { const s = []; for (let a = e, i = 0; a && i < 3; a = a.parentElement, i++) s.push(a.tagName + '.' + (a.getAttribute('class') || '').split(/\s+/)[0]); return s.join('<'); }, links = {}, picks = {};
  for (const a of document.querySelectorAll('a[href*="#"]')) { if (!see(a) || used.has(a) || !here(a) || M.has(name(a)) || a.closest(pop)) continue; const h = new URL(a.href).hash; if (h.length < 2 || document.getElementById(decodeURIComponent(h.slice(1))) || links[sg(a)]) continue; links[sg(a)] = h; }
  const G = new Map(); for (const e of document.querySelectorAll('main *,body>:not(header):not(nav) *')) { if (G.has(e) || e.closest('a[href],' + pop) || used.has(e) || getComputedStyle(e).cursor !== 'pointer' || !e.parentElement || getComputedStyle(e.parentElement).cursor === 'pointer' || !see(e)) continue; const k = sg(e); (G.get(k) || G.set(k, []).get(k)).push(e); }
  window.__picks = {}; for (const [k, L] of G) if (L.length > 3) { window.__picks[k] = L[0]; picks[k] = 1; }
  return { rows: out, links: Object.values(links), picks: Object.keys(picks) };
};
const words = () => { const o = {}; for (const w of document.body.innerText.split(/\s+/)) if (w.length > 1) o[w] = 1; return Object.keys(o); };
const alike = (a, b) => { const B = new Set(b); return a.filter(w => B.has(w)).length / Math.max(1, Math.min(a.length, b.length)); };

/* 안쪽 화면(종목, 회사, 계좌)의 탭 줄까지 스스로 찾아 들어가 잰다. 2026-12-25: 큰 메뉴만 눌러서, 화면의 41%가 빈 타점 '추세' 탭을 놓쳤다.
   L은 walk가 돌려준 것, hashes는 apps.js에 적힌 화면. 같은 모양의 탭 줄은 화면 둘까지만 잰다. 탭 줄마다 한 묶음을 돌려준다 */
const inner = async (pg, sel, calm, shot, L, hashes = [], max = 8) => {
  const root = L.root, main = L.main, count = {}, out = [], src = `(${rows})(${JSON.stringify(main)})`, look = () => pg.evaluate(src), fsrc = `(${find})(${JSON.stringify(sel || '')})`;
  const step = async s => {
    if (s.hash) await pg.evaluate(h => { if (location.hash === h) dispatchEvent(new HashChangeEvent('hashchange')); else location.hash = h; }, s.hash);
    else if (s.main != null) { await pg.goto(root, { waitUntil: 'load' }); await calm(pg); await pg.evaluate(fsrc); await pg.evaluate(i => window.__tab[i]?.click(), s.main); }
    else { await look(); await pg.evaluate(s => { const e = s.pick ? window.__picks[s.pick] : window.__rows[s.k]?.[s.i]; if (e) e.click ? e.click() : e.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); }, s); }
    await calm(pg);
  };
  const home = new URL(root), go = async S => { for (const s of S) await step(s); return new URL(pg.url()).pathname === home.pathname; };
  const Q = [...hashes.map(h => [{ hash: h }]), ...L.weak.map(i => [{ main: i }]), ...L.links.map(h => [{ hash: h }]), ...(hashes.length || L.links.length ? [] : L.picks.map(([i, k]) => [{ main: i }, { pick: k }]))], seen = new Set(), did = new Set();
  for (let q = 0; q < Q.length && q < 40 && out.length < max; q++) {
    const S = Q[q], id = JSON.stringify(S); if (seen.has(id)) continue; seen.add(id); if (!await go(S)) { await pg.goto(root, { waitUntil: 'load' }); await calm(pg); continue; }
    for (const r of (await look()).rows) {
      const at = decodeURIComponent(new URL(pg.url()).hash); if (L.known.has(r.k) || (count[r.k] || 0) >= 2 || out.length >= max || did.has(at + r.k)) continue; did.add(at + r.k); count[r.k] = (count[r.k] || 0) + 1;
      const g = [], W = []; let ok = true;
      for (let i = 0; i < r.names.length; i++) {
        let now = await look(); if (!now.rows.some(x => x.k === r.k)) { await go(S); now = await look(); if (!now.rows.some(x => x.k === r.k)) { ok = g.length > 1; break; } }
        await step({ k: r.k, i }); if (new URL(pg.url()).pathname !== home.pathname) { await pg.goto(root, { waitUntil: 'load' }); await calm(pg); await go(S); continue; }
        now = await look(); await pg.evaluate(k => { window.__tab = window.__rows[k] || []; }, r.k); W.push(await pg.evaluate(words));
        /* 차트의 기간이나 단위를 고르는 단추: 눌러도 글이 거의 그대로다. 탭이 아니므로 더 재지 않는다 */
        if (r.weak && i === 1 && alike(W[0], W[1]) > .6) { ok = false; break; }
        g.push({ name: `${r.names[0]}~${r.names[r.names.length - 1]} › ${r.names[i]}`, m: await pg.evaluate(measure) }); g[g.length - 1].shot = shot ? await shot() : null;
        for (const x of now.rows) if (x.k !== r.k && !L.known.has(x.k) && !count[x.k] && S.length < 3) Q.splice(q + 1, 0, [...S, { k: r.k, i }]);
      }
      if (ok && g.length > 1) { g.screen = at; out.push(g); } await go(S);
    }
  }
  return out;
};

/* 한 앱의 모든 탭을 차례로 누르며 잰다. 탭 안의 작은 탭(role=tablist)도 같은 화면이므로 함께 잰다 */
const walk = async (pg, sel, calm, shot) => {
  const L = Object.assign([], { root: pg.url(), main: [], known: new Set(), links: [], picks: [], weak: [] }), src = `(${find})(${JSON.stringify(sel || '')})`, path0 = new URL(pg.url()).pathname, N = await pg.evaluate(src);
  const take = async name => { const m = await pg.evaluate(measure); L.push({ name, m, shot: shot ? await shot(L.length) : null }); };
  if (N.main.length < 2) return L; L.main = N.main; const own = L.own = new Set(await pg.evaluate(() => window.__tab.map(e => e.closest('a[href]')?.hash).filter(Boolean)));
  /* 이 탭에 보이는 안쪽 화면으로 가는 길을 적어 둔다. inner가 따라간다 */
  const note = async i => { const R = await pg.evaluate(`(${rows})(${JSON.stringify(N.main)})`); for (const r of R.rows) if (!r.weak) L.known.add(r.k); else if (!L.weak.includes(i)) L.weak.push(i); for (const h of R.links) if (!own.has(h) && !L.links.includes(h)) L.links.push(h); for (const k of R.picks) if (!L.picks.some(p => p[1] === k)) L.picks.push([i, k]); };
  for (let i = 0; i < N.main.length; i++) {
    await pg.evaluate(src); const ok = await pg.evaluate(i => { const e = window.__tab[i]; if (!e) return 0; e.click(); return 1; }, i); if (!ok) continue; await calm(pg);
    if (new URL(pg.url()).pathname !== path0) { await pg.goBack().catch(() => { }); await calm(pg); continue; }
    const S = (await pg.evaluate(src)).sub; await take(N.main[i]); await note(i);
    for (let j = 1; j < S.length && j < 9; j++) { await pg.evaluate(src); if (!await pg.evaluate(j => { const e = window.__sub[j]; if (!e || e.getAttribute('aria-selected') === 'true') return 0; e.click(); return 1; }, j)) continue; await calm(pg); await pg.evaluate(src); await take(N.main[i] + ' › ' + S[j]); }
  }
  return L;
};
module.exports = { LIM, find, measure, blank, judge, walk, inner };
