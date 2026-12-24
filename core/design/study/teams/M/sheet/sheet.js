/* 시트 짜기: 모델, 표정, 자세와 크기. ?c=nari&p=1 이면 그 장만 */
(function () {
  const q = new URLSearchParams(location.search), only = +q.get('p') || 0, ids = q.get('c') ? [q.get('c')] : Object.keys(Cards), out = document.getElementById('out');
  const box = (l, t, w, h, s, c = '', st = '') => `<div class="${c}" style="left:${l}px;top:${t}px;width:${w}px;${h ? `height:${h}px;` : ''}${st}">${s}</div>`;
  /* x,y 자리에 캐릭터 원점(발 가운데)을 놓고 u 픽셀을 한 단위로 그린다 */
  const at = (x, y, u, s) => `<g transform="translate(${x} ${y}) scale(${u})">${s}</g>`, canvas = s => `<svg style="left:0;top:0" width="1920" height="1080" viewBox="0 0 1920 1080">${s}</svg>`;
  const txt = (x, y, s, z = 16, w = 500, c = '#6b7073', a = 'start') => `<text x="${x}" y="${y}" font-size="${z}" font-weight="${w}" fill="${c}" text-anchor="${a}">${s}</text>`;
  const frame = (k, c, p, title, body) => `<div class="wrap" data-id="${k}-${p}"><section class="sheet" style="background:${c.bg}">${body}<div class="nm">${c.name}<small>${c.role}</small></div><div class="ttl">${title}</div><div class="foot"><span>석스 캐릭터 시트</span><span>${k}_${['model', 'expr', 'pose'][p - 1]}_R1 · 2026.12.24</span></div></section></div>`;
  const VIEWS = [['정면', 0], ['3/4 앞', 38], ['옆', 90], ['3/4 뒤', 142], ['뒤', 180]];

  function model(k, c) {
    const u = 545 / c.top * (c.k || 1), base = 704, X = i => c.xs ? c.xs[i] : 330 + i * 322, sh = y => (c.shift ? c.shift(y) : 0) * u; let s = '';
    c.lines.forEach(([y, n]) => { s += `<path d="M150 ${base - y * u}H1856" stroke="#b9bab6" stroke-width="1.5" stroke-dasharray="3 7"/>` + txt(140, base - y * u + 5, n, 15, 500, '#7b8083', 'end'); });
    for (let i = 0; i < c.heads; i++) { const one = c.headTop / c.heads * u, a = base - c.headTop * u + i * one, h = Math.min(one, base - a); s += `<rect x="1846" y="${a}" width="10" height="${h}" fill="${i % 2 ? '#fff' : '#9a9d9c'}"/>` + txt(1866, a + h / 2 + 6, i + 1, 15, 600); }
    VIEWS.forEach(([n, y], i) => { s += `<ellipse cx="${X(i) + sh(y)}" cy="${base + 3}" rx="${(c.sole || .55) * u}" ry="9" fill="#000" opacity=".1"/>` + at(X(i) + sh(y), base, u, c.draw({ yaw: y })) + txt(X(i), base + 42, n, 17, 600, '#4b5053', 'middle'); });
    s += `<path d="M64 776H1856" stroke="#cfcfca"/>`;
    /* 색표: 왼쪽 밝은 곳, 오른쪽 그늘 */
    s += txt(64, 818, '색', 19, 700, '#26292b') + txt(98, 818, '왼쪽 밝은 곳, 오른쪽 그늘', 15);
    c.palette.forEach(([n, a, b], i) => { const x = 64 + (i % 3) * 172, y = 838 + (i / 3 | 0) * 62; s += `<path d="M${x + 6} ${y}h20v40h-20a6 6 0 0 1-6-6v-28a6 6 0 0 1 6-6z" fill="${a}"/><path d="M${x + 26} ${y}h14a6 6 0 0 1 6 6v28a6 6 0 0 1-6 6h-14z" fill="${b}"/>` + txt(x + 56, y + 17, n, 15, 600, '#33383a') + txt(x + 56, y + 36, a, 13); });
    s += c.close ? c.close({ at, txt }) : '';
    s += txt(1530, 818, '꼭 지킬 것', 19, 700, '#26292b'); c.marks.forEach((m, i) => { s += txt(1530, 856 + i * 40, i + 1, 17, 800, c.accent) + txt(1554, 856 + i * 40, m, 17, 500, '#33383a'); });
    return frame(k, c, 1, '모델 시트', canvas(s));
  }
  function expr(k, c) {
    const W = 1802 / 3, H = 296, f = c.faceBox; let s = '', ov = '';
    c.faces.forEach((e, i) => { const x = 64 + (i % 3) * W, y = 116 + (i / 3 | 0) * (H + 6), u = H / f.h, id = `fc${k}${i}`; s += `<clipPath id="${id}"><rect x="${x}" y="${y}" width="${W - 10}" height="${H}" rx="14"/></clipPath><rect x="${x}" y="${y}" width="${W - 10}" height="${H}" rx="14" fill="#fff" opacity=".55"/><g clip-path="url(#${id})">${at(x + (c.faceX || 205), y + H + f.y * u, u, c.draw({ yaw: e.yaw, face: e.face, tilt: e.tilt, bust: 1, ...(e.o || {}) }))}</g>` + txt(x + (c.noteX || 392), y + 132, e.name, 28, 800, '#26292b'); ov += `<div class="t" style="left:${x + (c.noteX || 392)}px;top:${y + 146}px;width:170px;font-size:17px">${e.note}</div>`; });
    return frame(k, c, 2, '표정 시트', canvas(s) + ov);
  }
  function pose(k, c) {
    const u = 470 / c.top * (c.pk || c.k || 1), base = 700, k2 = c.k || 1; let s = '';
    c.poses.forEach((p, i) => { const x = 290 + i * 446, X = x + (p.x || 0) * u; s += `<ellipse cx="${X}" cy="${base + 3}" rx="${(c.sole || .55) * 1.1 * u}" ry="9" fill="#000" opacity=".1"/>` + at(X, base, u, c.draw(p.o)) + txt(x, base + 50, p.name, 22, 800, '#26292b', 'middle') + txt(x, base + 78, p.note, 17, 500, '#5b6063', 'middle'); });
    s += `<path d="M64 808H1856" stroke="#cfcfca"/>` + txt(64, 850, '크기', 19, 700, '#26292b');
    for (const [h, x] of [[48, 292], [96, 378], [180, 520]]) s += at(x, 1016, h / c.top, c.draw({ yaw: 20 }));
    s += txt(64, 884, '작아져도 남는 것', 15, 600) + c.small.split(', ').map((v, i) => txt(64, 910 + i * 24, v, 15)).join('');
    s += txt(620, 850, '윤곽', 19, 700, '#26292b') + `<g style="filter:brightness(0) opacity(.86)">${[0, 38, 90].map((y, i) => at(745 + i * 160, 1016, 180 / c.top, c.draw({ yaw: y }))).join('')}</g>`;
    s += txt(1210, 850, '밝은 곳과 어두운 곳', 19, 700, '#26292b') + `<rect x="1210" y="868" width="300" height="158" rx="12" fill="#fff"/><rect x="1530" y="868" width="326" height="158" rx="12" fill="#22333b"/>` + at(1360, 1012, 134 / c.top, c.draw({ yaw: 20 })) + `<g style="filter:${['3px 0', '-3px 0', '0 3px', '0 -3px'].map(v => `drop-shadow(${v} 0 #f6efe0)`).join(' ')}">${at(1620, 1012, 134 / c.top, c.draw({ yaw: 20 }))}</g>` + txt(1700, 944, '어두운 곳에서는', 15, 600, '#e9e4d8') + txt(1700, 966, '밝은 테두리를 두른다', 15, 500, '#e9e4d8');
    return frame(k, c, 3, '자세와 크기', canvas(s));
  }
  ids.forEach(k => { const c = Cards[k];[model, expr, pose].forEach((f, i) => { if (!only || only === i + 1) out.insertAdjacentHTML('beforeend', f(k, c)); }); });
  const fit = () => document.querySelectorAll('.wrap').forEach(w => { const z = Math.min(1, document.documentElement.clientWidth / 1920); w.style.width = 1920 * z + 'px'; w.style.height = 1080 * z + 'px'; w.firstElementChild.style.transform = `scale(${z})`; }); fit(); addEventListener('resize', fit);
})();
