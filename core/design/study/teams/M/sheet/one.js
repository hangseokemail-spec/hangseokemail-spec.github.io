/* 한 사람 한 장 시트와 모음.
   one.html?f=g01&c=noodle  : g01 묶음에서 noodle 한 장 (c를 빼면 묶음 전부)
   one.html?f=g01,g02&m=1   : 대표 자세 모음,  m=2 : 검은 윤곽 모음 */
(async function () {
  const q = new URLSearchParams(location.search), F = (q.get('f') || '').split(',').filter(Boolean), out = document.getElementById('out'), n = Turn.n;
  for (const f of F) await new Promise(r => { const s = document.createElement('script'); s.src = `cast/${f}.js`; s.onload = r; s.onerror = () => { console.error('없음 ' + f); r(); }; document.body.append(s); });
  const roster = window.ROSTER || await fetch('cast/roster.json').then(r => r.json()).catch(() => []), info = Object.fromEntries(roster.map(r => [r.id, r]));
  const seed = ['nari', 'mongto', 'kettle', 'bawoo', 'seokyeok', 'songhwa'], ids = q.get('c') ? q.get('c').split(',') : F.length ? roster.filter(r => F.includes(r.group) && Cards[r.id]).map(r => r.id) : seed.filter(k => Cards[k]);
  if (q.get('seed') && !q.get('c')) ids.unshift(...seed.filter(k => Cards[k]));
  const st = k => Cards[k].style || (info[k] || {}).style || 'flat', wrap = (k, s) => st(k) === 'flat' ? s : `<g filter="url(#st-${k})">${s}</g>`, defs = k => Kit.styleDefs('st-' + k, st(k), Cards[k].top || 3, Cards[k].thin) + Kit.styleDefs('sf-' + k, st(k), Cards[k].top || 3, (Cards[k].thin || 1) * .5), wrapF = (k, s) => wrap(k, s).replace('#st-', '#sf-');
  const probe = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); probe.setAttribute('style', 'position:absolute;left:0;top:0;width:10px;height:10px;visibility:hidden'); document.body.append(probe);
  /* 눈에 보이는 너비와 높이를 잰다(잘린 부분은 뺀다) */
  const extent = s => { probe.innerHTML = `<g>${s}</g>`; const b = [1e9, 1e9, -1e9, -1e9], M0 = probe.firstChild.getCTM().inverse(), add = (e, m, w = 0) => { let r; try { r = e.getBBox(); } catch { return; } if (!r.width && !r.height) return; for (const [x, y] of [[r.x - w, r.y - w], [r.x + r.width + w, r.y - w], [r.x - w, r.y + r.height + w], [r.x + r.width + w, r.y + r.height + w]]) { const X = m.a * x + m.c * y + m.e, Y = m.b * x + m.d * y + m.f; b[0] = Math.min(b[0], X); b[1] = Math.min(b[1], Y); b[2] = Math.max(b[2], X); b[3] = Math.max(b[3], Y); } }, walk = e => { if (e.tagName === 'clipPath' || e.tagName === 'defs') return; const cp = e.getAttribute('clip-path'); if (cp) { const t = document.getElementById(cp.slice(5, -1)); if (t) add(t.firstElementChild, M0.multiply(e.getCTM())); return; } if (e.tagName === 'g') return [...e.children].forEach(walk); if (e.getAttribute('fill') === 'none' && (!e.getAttribute('stroke') || e.getAttribute('stroke') === 'none')) return; add(e, M0.multiply(e.getCTM()), e.getAttribute('stroke') && e.getAttribute('stroke') !== 'none' ? (+e.getAttribute('stroke-width') || 0) / 2 : 0); }; [...probe.firstChild.children].forEach(walk); probe.innerHTML = ''; return b; };
  const at = (x, y, u, s) => `<g transform="translate(${n(x)} ${n(y)}) scale(${n(u)})">${s}</g>`, esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'), txt = (x, y, s, z = 16, w = 500, c = '#6b7073', a = 'start') => `<text x="${x}" y="${y}" font-size="${z}" font-weight="${w}" fill="${c}" text-anchor="${a}">${esc(s)}</text>`;
  /* 고치기 전 얼굴(볼의 분홍, 눈의 흰 점, 웃는 입). mood.js의 OLD_FACE에 이름이 있으면 그 얼굴로 그린다 */
  const isOld = k => !!window.OLD_FACE && window.OLD_FACE.has(k), drawAs = (k, o) => Cards[k].draw(isOld(k) ? { ...o, face: { shine: 1, flush: 1, mouthCurve: .35, ...(o.face || {}) } } : o);
  /* 대표 자세. 얼굴은 mood.js 것으로 바꿔 끼운다 */
  const heroOf = k => { const c = Cards[k], h = c.hero || (c.poses && c.poses[0]) || { name: '', o: { yaw: 25 } }, m = isOld(k) ? null : (window.MOOD || {})[k]; return m ? { ...h, o: { ...h.o, face: { ...(h.o.face || {}), ...m } } } : h; };
  const VIEWS = [['정면', 0], ['3/4 앞', 38], ['옆', 90], ['3/4 뒤', 142], ['뒤', 180]];

  function one(k) {
    const c = Cards[k], g = info[k] || {}, dark = st(k) === 'glow', panel = dark ? (c.night || '#1b2836') : null, ink = '#26292b', base = 566; let s = `<rect width="1920" height="1080" fill="${c.bg || '#EDECE8'}"/><defs>${defs(k)}</defs>`;
    s += txt(64, 90, c.name, 52, 800, ink) + `<text x="${64 + c.name.length * 50 + 18}" y="88" font-size="22" font-weight="500" fill="#5b6063">${esc(g.role || c.role)}</text>` + txt(1856, 72, [g.gender && g.gender !== '없음' ? g.gender : '', /^\d+$/.test(g.age) ? (g.age === '0' ? '아기' : g.age + '살') : g.age && g.age !== '?' ? g.age : '', g.kind, g.part].filter(Boolean).join(' · '), 19, 600, '#5b6063', 'end') + txt(1856, 98, [g.world, Kit.STYLES[st(k)]].filter(Boolean).join(' · '), 16, 500, '#7b8083', 'end');
    /* 대표 자세 */
    const H = heroOf(k), hs = drawAs(k, H.o), he = extent(hs), hu = Math.min(350 / (he[2] - he[0]), 420 / (he[3] - he[1])), hx = 250 - (he[0] + he[2]) / 2 * hu, hy = Math.min(base, base - (he[3] > .05 ? he[3] : 0) * hu);
    s += `<rect x="64" y="124" width="372" height="506" rx="18" fill="${panel || c.stage || '#fff'}" ${panel || c.stage ? '' : 'opacity=".6"'}/>` + `<path d="M64 ${base - 22}H436V612a18 18 0 0 1 -18 18H82a18 18 0 0 1 -18 -18Z" fill="${dark ? '#fff' : '#000'}" opacity="${dark ? .07 : .06}"/>` + at(hx, hy, hu, wrap(k, hs)) + txt(250, 610, H.name, 20, 700, dark ? '#e9e4d8' : ink, 'middle');
    /* 다섯 모습: 너비를 재서 겹치지 않게 놓는다 */
    const V = VIEWS.map(([t, y]) => { const d = drawAs(k, { yaw: y }); return { t, d, e: extent(d) }; }), tot = V.reduce((a, v) => a + v.e[2] - v.e[0], 0), tall = Math.max(...V.map(v => -v.e[1])), deep = Math.max(0, ...V.map(v => v.e[3])), u = Math.min(1300 / tot, 416 / (tall + deep * .3)), gap = Math.min(80, (1376 - tot * u) / 4), left = 476 + (1380 - tot * u - gap * 4) / 2; let x = left;
    if (panel) s += `<rect x="452" y="124" width="1404" height="506" rx="18" fill="${panel}"/>`;
    s += `<rect x="${panel ? 452 : 470}" y="${base - 14}" width="${panel ? 1404 : 1386}" height="24" fill="${dark ? '#fff' : '#000'}" opacity="${dark ? .07 : .05}"/>`; /* 발밑 타원 그림자 대신 바닥 */
    for (const y of [c.headTop].filter(v => v != null)) s += `<path d="M470 ${base - y * u}H1850" stroke="${dark ? '#50616f' : '#b9bab6'}" stroke-width="1.5" stroke-dasharray="3 7"/>`;
    for (const v of V) { const w = (v.e[2] - v.e[0]) * u, X = x - v.e[0] * u, m = x + w / 2; s += at(X, base, u, wrap(k, v.d)) + txt(n(m), 610, v.t, 16, 600, dark ? '#c9d2d8' : '#4b5053', 'middle'); x += w + gap; }
    /* 표정 아홉 */
    const fb = c.faceBox, W = 188, Hh = 188; c.faces.forEach((f, i) => { const X = 64 + i * 200.5, Y = 656, U = Hh / fb.h, id = `o${k}${i}`; s += `<clipPath id="${id}"><rect x="${X}" y="${Y}" width="${W}" height="${Hh}" rx="14"/></clipPath><rect x="${X}" y="${Y}" width="${W}" height="${Hh}" rx="14" fill="${panel || '#fff'}" ${panel ? '' : 'opacity=".6"'}/><g clip-path="url(#${id})">${at(X + W / 2 + (fb.x || 0) * U, Y + Hh + fb.y * U, U, wrapF(k, drawAs(k, { yaw: f.yaw, face: f.face, tilt: f.tilt, bust: 1, ...(f.o || {}) })))}</g>` + txt(X + W / 2, Y + Hh + 26, f.name, 16, 700, ink, 'middle'); });
    /* 색과 지킬 것 */
    s += `<path d="M64 896H1856" stroke="#000" opacity=".12"/>`; c.palette.slice(0, 8).forEach(([t, a, b], i) => { const X = 64 + (i % 4) * 232, Y = 918 + (i / 4 | 0) * 58; s += `<clipPath id="p${k}${i}"><rect x="${X}" y="${Y}" width="46" height="40" rx="6"/></clipPath><g clip-path="url(#p${k}${i})"><rect x="${X}" y="${Y}" width="26" height="40" fill="${a}"/><rect x="${X + 26}" y="${Y}" width="20" height="40" fill="${b}"/></g>` + txt(X + 56, Y + 17, t, 15, 600, '#33383a') + txt(X + 56, Y + 35, a, 13); });
    c.marks.slice(0, 4).forEach((m, i) => { const X = 1010 + (i % 2) * 430, Y = 944 + (i / 2 | 0) * 58; s += txt(X, Y, i + 1, 17, 800, c.accent || '#E8573A') + txt(X + 24, Y, m, 17, 500, '#33383a'); });
    s += txt(64, 1054, '석스 캐릭터 시트', 14, 500, '#7b8083') + txt(1856, 1054, `${k}_sheet_R1 · 2026.12.24`, 14, 500, '#7b8083', 'end');
    return `<div class="wrap" data-id="${k}"><svg viewBox="0 0 1920 1080">${s}</svg></div>`;
  }
  /* 모음 */
  function grid(mode) { const cols = +q.get('n') || Math.min(8, Math.ceil(Math.sqrt(ids.length * 1.5))), W = 1920 / cols, H = W * 1.16, rows = Math.ceil(ids.length / cols), name = !q.get('noname'); let s = `<defs><filter id="solid"><feColorMatrix type="matrix" values="0 0 0 0 .1  0 0 0 0 .1  0 0 0 0 .1  0 0 0 9 0"/></filter></defs><rect width="1920" height="${rows * H}" fill="#ECEBE6"/>`; ids.forEach((k, i) => { const c = Cards[k], o = heroOf(k).o, d = drawAs(k, o), e = extent(d), u = Math.min(W * .8 / (e[2] - e[0]), H * .72 / (e[3] - e[1])), X = (i % cols) * W, Y = (i / cols | 0) * H, dark = st(k) === 'glow' && mode !== 2; s += `<defs>${defs(k)}</defs><rect x="${X + 5}" y="${Y + 5}" width="${W - 10}" height="${H - 10}" rx="${W * .05}" fill="${mode === 2 ? '#fff' : dark ? (c.night || '#1b2836') : (c.stage || c.bg || '#fff')}"/>` + (mode === 2 ? `<g filter="url(#solid)">` : '<g>') + at(X + W / 2 - (e[0] + e[2]) / 2 * u, Y + H * .84 - Math.max(0, e[3]) * u, u, mode === 2 ? d : wrap(k, d)) + '</g>' + txt(X + W / 2, Y + H * .94, name ? c.name : '', W * .075, 700, dark ? '#eee' : '#26292b', 'middle'); }); return `<div class="wrap"><svg viewBox="0 0 1920 ${rows * H}">${s}</svg></div>`; }
  /* 배경 없는 그림 하나하나. 온몸은 모두 같은 배율이고 foot이 발 닿는 자리라 게임에서 그대로 바꿔 끼울 수 있다.
     size: 가장 큰 온몸 그림의 긴 변(픽셀). 얼굴은 size/2 정사각형. 돌려주는 값: [{ id, name, svg, w, h, foot }] */
  const VID = ['front', 'front34', 'side', 'back34', 'back'], FID = { 평소: 'calm', 기쁨: 'joy', '크게 웃음': 'laugh', 장난: 'trick', 놀람: 'surprise', 당황: 'fluster', 슬픔: 'sad', 화남: 'angry', 무서움: 'scared' };
  function parts(k, size = 1024) {
    const c = Cards[k], H = heroOf(k), P = [['hero', '대표 자세', H.o], ...VIEWS.map(([t, y], i) => [VID[i], t, { yaw: y }])].map(([id, name, o]) => { const d = drawAs(k, o); return { id, name, d, e: extent(d) }; });
    const pad = (c.top || 3) * (st(k) === 'glow' ? .09 : .04), u = size / Math.max(...P.map(p => Math.max(p.e[2] - p.e[0], p.e[3] - p.e[1]) + pad * 2)), head = (w, h) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><defs>${defs(k)}</defs>`;
    const out = P.map(({ id, name, d, e }) => { const w = Math.ceil((e[2] - e[0] + pad * 2) * u), h = Math.ceil((e[3] - e[1] + pad * 2) * u), x = (pad - e[0]) * u, y = (pad - e[1]) * u; return { id, name, w, h, foot: [Math.round(x), Math.round(y)], svg: head(w, h) + at(x, y, u, wrap(k, d)) + '</svg>' }; });
    const q2 = Math.round(size / 2), fb = c.faceBox, U = q2 / fb.h;
    c.faces.forEach((f, i) => out.push({ id: 'face_' + (FID[f.name] || i + 1), name: f.name, w: q2, h: q2, svg: head(q2, q2) + at(q2 / 2 + (fb.x || 0) * U, q2 + fb.y * U, U, wrapF(k, drawAs(k, { yaw: f.yaw, face: f.face, tilt: f.tilt, bust: 1, ...(f.o || {}) }))) + '</svg>' }));
    return out;
  }
  /* 그림 한 장을 PNG로 */
  const png = p => new Promise((ok, no) => { const im = new Image(); im.onload = () => { const v = document.createElement('canvas'); v.width = p.w; v.height = p.h; v.getContext('2d').drawImage(im, 0, 0, p.w, p.h); v.toBlob(b => b ? ok(b) : no(new Error('그림을 만들지 못함')), 'image/png'); }; im.onerror = () => no(new Error('그림을 읽지 못함')); im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(p.svg); });

  if (window.GALLERY) return window.GALLERY({ one, parts, png, info, roster, seed, styles: Kit.STYLES, draw: { wrap, wrapF, defs, extent, at, heroOf, st } }); /* 고르는 화면(index.html)은 여기서 받아 쓴다 */
  try { out.innerHTML = q.get('m') ? grid(+q.get('m')) : ids.map(one).join(''); } catch (e) { console.error(e.stack); } probe.remove(); document.body.dataset.done = 1;
})();
