// 그림. art/ 폴더의 그림이 있으면 그것을, 없으면 접힌 면을 코드로 그린 임시 그림을 쓴다
const Art = (() => {
  const cv = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c };
  const mix = (a, b, t) => { const p = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)), x = p(a), y = p(b); return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join('') };
  const lit = (c, l) => l > 0 ? mix(c, '#ffffff', l) : mix(c, '#07123d', -l);
  function poly(g, pts, col) { g.fillStyle = g.strokeStyle = col; g.lineWidth = .6; g.lineJoin = 'round'; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.fill(); g.stroke() }
  // 좌우가 같은 면은 한쪽만 적는다. 빛은 왼쪽 위에서 온다
  function pair(g, pts, c, l) { poly(g, pts, lit(c, l + .1)); poly(g, pts.map(([x, y]) => [-x, y]), lit(c, l - .14)) }
  const S = 3;
  function make(w, h, f) { const c = cv(w * S, h * S), g = c.getContext('2d'); g.scale(S, S); g.translate(w / 2, h / 2); f(g); return { img: c, w, h } }
  const eyes = (g, x, y, r) => { for (const s of [-1, 1]) { g.fillStyle = '#fff'; g.beginPath(); g.ellipse(s * x, y, r, r * 1.05, 0, 0, 7); g.fill(); g.fillStyle = '#10163a'; g.beginPath(); g.ellipse(s * (x - r * .2), y + r * .15, r * .5, r * .62, 0, 0, 7); g.fill() } };
  const foes = [
    make(78, 64, g => { const c = '#ff8a1f'; pair(g, [[-4, -8], [-36, -28], [-30, 2]], c, .15); pair(g, [[-4, 0], [-30, 2], [-20, 24]], c, -.1); pair(g, [[0, -22], [-9, -6], [0, 24]], c, .3); eyes(g, 7, -8, 6) }),
    make(82, 64, g => { const c = '#12b886'; pair(g, [[-5, -10], [-22, -30], [-40, -6]], c, .1); pair(g, [[-5, -10], [-40, -6], [-26, 6]], c, -.05); pair(g, [[-5, -6], [-26, 6], [-10, 14]], c, -.22); pair(g, [[-3, -14], [-12, -30], [-11, -8]], c, .25); pair(g, [[0, -16], [-13, -6], [0, 26]], c, .1); eyes(g, 7, -4, 6.5) }),
    make(84, 66, g => { const c = '#ff3d7f'; pair(g, [[0, -26], [-40, 4], [0, 8]], c, .12); pair(g, [[0, 8], [-40, 4], [-12, 20]], c, -.12); pair(g, [[0, 6], [-5, 14], [0, 32]], c, .25); eyes(g, 10, -5, 6.5) }),
    make(78, 72, g => { const c = '#ffd21f'; for (const [a, b] of [[-32, -20], [-36, 6], [-24, 28], [-12, -34]]) pair(g, [[a, b], [a * .45 - 6, b * .7 - 8], [a * .45, b * .7 + 9]], c, .3); pair(g, [[0, -26], [-24, -10], [0, 4]], c, .2); pair(g, [[0, 4], [-24, -10], [-22, 14]], c, 0); pair(g, [[0, 4], [-22, 14], [0, 28]], c, -.15); eyes(g, 12, -4, 8) }),
    make(86, 78, g => { const c = '#8a4dff'; pair(g, [[-8, -4], [-42, -32], [-36, 8]], c, .1); pair(g, [[-8, -4], [-36, 8], [-14, 18]], c, -.16); pair(g, [[-5, -20], [-16, -38], [-14, -14]], c, .4); pair(g, [[0, -24], [-15, -14], [-11, 8], [0, 14]], c, .12); pair(g, [[0, 10], [-9, 8], [0, 36]], c, -.05); eyes(g, 7, -8, 6) })
  ];
  const tint = ['#ff8a1f', '#12b886', '#ff3d7f', '#ffd21f', '#8a4dff'];
  const plane = make(104, 96, g => { const c = '#dfe6ff'; pair(g, [[0, -46], [-50, 30], [-12, 18]], c, .5); pair(g, [[0, -46], [-12, 18], [0, 34]], c, -.05); pair(g, [[-12, 18], [-22, 44], [-3, 28]], c, .1) });
  const pilot = make(48, 48, g => { const f = '#8a5a3c'; pair(g, [[0, -4], [-13, 4], [-9, 22], [0, 22]], f, .05); g.fillStyle = f; for (const s of [-1, 1]) { g.beginPath(); g.arc(s * 11, -10, 5, 0, 7); g.fill() } pair(g, [[0, -24], [-14, -9], [0, -2]], '#f03a24', .08); pair(g, [[0, -2], [-14, -9], [-9, 1], [0, 4]], '#f03a24', -.12) });
  const glide = make(110, 84, g => { const f = '#8a5a3c'; pair(g, [[-7, -12], [-50, -26], [-38, 20], [-8, 14]], '#f4dfba', -.03); pair(g, [[-6, -14], [-52, -30], [-50, -22], [-8, -6]], f, 0); pair(g, [[0, -14], [-10, -8], [-8, 18], [0, 22]], f, .05); for (const s of [-1, 1]) { g.fillStyle = f; g.beginPath(); g.arc(s * 11, -18, 5, 0, 7); g.fill() } pair(g, [[0, -36], [-14, -20], [0, -12]], '#f03a24', .08); pair(g, [[0, -12], [-14, -20], [-9, -9], [0, -8]], '#f03a24', -.12) });
  const dart = make(16, 34, g => { pair(g, [[0, -16], [-7, 12], [-2, 8]], '#ffd84a', .45); pair(g, [[0, -16], [-2, 8], [0, 15]], '#ff9b1f', .1) });
  const ball = make(60, 60, g => { const n = 9, p = []; for (let i = 0; i < n; i++) { const a = i / n * 6.283, r = 23 + (i * 37 % 7); p.push([Math.cos(a) * r, Math.sin(a) * r]) } for (let i = 0; i < n; i++) { const m = [(i * 5 % 7 - 3) * 2, (i * 3 % 5 - 2) * 2]; poly(g, [p[i], p[(i + 1) % n], m], lit('#c9bda6', [.35, -.1, .15, -.3, .25, -.2, .05, -.35, .2][i])) } });
  const sheet = make(24, 24, g => { poly(g, [[-10, -10], [10, -10], [-10, 10]], '#ffffff'); poly(g, [[10, -10], [10, 10], [-10, 10]], '#bcd0ff') });
  const boss = make(300, 190, g => { const c = '#2447d6'; pair(g, [[0, -84], [-70, -52], [-46, 6], [0, -20]], c, .2); pair(g, [[-70, -52], [-146, -20], [-104, 18]], c, .06); pair(g, [[-70, -52], [-104, 18], [-46, 6]], c, -.05); pair(g, [[0, -20], [-46, 6], [0, 54]], c, .3); pair(g, [[-46, 6], [-104, 18], [-62, 58], [0, 54]], c, -.15); pair(g, [[0, 54], [-62, 58], [0, 92]], '#ffffff', -.12); eyes(g, 40, 2, 15) });
  // 각진 종이 구름
  const clouds = [0, 1, 2].map(k => make(260, 110, g => { let s = k * 77 + 5; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; const top = [], n = 8; for (let i = 0; i <= n; i++) { const t = i / n; top.push([-126 + 252 * t, 40 - Math.sin(t * 3.14) * (46 + r() * 40)]) } for (let i = 0; i < n; i++) { const m = [(top[i][0] + top[i + 1][0]) / 2 + r() * 14, 22 + r() * 12]; poly(g, [top[i], top[i + 1], m], i % 2 ? '#ffffff' : '#eef2ff'); poly(g, [top[i], m, [top[i][0] * .92, 46]], '#d3ddff'); poly(g, [top[i + 1], m, [top[i + 1][0] * .92, 46]], '#e2e9ff'); poly(g, [m, [top[i][0] * .92, 46], [top[i + 1][0] * .92, 46]], '#bccbfb') } }));
  const A = { foes, tint, plane, pilot, glide, dart, ball, sheet, boss, clouds, bg: {}, poly, lit, mix, real: false };
  // 캐릭터 시트에 맞춰 만든 그림. [이름, 화면 너비]. 높이는 그림 비율대로
  A.open = []; A.tint = ['#b9d91e', '#ff7a1f', '#ff4fa3', '#e0244f', '#2b3f9a', '#ffc91f'];
  const LIST = [['hanji', 256], ['foe0', 57.7], ['foe1', 83.8], ['foe2', 95.8], ['foe3', 115], ['foe4', 125], ['foe5', 200], ['open0', 57.7], ['open1', 83.8], ['open2', 95.8], ['open3', 115], ['open4', 125], ['open5', 200], ['ddakji', 39.2], ['boss', 347.7], ['cloud0', 230], ['cloud1', 230], ['cloud2', 130], ['ball', 62], ['station', 250], ['dart', 15], ['town', 390], ['hero', 100], ['bank', 86.5], ['jet', 52.8], ['torn', 88.5], ['glide', 82.5], ['tail', 24.2], ['bossC', 236], ['bossP', 232], ['bossW', 274], ['it_fan', 42], ['it_ddak', 42], ['it_bolt', 36], ['it_boom', 42], ['it_rocket', 24], ['it_pin', 38], ['it_ribbon', 22], ['it_shield', 40], ['it_magnet', 40], ['it_star', 42], ['it_bell', 38]];
  A.ready = Promise.all(LIST.map(([k, w]) => new Promise(ok => { const i = new Image(); i.onload = () => { const o = { img: i, w, h: w * i.naturalHeight / i.naturalWidth }, n = +k.slice(-1); if (/^foe/.test(k)) A.foes[n] = o; else if (/^open/.test(k)) A.open[n] = o; else if (/^cloud/.test(k)) A.clouds[n] = o; else A[k] = o; ok() }; i.onerror = ok; i.src = 'art/' + k + '.webp' })));
  return A;
})();
