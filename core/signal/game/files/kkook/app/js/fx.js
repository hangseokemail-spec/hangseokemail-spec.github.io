// 이펙트: 솜털·단추·실밥·별·글자. 그리는 양은 260개를 넘지 않고, 느린 기기에서는 절반으로 줄인다.
(function (root) {
  const P = [], TX = []; let shakeT = 0, shakeA = 0, calm = false, lite = false;
  const COT = new Image(); COT.src = 'img/cotton.webp'; const WD = [];
  function cot(g, i, x, y, z, a) { if (!COT.naturalWidth) return; const c = Math.cos(a), s = Math.sin(a); g.save(); g.transform(c, s, -s, c, x, y); g.drawImage(COT, i * 140, 0, 140, 140, -z / 2, -z / 2, z, z); g.restore(); }
  const R = (a, b) => a + Math.random() * (b - a);
  function add(o) { if (P.length > 260) P.shift(); P.push(Object.assign({ t: 0, life: .7, vx: 0, vy: 0, g: 600, r: 0, vr: R(-6, 6), s: 6, drag: 1.5 }, o)); }
  // 글자 획(가로 세로 0~1)을 따라 솜 자리를 놓는다
  const P1 = [[.06, .04, .94, .04], [.02, .42, .98, .42], [.32, .04, .32, .42], [.68, .04, .68, .42]], P2 = [[0, .05, .62, .05], [-.02, .5, .64, .5], [.18, .05, .18, .5], [.45, .05, .45, .5]], EO = [[.95, -.04, .95, .6], [.74, .27, .95, .27]], OO = [[-.04, .6, 1.04, .6], [.5, .46, .5, .6]], BB = x => [[x, 0, x, .5], [x + .25, 0, x + .25, .5], [x, .24, x + .25, .24], [x, .5, x + .25, .5]], RI = (x, y, r) => Array.from({ length: 12 }, (_, i) => { const a = i / 12 * 6.283, b = (i + 1) / 12 * 6.283; return [x + Math.cos(a) * r * 1.25, y + Math.sin(a) * r, x + Math.cos(b) * r * 1.25, y + Math.sin(b) * r]; });
  const GL = {}; for (const [ch, ls] of Object.entries({ 폭: [...P1, ...OO, [.18, .78, .82, .78], [.82, .78, .82, 1.04]], 퐁: [...P1, ...OO, ...RI(.5, .9, .15)], 펑: [...P2, ...EO, ...RI(.52, .84, .17)], 뻥: [...BB(-.04), ...BB(.36), ...EO, ...RI(.52, .84, .17)] })) { const p = []; for (const [a, b, x, y] of ls) { const n = Math.max(1, Math.round(Math.hypot(x - a, y - b) / .085)); for (let i = 0; i <= n; i++) { const u = a + (x - a) * i / n, v = b + (y - b) * i / n; if (!p.some(q => Math.hypot(q[0] - u, q[1] - v) < .05)) p.push([u, v]); } } GL[ch] = p; }
  const F = {
    set calm(v) { calm = v; }, get calm() { return calm; },
    fluff(x, y, n, sp = 160, col = '#fffaf0', up = 0) { if (calm) n = Math.ceil(n / 3); for (let i = 0; i < n; i++) { const a = R(0, 6.3), v = R(.3, 1) * sp; add({ k: 'fluff', x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v * .7 - up, g: 60, s: R(3, 9), life: R(.5, 1.15), col, drag: 3.2 }); } },
    threads(x, y, n, col) { if (calm) n = Math.ceil(n / 3); for (let i = 0; i < n; i++) add({ k: 'thread', x, y, vx: R(-230, 230), vy: R(-380, -90), g: 720, s: R(9, 18), life: R(.5, .9), col: col || '#ffd45c' }); },
    buttons(x, y, n) { if (calm) n = Math.ceil(n / 3); const c = [['#ffc93d', '#c67c10'], ['#ff6f61', '#a92f2a'], ['#3ec6b4', '#0f7468'], ['#9b7bff', '#5431b0']]; for (let i = 0; i < n; i++) add({ k: 'btn', x, y, vx: R(-260, 260), vy: R(-480, -160), g: 980, s: R(6, 10), life: R(.8, 1.2), c: c[i % 4] }); },
    stars(x, y, n, sp = 240) { if (calm) n = Math.ceil(n / 3); for (let i = 0; i < n; i++) { const a = i / n * 6.283 + R(-.2, .2); add({ k: 'star', x, y, vx: Math.cos(a) * sp * R(.6, 1), vy: Math.sin(a) * sp * R(.6, 1), g: 80, s: R(5, 10), life: R(.4, .8), col: i % 3 ? '#ffe27a' : '#fff', drag: 4 }); } },
    // 솜과 천 조각이 한 칸에서 터져 나온다
    burst(x, y, s, f, n, big = 1, dir = 0) {
      const m = calm ? 0 : Math.max(1, Math.round(n * (lite ? .5 : 1)));
      for (let i = 0; i < m; i++) { const a = R(-3, -.14) + dir * .35, v = R(4, 13) * s * big; add({ k: 'cot', i: Math.random() * 9 | 0, x: x + R(-.25, .25) * s, y: y + R(-.2, .2) * s, vx: Math.cos(a) * v, vy: Math.sin(a) * v, g: s * 24, r: R(0, 6.28), vr: R(-4, 4), s: R(.62, 1.2) * s * Math.sqrt(big), life: R(.6, 1.05) + big * .15, drag: 2.6 }); }
      if (!calm) for (const h of [0, 1]) add({ k: 'half', h, f, x: x + (h ? .2 : -.2) * s, y, vx: ((h ? 1 : -1) * R(2, 5.4) + dir * 2.6) * s * big, vy: -R(3.4, 7.8) * s * big, g: s * 26, vr: (h ? 1 : -1) * R(4, 13), s, life: R(.5, .8), drag: .8 });
      if (!calm && !lite) add({ k: 'thread', x, y, vx: R(-200, 200), vy: R(-360, -120), g: 720, s: s * .3, life: R(.5, .8), col: '#ffe9b8' });
    },
    cot(g, i, x, y, z) { cot(g, i, x, y, z, i); },
    set lite(v) { lite = v; }, get lite() { return lite; },
    // 솜 글자: 솜이 모여 폭, 퐁, 펑, 뻥이 되었다가 흩어진다
    word(ch, x, y, w, life) { const p = GL[ch], n = calm ? 2 : lite ? 2 : 1; if (!p) return; if (WD.length > 1) WD.shift(); WD.push({ t: 0, life, w, x, y, p: p.filter((_, i) => i % n === 0).map(([u, v], i) => ({ u, v, i: i * 5 % 9, a: i * 2.4, d: R(0, .07), ox: R(-.9, .9), oy: R(.5, 1.3) })) , n }); },
    chips(x, y, n, col) { for (let i = 0; i < n; i++) add({ k: 'chip', x, y, vx: R(-200, 200), vy: R(-300, -60), g: 900, s: R(4, 9), life: R(.4, .8), col }); },
    ring(x, y, r, col = '#ffe9a8', life = .35) { P.push({ k: 'ring', x, y, t: 0, life, s: r, col, vx: 0, vy: 0, g: 0, r: 0, vr: 0, drag: 0 }); },
    text(x, y, s, size, col = '#fff', life = .95) { TX.push({ x, y, s, size, col, t: 0, life }); if (TX.length > 5) TX.shift(); },
    shake(a) { if (!calm) { shakeA = Math.min(8, a); shakeT = .2; } },
    get off() { if (shakeT <= 0) return [0, 0]; const k = shakeA * (shakeT / .2); return [Math.sin(shakeT * 95) * k * .6, Math.cos(shakeT * 78) * k]; },
    clear() { P.length = TX.length = WD.length = 0; },
    step(dt) { shakeT = Math.max(0, shakeT - dt); for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; p.t += dt; if (p.t > p.life) { P.splice(i, 1); continue; } const d = Math.exp(-p.drag * dt); p.vx *= d; p.vy = p.vy * d + p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.r += p.vr * dt; } for (let i = WD.length - 1; i >= 0; i--) if ((WD[i].t += dt) > WD[i].life) WD.splice(i, 1); for (let i = TX.length - 1; i >= 0; i--) { TX[i].t += dt; if (TX[i].t > TX[i].life) TX.splice(i, 1); } },
    draw(g) {
      for (const p of P) { const k = p.t / p.life, a = k < .6 ? 1 : (1 - k) / .4; g.save(); g.globalAlpha = Math.max(0, a); g.translate(p.x, p.y); g.rotate(p.r);
        if (p.k === 'cot') { const z = p.s * Math.min(1, .35 + p.t * 9); g.rotate(-p.r); cot(g, p.i, 0, 0, z, p.r); }
        else if (p.k === 'half') { g.scale(Math.cos(k * 7) || .01, 1); const q = root.Art.cell(p.f, 0), w = q.width, z = p.s; g.drawImage(q, p.h * w / 2, 0, w / 2, q.height, -z / 4, -z / 2, z / 2, z); }
        else if (p.k === 'fluff') { cot(g, (p.s * 7 | 0) % 9, 0, 0, p.s * 2.8 * (1 - k * .3), 0); }
        else if (p.k === 'thread') { g.strokeStyle = p.col; g.lineWidth = 2.4; g.lineCap = 'round'; g.beginPath(); g.moveTo(-p.s, 0); g.bezierCurveTo(-p.s * .3, -p.s * .8, p.s * .3, p.s * .8, p.s, 0); g.stroke(); }
        else if (p.k === 'btn') root.Art.button(g, 0, 0, p.s, p.c[0], p.c[1]);
        else if (p.k === 'star') { g.fillStyle = p.col; const s = p.s * (1 - k * .5); g.beginPath(); for (let i = 0; i < 10; i++) { const q = i % 2 ? s * .45 : s, b = i * Math.PI / 5; g.lineTo(Math.sin(b) * q, -Math.cos(b) * q); } g.fill(); }
        else if (p.k === 'chip') { g.fillStyle = p.col; g.beginPath(); g.moveTo(-p.s, -p.s * .4); g.lineTo(p.s * .7, -p.s * .6); g.lineTo(p.s * .5, p.s * .7); g.fill(); }
        else if (p.k === 'ring') { g.rotate(-p.r); g.strokeStyle = p.col; g.lineWidth = 9 * (1 - k); g.beginPath(); g.arc(0, 0, p.s * (1 - (1 - k) ** 3), 0, 7); g.stroke(); }
        g.restore(); }
      for (const w of WD) { const z = w.w * .15 * (w.n > 1 ? 1.35 : 1); for (const q of w.p) { const e = Math.max(0, Math.min(1, (w.t - q.d) / .2)), o = 1 + 1.6 * (e - 1) ** 3 + .6 * (e - 1) ** 2, l = Math.max(0, (w.t - w.life + .26) / .26); if (e <= 0) continue; g.globalAlpha = 1 - l; cot(g, q.i, w.x + (q.u - .5 + q.ox * (1 - o) + (q.u - .5) * l * .7) * w.w, w.y + (q.v - .5 + q.oy * (1 - o) + l * l * .5) * w.w, z * (.5 + .5 * o), q.a + l * 2); } } g.globalAlpha = 1;
      for (const t of TX) { const k = t.t / t.life, e = t.t < .13 ? .6 + t.t / .13 * .55 : t.t < .22 ? 1.15 - (t.t - .13) / .09 * .15 : 1; g.save(); g.globalAlpha = k > .7 ? (1 - k) / .3 : 1; g.translate(t.x, t.y - k * 26); g.scale(e, e); g.font = `${t.size}px "Gasoek One","Noto Sans KR",sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = t.size * .24; g.strokeStyle = '#1d1440'; g.strokeText(t.s, 0, 2); g.fillStyle = t.col; g.fillText(t.s, 0, 0); g.restore(); }
    }
  };
  root.FX = F;
})(window);
