// 그림자에 색을 흘리는 유리병 셋
const W = 930, H = 1024;
const P = {
  main: { bg: '#cdd1d9', bg2: '#b9bfca', sh: '#8f97b8', gl: '#ffffff', ink: '#2a2d45', liq: ['#1f8a4c', '#e8a01f', '#a5276f'], lo: ['#0e5a35', '#b4501a', '#5f1650'], cast: ['#7fd07a', '#ffd451', '#ee7fb0'], hot: '#fff6cf' },
  a: { bg: '#e9e9e9', bg2: '#dcdcdc', sh: '#8c8c8c', gl: '#ffffff', ink: '#222222', liq: ['#1f8a4c', '#e8a01f', '#a5276f'], lo: ['#0e5a35', '#b4501a', '#5f1650'], cast: ['#8c8c8c', '#8c8c8c', '#8c8c8c'], hot: '#a2a2a2' },
  b: { bg: '#262b45', bg2: '#1d2138', sh: '#14172a', gl: '#c9d2f2', ink: '#eef0fb', liq: ['#1f8a4c', '#e8a01f', '#a5276f'], lo: ['#0e5a35', '#b4501a', '#5f1650'], cast: ['#4fc06a', '#ffc43a', '#e0569a'], hot: '#fff3c0' },
};
const FL = 'M-26-262H26V-170C26-150 92-62 100-28C106-6 92 0 74 0H-74C-92 0-106-6-100-28C-92-62-26-150-26-170Z';
const LQ = 'M-57-108H57C80-74 96-46 99-26C103-8 90-1 74-1H-74C-90-1-103-8-99-26C-96-46-80-74-57-108Z';
function flask(c, x, y, s, p, i, r) {
  // 그림자: 병을 바닥에 눕혀 왼쪽 아래로 민 것
  c.save(); c.translate(x, y - 8 * s); c.transform(1, 0, .98, -.62, 0, 0); c.scale(s, s);
  c.globalAlpha = .92; fill(c, FL, p.sh);
  c.save(); c.clip(new Path2D(FL)); box(c, -110, -262, 220, 264, grad(c, 0, 0, 0, -262, [[0, p.cast[i]], [.3, p.cast[i]], [.72, al(mix(p.cast[i], p.sh, .45), .85)], [1, al(p.sh, 0)]]));
  c.filter = 'blur(9px)'; dot(c, 8, -46, 58, p.hot, 24, -.1); c.filter = 'blur(3px)'; line(c, 'M-70-20Q-10-66 66-86', p.hot, 7); line(c, 'M-40-8Q20-36 82-40', al(p.hot, .8), 4); c.restore();
  c.filter = 'blur(2px)'; line(c, 'M-13-250V-168C-13-146-44-118-52-108', al(p.bg, .85), 7); c.filter = 'none'; line(c, 'M-26-262H26', p.bg, 5);
  c.restore(); c.globalAlpha = 1; c.filter = 'none';
  at(c, x, y, s, () => {
    fill(c, FL, al(p.gl, .34));
    fill(c, LQ, grad(c, -100, 0, 100, -30, [[0, p.lo[i]], [.3, p.liq[i]], [.62, mix(p.liq[i], p.cast[i], .5)], [.86, p.liq[i]], [1, p.lo[i]]]));
    c.save(); c.clip(new Path2D(LQ)); fill(c, 'M-100-2C-40-22 30-26 100-60V0H-100Z', al(p.lo[i], .5)); c.filter = 'blur(5px)'; fill(c, 'M30-100C52-70 64-46 66-22L46-20C44-50 30-76 14-100Z', al(p.hot, .6)); c.filter = 'none'; c.restore();
    dot(c, 0, -108, 57, mix(p.liq[i], p.cast[i], .55), 9); dot(c, 6, -109, 42, al(p.hot, .35), 5);
    line(c, FL, al(p.gl, .95), 4.500); line(c, 'M-22-250V-172C-22-150-84-66-91-34', al(p.gl, .8), 5); line(c, 'M20-240V-176C22-160 48-122 62-100', al(p.sh, .8), 3);
    dot(c, 0, -262, 28, al(p.gl, .5), 6); c.strokeStyle = p.gl; c.lineWidth = 5; c.beginPath(); c.ellipse(0, -262, 28, 6.500, 0, 0, TAU); c.stroke();
    fill(c, 'M58-46Q70-30 70-16L62-14Q60-32 52-44Z', '#ffffff');
  });
}
function draw(c, p) {
  const r = rng(5);
  box(c, 0, 0, W, H, grad(c, W, 0, 0, H, [[0, p.bg], [1, p.bg2]]));
  // 붓 자국 바탕
  for (let i = 0; i < 260; i++) { const x = r() * W, y = r() * H, L = 60 + r() * 130, a = -.5 + r() * .5, pts = []; for (let k = 0; k < 7; k++) pts.push([x + k / 6 * L, y + k / 6 * L * a]); brush(c, pts, 8 + r() * 16, al(r() < .5 ? p.gl : p.sh, .05 + r() * .05), r); }
  flask(c, 676, 352, 1.02, p, 0, r); flask(c, 450, 604, 1.16, p, 1, r); flask(c, 726, 846, 1.3, p, 2, r);
  grain(c, W, H, .05);
  T(c, '빛은 지나온 곳의\n색을 데려간다', 54, 104, 54, p.ink, 'Gowun Batang', 700, 'left', -.03);
  T(c, '잎에서 뽑은 색소', 56, 214, 23, p.ink, 'Pretendard', 600);
  [['엽록소', 802, 338], ['카로티노이드', 312, 570], ['안토시아닌', 572, 800]].forEach(([s, x, y], i) => T(c, s, x, y, 25, p.ink, 'Pretendard', 700, i ? 'right' : 'left'));
}
