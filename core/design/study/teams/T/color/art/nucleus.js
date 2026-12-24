// 가장자리 없는 보랏빛 방: 핵 안으로 걸어 들어가기
const W = 930, H = 1024;
const P = {
  main: { far: '#0a3fc4', mid: '#0133ad', floor: '#00437f', low: '#022a63', pane: '#6b1ffb', core: '#a65cff', halo: '#3e2cd2', man: '#060a33', rim: '#a77bff', ink: '#dcd6ff' },
  a: { far: '#f2f4f8', mid: '#e3e8f0', floor: '#d5dbe6', low: '#bcc5d4', pane: '#6b1ffb', core: '#a65cff', halo: '#e9ecf4', man: '#060a33', rim: '#a77bff', ink: '#20264a' },
  b: { far: '#c81a0c', mid: '#a5120a', floor: '#8a2305', low: '#4a0d05', pane: '#ff3a12', core: '#ff5a24', halo: '#e02a0e', man: '#120201', rim: '#ff9a5e', ink: '#ffe0d2' },
};
const M = [[142, 924, 2.25, 0], [226, 862, 1.5, 1], [394, 812, .92, 2], [440, 818, 1.0, 1], [640, 796, .74, 0], [806, 902, 1.95, 2]];
function man(c, x, y, s, k, p) {
  c.drawImage(soft(W, H, 3, (c) => { c.globalAlpha = .4; fill(c, `M${x - 10 * s} ${y}L${x + 12 * s} ${y}L${x + (x - 465) * .12 + 26 * s} ${y + 62 * s}L${x + (x - 465) * .12 - 22 * s} ${y + 62 * s}Z`, p.man); }, 4), 0, 0, W, H);
  at(c, x, y, s, () => {
    const b = ['M-15-78Q-13-94 0-95Q14-94 16-78L17-42L12-40L11-2H2L0-38L-3-2H-12L-13-40L-18-42Z', 'M-14-76Q-12-92 0-93Q13-92 15-76L23-26Q0-18-22-26ZM-8-26H-2V-1H-9ZM4-26H10L11-1H4Z', 'M-15-78Q-13-94 0-95Q14-94 16-78L15-50L30-66L33-61L16-38L12-40L13-2H4L0-38L-4-2H-13L-13-40L-18-42Z'][k];
    // 핵 쪽 윤곽에 보랏빛이 먼저 닿고, 그 위에 남색 몸이 조금 비켜 선다
    const one = (q) => { fill(c, b, q); dot(c, 0, -106, 9.500, q, 11); if (k === 1) fill(c, 'M-11-106Q-12-120 0-119Q12-120 11-106L13-88H-13Z', q); else box(c, -3.5, -98, 7, 8, q); if (k === 0) box(c, -14, -84, 26, 32, q, 6); };
    const dx = Math.max(-1, Math.min(1, (478 - x) / 120)) * 1.1;
    c.save(); c.translate(dx, -1); c.globalAlpha = .75; one(p.rim); c.restore(); one(p.man);
  });
}
function draw(c, p) {
  box(c, 0, 0, W, H, grad(c, 0, 0, 0, H, [[0, p.mid], [.55, p.far], [.74, p.floor], [1, p.low]]));
  const cx = 478, cy = 430;
  c.imageSmoothingQuality = 'high'; const put = (b, f, k) => c.drawImage(soft(W, H, b, f, k), 0, 0, W, H);
  put(35, (x) => dot(x, cx, cy, 360, al(p.halo, .95), 300, -.18), 8); put(30, (x) => dot(x, cx, 850, 330, al(p.pane, .6), 84), 8);
  const n = 'M190 420C182 280 330 176 500 180C676 184 784 300 772 436C760 578 640 676 470 672C300 668 198 562 190 420Z';
  put(6.5, (x) => fill(x, n, rad(x, cx + 60, cy - 40, 60, 330, [[0, p.core], [.7, p.pane], [1, p.pane]])), 2);
  // 핵 안: 인 하나와 엷은 염색질
  c.save(); c.clip(new Path2D(n)); const r = rng(77);
  put(6, (q) => { for (let i = 0; i < 26; i++) { const a = r() * TAU, d = Math.sqrt(r()) * 230, x = cx + Math.cos(a) * d * 1.15, y = cy + Math.sin(a) * d; line(q, `M${x} ${y}q${40 - r() * 80} ${40 - r() * 80} ${70 - r() * 140} ${50 - r() * 100}`, al(p.halo, .3), 14 + r() * 18); } }, 2);
  put(4.5, (x) => dot(x, 580, 356, 58, al(p.halo, .95), 48, .3), 2); c.restore();
  M.slice().sort((a, b) => a[1] - b[1]).forEach(m => man(c, ...m, p));
  grain(c, W, H, .035);
  T(c, '핵 안으로 걸어 들어가기', 465, 94, 46, p.ink, 'Hahmlet', 500, 'center', -.03);
  T(c, '사람이 세균만 해지면 세포핵은 큰 방만 하다', 465, 136, 22, p.ink, 'Pretendard', 500, 'center');
}
