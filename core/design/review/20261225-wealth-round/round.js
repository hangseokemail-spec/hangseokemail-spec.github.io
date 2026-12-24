/* 원형 그래프와 기둥 그래프. 이름표가 겹치지 않게 놓는다. 다른 파일이 필요 없다.
   Round.draw(칸, 조각들, {mode:'pie'|'bar', on:[id…], mid:[큰 글, 작은 글], pick:fn})
   조각: {id, w(비중), fam(계열), nm(짧은 이름), full(긴 이름)} — 넣은 순서대로 12시부터 시계 방향 */
const Round = (() => {
  /* 계열마다 진한 것부터. 초록·노랑(답)과 빨강·파랑(주가)은 쓰지 않는다 */
  const FAM = {
    넓은지수: ['#2e2d33', '#6a6870', '#a3a1a8'],
    업종: ['#8a2f6e', '#b15f98', '#d6a3c6'],
    회사: ['#935f2b', '#c0925e', '#dcbf9c'],
    현금채권: ['#c9c7c1', '#dddbd6', '#ebe9e5'],
  };
  const mix = (h, t) => '#' + [1, 3, 5].map((i) => Math.round(parseInt(h.slice(i, i + 2), 16) * (1 - t) + 255 * t).toString(16).padStart(2, '0')).join('');
  const lum = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((v) => (v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)).reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0);
  const ink = (h) => (lum(h) > .3 ? '#1a191d' : '#ffffff');
  function paint(items) { const n = {}; return items.map((s) => { const L = FAM[s.fam] || FAM.현금채권, k = n[s.fam] = (n[s.fam] ?? -1) + 1; return { ...s, c: L[Math.min(k, L.length - 1)] }; }); }
  /* 한쪽 이름표를 위아래로 벌린다. y는 가운데, h는 높이. 칸을 넘지 않고 순서도 바뀌지 않는다 */
  function spread(L, top, bot, gap) {
    L.sort((a, b) => a.y - b.y); let p = top;
    for (const l of L) { l.y = Math.max(l.y, p + l.h / 2); p = l.y + l.h / 2 + gap; }
    p = bot; for (let i = L.length - 1; i >= 0; i--) { const l = L[i]; l.y = Math.min(l.y, p - l.h / 2); p = l.y - l.h / 2 - gap; }
    return !L.length || L[0].y - L[0].h / 2 >= top - 1; }
  const P = (cx, cy, r, a) => [cx + r * Math.sin(a), cy - r * Math.cos(a)];
  function arc(cx, cy, r0, r1, a, b) { const g = b - a > Math.PI ? 1 : 0, f = (v) => v.map((x) => x.toFixed(1)).join(' ');
    if (b - a > 6.28) b = a + 6.2831; const q = b - a > Math.PI ? 1 : 0;
    return `M${f(P(cx, cy, r1, a))}A${r1} ${r1} 0 ${q} 1 ${f(P(cx, cy, r1, b))}L${f(P(cx, cy, r0, b))}A${r0} ${r0} 0 ${q} 0 ${f(P(cx, cy, r0, a))}Z`; }
  /* 긴 이름은 뜻이 끊기는 곳에서만 줄을 바꾼다 */
  const cut = (t) => t.replace(/(미국|글로벌|코리아|필라델피아|반도체|나스닥|다우존스|핵심공정|테크|배당|커버드콜|타겟|국채|액티브|합성|TOP\d+|S&P500|나스닥100|TR)(?=[^\s)])/g, '$1<wbr>');
  const tag = (s, dim, cls) => `<button type="button" class="rl ${cls}${dim ? ' dim' : ''}" data-id="${s.id}"><b>${s.w}<i>%</i></b><span>${s.nm}</span>${s.full ? `<small>${cut(s.full)}</small>` : ''}</button>`;

  function draw(box, raw, o = {}) {
    box._r = [raw, o]; if (!box._ro) { box._ro = new ResizeObserver(() => { const k = box.clientWidth + ',' + box.clientHeight; if (k !== box._k) draw(box, ...box._r); }); box._ro.observe(box); document.fonts?.ready.then(() => draw(box, ...box._r)); }
    box._k = box.clientWidth + ',' + box.clientHeight;
    const W = box.clientWidth, H = box.clientHeight, S = paint(raw), T = S.reduce((a, s) => a + s.w, 0), on = o.on?.length ? new Set(o.on) : null, off = (s) => on && !on.has(s.id);
    if (!W || !H) return; box.classList.add('round'); box.classList.remove('short', 'tiny');
    (o.mode === 'bar' ? bar : pie)(box, S, T, W, H, off, o);
    box.onclick = (e) => { const b = e.target.closest('[data-id]'); if (b && o.pick) o.pick(b.dataset.id); }; }

  function pie(box, S, T, W, H, off, o) {
    let a = 0; S.forEach((s) => { s.a = a; a += s.w / T * 2 * Math.PI; s.b = a; s.m = (s.a + s.b) / 2; });
    const out = W >= 520;                              /* 좁으면 이름표를 바깥에 두지 않고 아래 목록으로 */
    const lane = out ? Math.max(136, Math.min(236, W * .215)) : 0, R = Math.max(40, Math.min((H - 28) / 2, (W - 2 * lane - (out ? 62 : 28)) / 2)), cx = W / 2, cy = H / 2, r0 = R * .56, up = Math.max(8, R * .055);
    const fill = (s) => (off(s) ? mix(s.c, .74) : s.c);
    let g = S.map((s) => `<path data-id="${s.id}" d="${arc(cx, cy, r0, off(s) ? R - up : R, s.a, s.b)}" fill="${fill(s)}" stroke="#fff" stroke-width="3"/>`).join('');
    const inn = S.map((s) => { const span = (s.b - s.a) * (r0 + R) / 2; if (out || span < 40 || R < 80) return ''; const [x, y] = P(cx, cy, (r0 + R) / 2, s.m); return `<text x="${x}" y="${y}" fill="${ink(fill(s))}" class="rin">${s.w}</text>`; }).join('');
    box.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${S.map((s) => `${s.nm} ${s.w}%`).join(', ')}"></svg>${o.mid ? `<div class="rmid" style="left:${cx}px;top:${cy}px;width:${r0 * 1.62}px"><b style="font-size:${Math.max(17, r0 * .5)}px">${o.mid[0]}</b><span style="font-size:${Math.max(13, Math.min(19, r0 * .135))}px">${o.mid[1]}</span></div>` : ''}${out ? S.map((s) => tag(s, off(s), s.m < Math.PI ? 'rt' : 'lt')).join('') : ''}`;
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
    let g = S.map((s) => { const f = off(s) ? mix(s.c, .74) : s.c; return `<rect data-id="${s.id}" x="${x0}" y="${s.y}" width="${off(s) ? bw - 14 : bw}" height="${Math.max(2, s.hh - gap)}" fill="${f}"/>`; }).join('');
    const el = [...box.querySelectorAll('.rl')], lx = x0 + bw + (ph ? 18 : 26), L = S.map((s, i) => { el[i].style.width = W - lx + 'px'; return { s, e: el[i], h: el[i].offsetHeight, y: s.y + el[i].offsetHeight / 2 }; });
    const nx = !box.classList.contains('short') ? 'short' : !box.classList.contains('tiny') ? 'tiny' : ''; if (!spread(L, 0, H, 3) && nx) { box.classList.add(nx); return bar(box, S, T, W, H, off, o); }
    L.forEach((l) => { l.e.style.left = lx + 'px'; l.e.style.top = l.y - l.h / 2 + 'px'; const a = l.s.y + Math.min(15, l.s.hh / 2), b = l.y - l.h / 2 + 15; if (Math.abs(a - b) > 3) g += `<path d="M${x0 + bw + 3} ${a}L${lx - 5} ${b}" stroke="#8d8a86" stroke-width="1.25"/>`; });
    const hit = S.filter((s) => !off(s)); if (hit.length < S.length && o.mid) { let i = 0; const runs = []; S.forEach((s, k) => { if (off(s)) return; const p = runs.at(-1); if (p && p[1] === k - 1) p[1] = k; else runs.push([k, k]); });
      runs.forEach(([p, q]) => { const t = S[p].y + 1, b = S[q].y + S[q].hh - gap - 1, x = x0 - 12; g += `<path d="M${x + 6} ${t}H${x}V${b}H${x + 6}" fill="none" stroke="#1a191d" stroke-width="2"/>`; if (runs.length === 1) g += `<text x="${x - 9}" y="${(t + b) / 2}" class="rsum" text-anchor="end">${o.mid[0].replace(/<[^>]+>/g, '')}</text>`; }); }
    box.querySelector('svg').innerHTML = g; }
  return { draw, paint, mix, cut, FAM, _spread: spread };
})();
if (typeof window !== 'undefined') window.Round = Round;
