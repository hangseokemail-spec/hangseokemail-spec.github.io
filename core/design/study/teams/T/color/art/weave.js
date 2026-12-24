// 사진은 회색, 끼어든 칸만 그 면의 색: 신문 과학면
const W = 930, H = 1024;
const P = {
  main: { paper: '#f3eef8', tint: '#cfd0f4', hue: '#534fec', deep: '#1b1866', ink: '#17171a', g0: '#101112', g1: '#b0b2b1', g2: '#eef0ee' },
  a: { paper: '#ffffff', tint: '#ffe08a', hue: '#ff5d3a', deep: '#0c5c6b', ink: '#17171a', g0: '#0b1b3a', g1: '#c98f5a', g2: '#fff1d6' },
  b: { paper: '#f7f9ea', tint: '#d9efa4', hue: '#a4d63f', deep: '#21420b', ink: '#17171a', g0: '#101112', g1: '#b0b2b1', g2: '#eef0ee' },
};
const S = 93; // 한 칸
function moon(c, k0, k1, k2) {
  const cx = 540, cy = 520, R = 372, r = rng(8);
  box(c, 0, 0, W, H, k0); for (let i = 0; i < 90; i++) dot(c, r() * W, r() * H, .6 + r() * 1.3, al(k2, .7));
  c.save(); c.beginPath(); c.arc(cx, cy, R, 0, TAU); c.clip();
  box(c, cx - R, cy - R, R * 2, R * 2, rad(c, cx + 150, cy - 160, 40, 640, [[0, k2], [.35, k1], [.8, mix(k1, k0, .65)], [1, k0]]));
  c.save(); c.filter = 'blur(10px)'; for (let i = 0; i < 18; i++) dot(c, cx - 260 + r() * 520, cy - 260 + r() * 520, 24 + r() * 60, al(mix(k1, k0, .55), .32), 16 + r() * 40, r() * 3); c.restore();
  for (let i = 0; i < 520; i++) { const a = r() * TAU, q = Math.sqrt(r()), x = cx + Math.cos(a) * q * R, y = cy + Math.sin(a) * q * R, f = Math.sqrt(Math.max(.02, 1 - q * q)), s = 2.5 + Math.pow(r(), 7) * 44; at(c, x, y, 1, () => { dot(c, 0, 0, s * f, al(mix(k1, k0, .7), .5), s); dot(c, -s * .22 * f, s * .1, s * .8 * f, al(mix(k1, k2, .3), .55), s * .82); }, a); }
  box(c, cx - R, cy - R, R * 2, R * 2, rad(c, cx + 190, cy - 200, 250, 760, [[0, al(k0, 0)], [.6, al(k0, .5)], [1, al(k0, .96)]])); c.restore();
}
// 보랏빛 칸은 껍질이 두꺼운 뒤쪽에만 모은다. 칸의 차례: . 사진, # 진한 색, + 옅은 색, o 색을 입힌 사진, _ 종이
const G = ['_________.', '_________.', '...#......', '..#+......', '.#.o......', '.#........', '.##.......', '..+#......', '______....', '______....', '______..._'];
function draw(c, p) {
  moon(c, p.g0, p.g1, p.g2);
  G.forEach((l, j) => [...l].forEach((q, i) => {
    const x = i * S, y = j * S; if (q === '.') return;
    if (q === 'o') { c.save(); c.beginPath(); c.rect(x, y, S * 2, S * 2); c.clip(); moon(c, p.deep, p.hue, p.paper); c.restore(); return; }
    box(c, x, y, S + .5, S + .5, q === '#' ? p.hue : q === '+' ? p.tint : p.paper);
  }));
  T(c, '과학', 36, 142, 124, p.ink, 'Pretendard', 800, 'left', -.07); T(c, '12월 24일 목요일', 820, 62, 21, p.ink, 'Pretendard', 600, 'right'); T(c, '한 주에 한 번, 하늘을 봅니다', 820, 92, 21, p.ink, 'Pretendard', 500, 'right');
  T.lh = 1.16; T(c, '달은 뒤쪽 껍질이\n더 두껍다', 36, 818, 64, p.ink, 'Pretendard', 800, 'left', -.055); T.lh = 1.5;
  T(c, '지구에서 보이는 쪽보다 보이지 않는\n쪽의 지각이 평균으로 더 두껍다.\n탐사선이 잰 중력에서 드러났다.', 36, 942, 17.500, p.ink, 'Pretendard', 500); T.lh = 1.3;
  T(c, '달 표면은 상상해 그린 그림', 330, 990, 14.500, p.ink, 'Pretendard', 500);
  grain(c, W, H, .06);
}
