// 푸른 그늘에 떨어진 복숭아빛: 오후 네 시의 마당
const W = 930, H = 1024;
const P = {
  main: { sh: ['#28748f', '#1a5d74', '#0b3f57', '#50929b', '#a7b5a9', '#3d8795'], li: ['#f7cfa8', '#efb48e', '#c98f6e', '#fbe3c0', '#fff3da', '#f3c08f'], ink: '#fff3da' },
  a: { sh: ['#8b8178', '#6f675f', '#4c4640', '#a59b90', '#bdb5aa', '#978c81'], li: ['#f7cfa8', '#efb48e', '#c98f6e', '#fbe3c0', '#fff3da', '#f3c08f'], ink: '#fff3da' },
  b: { sh: ['#28748f', '#1a5d74', '#0b3f57', '#50929b', '#a7b5a9', '#3d8795'], li: ['#78bccf', '#5ea6bb', '#3b8298', '#a7dbe6', '#dff4f8', '#8accdc'], ink: '#eefafc' },
};
// k: 벽, 바닥, 가장 어두운 곳, 창틀, 흰 것, 문
function scene(c, k) {
  box(c, 0, 0, W, 700, k[0]); const r = rng(3);
  for (let j = 0; j < 20; j++) for (let i = 0; i < 9; i++) { const x = i * 116 - (j % 2) * 58, y = j * 35; box(c, x + 2, y + 2, 112, 31, mix(k[0], k[1], r() * .34)); }
  // 창
  box(c, 96, 210, 270, 330, k[4]); box(c, 112, 226, 238, 298, k[2]); box(c, 226, 226, 10, 298, k[4]); box(c, 112, 368, 238, 10, k[4]); box(c, 80, 536, 302, 22, k[3]);
  fill(c, 'M112 226H196Q178 330 112 392ZM350 226H266Q284 330 350 392Z', k[3]);
  [[128, 508, 26], [172, 500, 32], [292, 506, 28]].forEach(([x, y, s]) => { box(c, x, y - 4, s * 1.3, 32, k[1], 4); for (let i = 0; i < 9; i++) line(c, `M${x + s * .65} ${y}q${(i - 4) * 5} -26 ${(i - 4) * 10} ${-34 - (i % 3) * 14}`, k[5], 5); });
  // 문
  box(c, 640, 150, 220, 550, k[4]); box(c, 656, 166, 188, 534, k[5]); [[676, 190], [762, 190], [676, 360], [762, 360]].forEach(([x, y], i) => box(c, x, y, 64, i < 2 ? 148 : 150, k[1])); box(c, 676, 536, 150, 130, k[1]); dot(c, 826, 460, 8, k[4]);
  box(c, 616, 694, 268, 26, k[3]);
  // 바닥
  box(c, 0, 700, W, 324, k[1]); for (let j = 0; j < 7; j++) for (let i = 0; i < 9; i++) { const y = 704 + j * j * 5.500 + j * 14, h = 12 + j * 11, w = 104 + j * 16; box(c, (i - 4.5) * w + 465 + (j % 2) * w / 2, y, w - 4, h, mix(k[1], k[0], .25 + r() * .4)); }
  // 자전거: 문 옆에 기대 둔 아이 것
  at(c, 418, 742, 1.12, () => { const w = (x) => { c.strokeStyle = k[2]; c.lineWidth = 9; c.beginPath(); c.arc(x, 0, 60, 0, TAU); c.stroke(); for (let i = 0; i < 12; i++) line(c, `M${x} 0L${x + Math.cos(i * TAU / 12) * 56} ${Math.sin(i * TAU / 12) * 56}`, k[3], 1.6); dot(c, x, 0, 7, k[4]); }; w(-92); w(98); line(c, 'M-92 0L-46-76L52-84L8 0ZM-46-76L8 0M52-84L98 0M52-84L44-112', k[4], 9); line(c, 'M-46-76L-54-100', k[4], 8); fill(c, 'M-84-108Q-54-118-24-104Q-40-92-80-96Z', k[2]); line(c, 'M44-112Q58-128 82-118M44-112Q30-124 22-112', k[2], 8); fill(c, 'M62-104H122L112-58H72Z', k[4]); line(c, 'M66-90H118M69-74H115M84-102L88-60M102-102L98-60', k[0], 2.500); dot(c, 8, 0, 14, k[2]); line(c, 'M8 0L20 24M12 26H30', k[2], 7); });
  // 화분과 장화
  at(c, 214, 800, 1, () => { fill(c, 'M-56-60H56L42 50H-42Z', k[3]); box(c, -62, -72, 124, 20, k[4]); for (let i = 0; i < 15; i++) { const a = -2.700 + i * .16; brush(c, [0, .25, .5, .75, 1].map(t => [Math.cos(a) * 150 * t, -66 + Math.sin(a) * 170 * t + t * t * 46]), 22, i % 2 ? k[5] : k[2], r); } });
  at(c, 758, 756, 1, () => { [[0, 0], [46, 10]].forEach(([x, y]) => { fill(c, `M${x - 16} ${y - 66}H${x + 14}V${y - 12}Q${x + 40} ${y - 10} ${x + 40} ${y + 10}H${x - 16}Z`, k[4]); box(c, x - 17, y + 6, 58, 8, k[2]); }); });
}
function draw(c, p) {
  scene(c, p.sh);
  // 잎 사이로 든 볕: 모양은 하나, 색만 다른 같은 장면을 그 안에 그린다
  const L = document.createElement('canvas'), s = 2; L.width = W * s; L.height = H * s; const q = L.getContext('2d'); q.scale(s, s); scene(q, p.li);
  const M = document.createElement('canvas'); M.width = W * s; M.height = H * s; const m = M.getContext('2d'), r = rng(52); m.scale(s, s); m.filter = 'blur(8px)';
  for (let i = 0; i < 180; i++) { const t = r(), x = 930 - t * 880 + (r() - .5) * 260, y = 60 + t * 860 + (r() - .5) * 420, z = 7 + Math.pow(r(), 2) * 40; dot(m, x, y, z, '#fff', z * (.55 + r() * .3), -.7); }
  for (let i = 0; i < 9; i++) dot(m, 560 + (i * 71) % 300, 330 + (i * 97) % 420, 44, '#fff', 26, -.7);
  m.globalCompositeOperation = 'destination-out'; m.filter = 'blur(2.500px)';
  m.globalCompositeOperation = 'source-in'; m.filter = 'none'; m.setTransform(1, 0, 0, 1, 0, 0); m.drawImage(L, 0, 0);
  c.drawImage(M, 0, 0, W, H);
  T.lh = 1.24; T(c, '오후 네 시,\n자전거가 먼저 와 있었다', 60, 92, 48, p.ink, 'Gowun Batang', 700, 'left', -.03); T.lh = 1.3;
  T(c, '2026년 여름 앨범 열두째 장', 870, 984, 21, p.ink, 'Pretendard', 600, 'right');
  grain(c, W, H, .085);
}
