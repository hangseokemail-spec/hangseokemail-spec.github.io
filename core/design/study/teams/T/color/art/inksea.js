// 먹 물결과 파랑, 산호빛 등대
const W = 390, H = 844;
const P = {
  main: { sea: '#0f9ad0', sky: '#a9dff2', cloud: '#ffffff', ink: '#070809', one: '#f0604d', lamp: '#ffd54a', white: '#ffffff' },
  a: { sea: '#7cc7e6', sky: '#dff3fb', cloud: '#ffffff', ink: '#2f86b8', one: '#f0604d', lamp: '#ffd54a', white: '#ffffff' },
  b: { sea: '#5b4bb0', sky: '#f4b6c8', cloud: '#ffe9ef', ink: '#140c2b', one: '#ffb03b', lamp: '#fff2a8', white: '#ffffff' },
};
function draw(c, p) {
  const r = rng(23), top = 206;
  box(c, 0, 0, W, H, p.sky);
  fill(c, 'M210 96Q214 66 244 70Q256 40 290 52Q322 40 334 72Q366 70 364 96Z', p.cloud); fill(c, 'M-20 150Q-10 126 18 132Q34 112 58 128Q80 126 82 150Z', p.cloud);
  // 등대
  at(c, 318, 212, 1, () => { fill(c, 'M-34 6L-24-10H26L40 6Z', p.ink); fill(c, 'M-13-10L-9-74H9L13-10Z', p.white); fill(c, 'M-12-28L-10.900-46H10.900L12-28Z', p.one); box(c, -13, -80, 26, 7, p.ink); box(c, -8, -98, 16, 18, p.lamp); fill(c, 'M-12-98L0-112L12-98Z', p.one); });
  box(c, 0, top, W, H, p.sea);
  // 물결: 아래로 올수록 크고 드물다. 고래가 있는 자리는 물결이 비켜 간다
  const whale = (x, y) => { const u = (x - 196) / 184, v = (y - 590) / 92; return u * u + v * v < 1; };
  const boat = (x, y) => Math.abs(x - 150) < 56 && Math.abs(y - 392) < 40;
  for (let i = 0; i < 290; i++) {
    const t = i / 330, y = top + 4 + Math.pow(t, 1.75) * 660, n = (y - top) / 640, len = 12 + n * 128, x = r() * (W + 120) - 60, w = 2 + n * 13;
    if (whale(x, y) || whale(x + len * .4, y) || whale(x - len * .4, y) || boat(x, y) || boat(x + len / 2, y) || boat(x - len / 2, y)) continue;
    const a = -.16 + (r() - .5) * .3, pts = []; for (let k = 0; k <= 12; k++) { const u = k / 12 - .5; pts.push([x + u * len, y + u * len * a + Math.sin(u * 5 + i) * (1 + n * 6)]); }
    brush(c, pts, w, p.ink, r);
  }
  // 고래 그림자
  at(c, 196, 590, 1, () => {
    fill(c, 'M-128 6C-116-48-40-66 34-52C76-44 100-26 120-22C132-42 150-56 168-54C158-38 156-22 148-10C158 4 164 22 170 38C150 34 132 20 120 4C96 22 60 48 6 54C-60 60-122 46-128 6Z', p.ink);
    fill(c, 'M-10 44C-2 76 24 92 52 92C40 76 34 58 34 42Z', p.ink);
    dot(c, -88, -8, 6, p.white); dot(c, -87, -8, 3, p.ink);
    line(c, 'M-122 20Q-88 34-52 26', p.sea, 3); [0, 1, 2, 3, 4].forEach(k => line(c, `M${-104 + k * 18} ${38 + k * 1.5}q10 5 22 5`, p.sea, 2));
  }, -.1);
  // 종이배
  at(c, 150, 396, 1.02, () => { fill(c, 'M-42 0L42-6L26 24H-24Z', p.white); fill(c, 'M-20-1L2-44L22-4Z', p.white); line(c, 'M-20-1L2-44L22-4M2-44L0 23', al(p.ink, .85), 1.8); fill(c, 'M2-44V-64L22-57L2-50Z', p.one); });
  T(c, '고래는\n아직 모른다', 26, 62, 38, p.ink, 'Black Han Sans', 400, 'left', -.01);
  box(c, 26, 742, 338, 64, p.white, 32); T(c, '살살 노 젓기', 195, 783, 25, p.ink, 'Pretendard', 800, 'center');
  grain(c, W, H, .09);
}
