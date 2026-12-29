/* 원형 그래프와 기둥 그래프. 이름표가 겹치지 않게 놓는다. 다른 파일이 필요 없다.
   Round.draw(칸, 조각들, {mode:'pie'|'bar', on:[id…], mid:[큰 글, 작은 글], pick:fn})
   조각: {id, w(비중), fam(계열), nm(짧은 이름), full(긴 이름)} — 넣은 순서대로 12시부터 시계 방향 */
export const Round = (() => {
  /* 계열마다 진한 것부터. 초록·노랑(답)과 빨강·파랑(주가)은 쓰지 않는다 */
  const FAM = {
    회사: ['#6b4119', '#935f2b', '#b27f49', '#cba476', '#e0c7a6', '#7f7a4a', '#b5ae7c'],
    'AI·보안': ['#43408a', '#7672b8', '#aaa7d6'],
    반도체: ['#8a2f6e', '#b8699f', '#d6a3c6'],
    바이오: ['#0f6a78', '#5f9fa9'],
    채권혼합: ['#b9b6af', '#d2cfc9'],
    지수: ['#2e2d33', '#6a6870', '#a3a1a8'],
    현금: ['#dddbd6', '#ebe9e5'],
  };
  const mix = (h, t) => '#' + [1, 3, 5].map((i) => Math.round(parseInt(h.slice(i, i + 2), 16) * (1 - t) + 255 * t).toString(16).padStart(2, '0')).join('');
  const lum = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((v) => (v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)).reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0);
  const ink = (h) => (lum(h) > .3 ? '#1a191d' : '#ffffff');
  function paint(items) { const n = {}; return items.map((s) => { const L = FAM[s.fam] || FAM.현금, k = n[s.fam] = (n[s.fam] ?? -1) + 1; return { ...s, c: L[Math.min(k, L.length - 1)] }; }); }
  /* 한쪽 이름표를 위아래로 벌린다. y는 가운데, h는 높이. 칸을 넘지 않고 순서도 바뀌지 않는다 */
  function spread(L, top, bot, gap) {
    L.sort((a, b) => a.y - b.y); let p = top;
    for (const l of L) { l.y = Math.max(l.y, p + l.h / 2); p = l.y + l.h / 2 + gap; }
    p = bot; for (let i = L.length - 1; i >= 0; i--) { const l = L[i]; l.y = Math.min(l.y, p - l.h / 2); p = l.y - l.h / 2 - gap; }
    return !L.length || L[0].y - L[0].h / 2 >= top - 1; }
  const P = (cx, cy, r, a) => [cx + r * Math.sin(a), cy - r * Math.cos(a)];
  function arc(cx, cy, r0, r1, a, b) { const g = b - a > Math.PI ? 1 : 0, f = (v) => v.map((x) => x.toFixed(1)).join(' ');
    if (b - a > 6.28) return arc(cx, cy, r0, r1, a, a + Math.PI) + arc(cx, cy, r0, r1, a + Math.PI, a + 6.2826); const q = b - a > Math.PI ? 1 : 0;
    return `M${f(P(cx, cy, r1, a))}A${r1} ${r1} 0 ${q} 1 ${f(P(cx, cy, r1, b))}L${f(P(cx, cy, r0, b))}A${r0} ${r0} 0 ${q} 0 ${f(P(cx, cy, r0, a))}Z`; }
  /* 긴 이름은 뜻이 끊기는 곳에서만 줄을 바꾼다 */
  const cut = (t) => t.replace(/(미국|글로벌|코리아|필라델피아|반도체|나스닥|다우존스|핵심공정|테크|배당|커버드콜|타겟|국채|액티브|합성|TOP\d+|S&P500|나스닥100|TR)(?=[^\s)])/g, '$1<wbr>');
  const tag = (s, dim, cls) => `<button type="button" class="rl ${cls}${dim ? ' dim' : ''}" data-id="${s.id}"><b>${+s.w.toFixed(1)}<i>%</i></b><span>${s.nm}</span>${s.full ? `<small>${cut(s.full)}</small>` : ''}</button>`;

  function draw(box, raw, o = {}) {
    box._r = [raw, o]; if (!box._ro) { box._ro = new ResizeObserver(() => { const k = box.clientWidth + ',' + box.clientHeight; if (k !== box._k) draw(box, ...box._r); }); box._ro.observe(box); document.fonts?.ready.then(() => draw(box, ...box._r)); }
    box._k = box.clientWidth + ',' + box.clientHeight;
    const W = box.clientWidth, H = box.clientHeight, S = paint(raw).filter((s) => s.w > 0), T = S.reduce((a, s) => a + s.w, 0), on = o.on?.length ? new Set(o.on) : null, off = (s) => on && !on.has(s.id);
    if (!W || !H) return; box.classList.add('round'); box.classList.remove('short', 'tiny');
    (o.mode === 'bar' ? bar : pie)(box, S, T, W, H, off, o);
    box.onclick = (e) => { const b = e.target.closest('[data-id]'); if (b && o.pick) o.pick(b.dataset.id); }; }

  function pie(box, S, T, W, H, off, o) {
    let a = 0; S.forEach((s) => { s.a = a; a += s.w / T * 2 * Math.PI; s.b = a; s.m = (s.a + s.b) / 2; });
    const out = !o.bare && W >= (o.min || 660);                              /* 좁으면 이름표를 바깥에 두지 않고 아래 목록으로 */
    const lane = out ? Math.max(136, Math.min(236, W * .215)) : 0, R = Math.max(40, Math.min((H - (out ? 28 : 12)) / 2, (W - 2 * lane - (out ? 62 : 8)) / 2)), cx = W / 2, cy = H / 2, r0 = R * (out ? .6 : R < 100 ? .3 : o.bare ? .28 : .38), up = Math.max(8, R * .055);
    const fill = (s) => (off(s) ? '#e3e1dd' : s.c);
    let g = S.map((s) => `<path data-id="${s.id}" d="${arc(cx, cy, r0, off(s) ? R - up : R, s.a, s.b)}" fill="${fill(s)}" stroke="${S.length > 1 ? '#fff' : fill(s)}" stroke-width="${S.length > 1 ? 3 : 0}"/>`).join('');
    /* 조각 안의 비중과 이름: 네 귀퉁이가 조각 안에 들어가는 가장 큰 크기를 찾는다. 이름이 길면 두 줄로 나눈다 */
    const z = 1, cv = (draw._c ||= document.createElement('canvas').getContext('2d')), wd = (t, f) => { cv.font = `800 ${f}px "Pretendard Variable",Pretendard,sans-serif`; return cv.measureText(t.replace(/\d/g, '0')).width; };
    const fits = (s, L, pf, nf, rr) => { const [x, y] = P(cx, cy, rr, s.m), lh = nf * 1.18, h = pf * 1.12 + L.length * lh; let t = y - h / 2; const rows = [[wd(pf ? +s.w.toFixed(1) + '%' : '', pf), pf * 1.12], ...L.map((l) => [wd(l, nf), lh])], out2 = [];
      for (const [w, hh] of rows) { for (const px of [x - w / 2, x + w / 2]) for (const py of [t + 1, t + hh - 1]) { const dx = px - cx, dy = cy - py, r = Math.hypot(dx, dy); let a = Math.atan2(dx, dy); if (a < 0) a += 2 * Math.PI; const pad = 3 / r; if (r > (off(s) ? R - up : R) - 3 || r < r0 + 3 || (S.length > 1 && (a < s.a + pad || a > s.b - pad))) return null; } out2.push([x, t + hh / 2]); t += hh; } return out2; };
    const half = (n) => { if (n.includes(' ')) return [n.split(' ')]; const m = n.match(/^(필라델피아|나스닥|미국|글로벌|AI사이버|AI|스페이스)(.+)$/); return m ? [[m[1], m[2]]] : []; };
    const inn = S.map((s) => { if (out || S.length < 2) return ''; const c = off(s) ? '#3d3a41' : ink(s.c); let hit = null, L = [];
      for (const [pf, nf] of [[17, 14], [16, 13.5], [15, 13], [14, 13], [13, 13], [13, 12], [12.5, 11.5], [12, 11]]) { for (const nm of [[s.nm], ...half(s.nm)]) { for (const k of [.5, .56, .62, .68, .74, .44]) if (!hit) { const g2 = fits(s, nm, pf * z, nf * z, r0 + (R - r0) * k); if (g2) { hit = [g2, pf * z, nf * z]; L = nm; } } } if (hit) break; }
      if (!hit) for (const pf of [17, 15, 13]) for (const k of [.55, .66, .76, .84]) { const g2 = hit ? null : fits(s, [], pf * z, 0, r0 + (R - r0) * k); if (g2) hit = [g2, pf * z, 0]; }
      if (!hit) return ''; const [g2, pf, nf] = hit; return `<text x="${g2[0][0]}" y="${g2[0][1]}" fill="${c}" class="rin" style="font-size:${pf}px">${+s.w.toFixed(1)}%</text>` + L.map((l, i) => `<text x="${g2[i + 1][0]}" y="${g2[i + 1][1]}" fill="${c}" class="rnm" style="font-size:${nf}px">${l}</text>`).join(''); }).join('');
    box.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${S.map((s) => `${s.nm} ${s.w}%`).join(', ')}"></svg>${o.mid && (out || R >= 100) ? `<div class="rmid" style="left:${cx}px;top:${cy}px;width:${r0 * 1.62}px"><b style="font-size:${Math.max(17, r0 * .5)}px">${o.mid[0]}</b><span style="font-size:${Math.max(r0 < 40 ? 11 : 13, Math.min(19, r0 * .135))}px">${String(o.mid[1]).replace(/([가-힣]{4,})(반도체)$/, '$1 $2')}</span></div>` : ''}${out ? S.map((s) => tag(s, off(s), s.m < Math.PI ? 'rt' : 'lt')).join('') : ''}`;
    if (out) { const el = [...box.querySelectorAll('.rl')], L = S.map((s, i) => { el[i].style.width = lane + 'px'; return { s, e: el[i], h: el[i].offsetHeight, y: P(cx, cy, R, s.m)[1], r: s.m < Math.PI }; });
      let tight = 0; for (const gap of [12, 7, 3]) { L.forEach((l) => { l.y = P(cx, cy, R, l.s.m)[1]; }); if (spread(L.filter((l) => l.r), 0, H, gap) & spread(L.filter((l) => !l.r), 0, H, gap)) { tight = 1; break; } }
      const nx = !box.classList.contains('short') ? 'short' : !box.classList.contains('tiny') ? 'tiny' : '';
      if (!tight && nx) { box.classList.add(nx); return pie(box, S, T, W, H, off, o); }   /* 모자라면 긴 이름을 빼고, 그래도 모자라면 비중과 이름을 한 줄로 */
      L.forEach((l) => { const x = l.r ? cx + R + 31 : cx - R - 31, [px, py] = P(cx, cy, (off(l.s) ? R - up : R) + 4, l.s.m); l.e.style.top = l.y - l.h / 2 + 'px'; l.e.style.left = (l.r ? x : x - lane) + 'px';
        const ty = l.y - l.h / 2 + 15, bx = x + (l.r ? -12 : 12);
        g += `<path d="M${px} ${py}L${bx} ${ty}L${x + (l.r ? -4 : 4)} ${ty}" fill="none" stroke="${off(l.s) ? '#d5d3cf' : '#8d8a86'}" stroke-width="1.25"/>`; }); }
    box.querySelector('svg').innerHTML = g + inn; }

  function bar(box, S, T, W, H, off, o) {
    const ph = W < 520, x0 = ph ? 78 : Math.min(150, W * .2), bw = ph ? 74 : Math.min(190, W * .26), gap = 3, HH = H - 4; let y = 2;
    S.forEach((s) => { s.y = y; s.hh = s.w / T * HH; y += s.hh; });
    box.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${S.map((s) => `${s.nm} ${s.w}%`).join(', ')}"></svg>` + S.map((s) => tag(s, off(s), 'rt bt')).join('');
    let g = S.map((s) => { const f = off(s) ? '#e3e1dd' : s.c; return `<rect data-id="${s.id}" x="${x0}" y="${s.y}" width="${off(s) ? bw - 14 : bw}" height="${Math.max(2, s.hh - gap)}" fill="${f}"/>`; }).join('');
    const el = [...box.querySelectorAll('.rl')], lx = x0 + bw + (ph ? 18 : 26), L = S.map((s, i) => { el[i].style.width = W - lx + 'px'; return { s, e: el[i], h: el[i].offsetHeight, y: s.y + el[i].offsetHeight / 2 }; });
    const nx = !box.classList.contains('short') ? 'short' : !box.classList.contains('tiny') ? 'tiny' : ''; if (!spread(L, 0, H, 3) && nx) { box.classList.add(nx); return bar(box, S, T, W, H, off, o); }
    L.forEach((l) => { l.e.style.left = lx + 'px'; l.e.style.top = l.y - l.h / 2 + 'px'; const a = l.s.y + Math.min(15, l.s.hh / 2), b = l.y - l.h / 2 + 15; if (Math.abs(a - b) > 3) g += `<path d="M${x0 + bw + 3} ${a}L${lx - 5} ${b}" stroke="#8d8a86" stroke-width="1.25"/>`; });
    const hit = S.filter((s) => !off(s)); if (hit.length < S.length && o.mid) { let i = 0; const runs = []; S.forEach((s, k) => { if (off(s)) return; const p = runs.at(-1); if (p && p[1] === k - 1) p[1] = k; else runs.push([k, k]); });
      runs.forEach(([p, q]) => { const t = S[p].y + 1, b = S[q].y + S[q].hh - gap - 1, x = x0 - 12; g += `<path d="M${x + 6} ${t}H${x}V${b}H${x + 6}" fill="none" stroke="#1a191d" stroke-width="2"/>`; if (runs.length === 1) g += `<text x="${x - 9}" y="${(t + b) / 2}" class="rsum" text-anchor="end">${o.mid[0].replace(/<[^>]+>/g, '')}</text>`; }); }
    box.querySelector('svg').innerHTML = g; }
  return { draw, paint, mix, cut, FAM, _spread: spread };
})();

