// 토란잎 그늘과 분홍 한 벌
const W = 930, H = 1024;
const P = {
  main: { sky: '#2a9bd6', sky2: '#58b4e0', edge: '#ebe357', water: '#2f3275', d: '#0c2322', m: '#17382f', l: '#2c5a39', vein: '#4d8a55', one: '#f59abb', two: '#ffffff', skin: '#e6b08c', ink: '#ffffff', far: '#1f5f78', gold: '#6d8a30', teal: '#1f6b68' },
  a: { sky: '#cfe9f6', sky2: '#eef8fb', edge: '#dcefc4', water: '#9ccbd8', d: '#3f8a46', m: '#5cab53', l: '#86c96a', vein: '#c4e79d', one: '#f59abb', two: '#ffffff', skin: '#e6b08c', ink: '#24512d', far: '#7fc0a8', gold: '#b5d65c', teal: '#5fae8f' },
  b: { sky: '#f08a4b', sky2: '#f7b267', edge: '#ffe08a', water: '#7a2f3a', d: '#2a1420', m: '#4a1f2c', l: '#7a3434', vein: '#b0573f', one: '#f59abb', two: '#ffffff', skin: '#e6b08c', ink: '#ffffff', far: '#9a4a45', gold: '#a85c30', teal: '#6a2a4a' },
};
function leaf(c, x, y, s, rot, p, tone, r, hue = p.l) {
  at(c, x, y, s, () => {
    const d = 'M0 0C-34-50-108-52-132 6C-152 62-92 138 0 214C92 138 152 62 132 6C108-52 34-50 0 0Z';
    fill(c, d, grad(c, -130, -30, 120, 190, tone ? [[0, hue], [.6, mix(hue, p.d, .62)], [1, p.d]] : [[0, p.m], [.6, p.d], [1, p.d]]));
    c.save(); c.clip(new Path2D(d));
    fill(c, 'M0 0C40 60 30 140 0 214C92 138 152 62 132 6C108-52 34-50 0 0Z', al(p.d, .38));
    for (let k = 0; k < 6; k++) { const t = 18 + k * 30; line(c, `M0 ${t}Q-50 ${t + 6} ${-120 + k * 14} ${t - 34 + k * 14}M0 ${t}Q50 ${t + 6} ${120 - k * 14} ${t - 34 + k * 14}`, al(p.vein, tone ? .7 : .32), 2.4); }
    line(c, 'M0 0L0 210', al(p.vein, tone ? .9 : .45), 4);
    c.restore();
  }, rot, s * (.86 + r() * .2));
}
function draw(c, p) {
  const r = rng(41);
  box(c, 0, 0, W, H, grad(c, 0, 0, 0, 660, [[0, p.sky], [.8, p.sky], [1, p.sky2]]));
  box(c, 0, 606, W, 60, grad(c, 0, 600, 0, 660, [[0, al(p.edge, 0)], [.55, p.edge], [1, p.edge]]));
  box(c, 0, 658, W, 366, p.water);
  for (let i = 0; i < 46; i++) { const y = 662 + r() * 90; box(c, r() * W, y, 30 + r() * 120, 2 + r() * 3, al(p.edge, .16)); }
  // 먼 잎 줄
  for (let i = 0; i < 40; i++) { const x = i * 25 - 10, h = 10 + r() * 26; line(c, `M${x} 668Q${x + 4} ${656 - h} ${x + 6} ${650 - h}`, p.far, 2.4); at(c, x + 6, 650 - h, .13 + r() * .06, (k) => fill(k, 'M0 0C-34-50-108-52-132 6C-152 62-92 138 0 214C92 138 152 62 132 6C108-52 34-50 0 0Z', p.far), r() - .5); }
  const stem = (x0, y0, x1, y1, w) => line(c, `M${x0} ${y0}Q${(x0 + x1) / 2 + (x1 - x0) * .4} ${(y0 + y1) / 2 + 40} ${x1} ${y1}`, p.d, w);
  // 뒤쪽 키 큰 잎
  [[60, 860, 150, 300, .72, .5, 0], [800, 900, 716, 330, .74, -.4, 0], [250, 880, 292, 392, .4, -.35, 1], [660, 860, 632, 452, .36, .4, 0]].forEach(([a, b, x, y, s, q, t]) => { stem(a, b, x, y, 7 * s + 5); leaf(c, x, y, s, q, p, t, r); });
  // 사람: 분홍 우비 한 벌, 잎 하나를 우산처럼 들었다
  at(c, 462, 676, 1.0, () => {
    dot(c, 0, 4, 52, al(p.d, .55), 9);
    box(c, -15, -30, 11, 32, p.skin); box(c, 6, -30, 11, 32, p.skin);
    box(c, -19, -14, 18, 19, p.edge, 5); box(c, 3, -14, 18, 19, p.edge, 5);
    fill(c, 'M-20-112Q0-126 20-112L42-24Q0-10-42-24Z', p.one);
    fill(c, 'M4-118Q14-118 20-112L42-24Q22-14 8-15Z', al(p.water, .18));
    line(c, 'M18-104Q38-104 38-136', p.one, 13); dot(c, 38, -141, 6, p.skin);
    line(c, 'M-18-104Q-38-84-32-60', p.one, 12); dot(c, -32, -55, 5.5, p.skin);
    dot(c, 0, -134, 20, p.one, 22); fill(c, 'M-17-124Q-24-150 0-160Q24-150 17-124Z', p.one);
    line(c, 'M40-60Q44-140 24-196', p.l, 5);
  });
  leaf(c, 486, 482, .5, .28, p, 1, r, p.gold);
  // 앞쪽 큰 잎
  [[-20, 1040, 60, 96, 1.42, -.42, 1], [960, 1040, 846, 60, 1.5, .5, 1], [330, 1060, 250, 24, .98, .3, 0], [700, 1050, 640, 40, .66, -.5, 1]].forEach(([a, b, x, y, s, q, t]) => { stem(a, b, x, y, 11 * s + 3); leaf(c, x, y, s, q, p, t, r); });
  // 발치의 잎
  for (let i = 0; i < 27; i++) { const t = i / 27, y = 726 + t * 236 + r() * 30, x = (i * 377) % 1000 - 30, s = .26 + t * .72; if (Math.abs(x - 462) < 90 && y < 760) continue; leaf(c, x, y, s, -1.3 + r() * 2.6, p, i % 5 !== 1, r, [p.l, p.m, p.teal, p.m, p.d].map(q => mix(q, p.d, t * .55))[i % 5]); }
  for (let i = 0; i < 9; i++) dot(c, 60 + (i * 263) % 520, 742 + (i * 97) % 200, 3.4, p.edge);
  grain(c, W, H, .07);
  T(c, '여름이\n키보다\n컸다', 860, 838, 58, p.ink, 'Gowun Batang', 700, 'right', -.02);
  T(c, '2026년 8월', 72, 966, 21, p.ink, 'Pretendard', 600);
}
