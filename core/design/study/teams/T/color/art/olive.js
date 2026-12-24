// 밤 금융 화면: 올리브와 황토에 맡기고 빨강과 파랑은 오르내림만
const W = 1366, H = 1024;
const P = {
  main: { bg: '#232922', pane: '#2e362b', mid: '#434129', olive: '#555c2e', moss: '#737946', oat: '#e6dcb4', dim: '#aaa57f', wood: '#b46b28', wood2: '#97561f', glow: '#eda95c', dark: '#1c1f18', up: '#ff6f5b', dn: '#6fb2ff' },
  a: { bg: '#0b1020', pane: '#141b31', mid: '#1f2a4a', olive: '#2a3f8a', moss: '#4d6fe8', oat: '#eef1ff', dim: '#8d98c4', wood: '#6a3df0', wood2: '#5530c9', glow: '#b39cff', dark: '#ffffff', up: '#ff6f5b', dn: '#6fb2ff' },
  b: { bg: '#1f1f1f', pane: '#2a2a2a', mid: '#393939', olive: '#4a4a4a', moss: '#7a7a7a', oat: '#ececec', dim: '#a3a3a3', wood: '#c9c9c9', wood2: '#b5b5b5', glow: '#ececec', dark: '#1c1c1c', up: '#ff6f5b', dn: '#6fb2ff' },
};
const N = [['가람전자', 71800, 1.8], ['누리바이오', 24350, -2.6], ['한들제약', 118500, .9], ['바른조선', 53200, 3.4], ['새별화학', 38650, -1.1], ['온누리은행', 46900, .3], ['물빛에너지', 9870, -3.2], ['다솜식품', 201500, 2.1]];
function draw(c, p) {
  const r = rng(64);
  box(c, 0, 0, W, H, p.bg);
  // 황토 차양
  for (let i = 0; i < 28; i++) { const x = i * 49; box(c, x, 0, 50, 104, i % 2 ? p.wood : p.wood2); fill(c, `M${x} 102H${x + 49}V112Q${x + 24.5} 140 ${x} 112Z`, i % 2 ? p.wood : p.wood2); }
  T(c, '저녁 장부', 44, 73, 48, p.dark, 'Do Hyeon', 400, 'left', -.01); T(c, '12월 23일 수요일', 1322, 68, 24, p.dark, 'Pretendard', 700, 'right');
  // 지수
  T(c, '누리 종합', 44, 194, 24, p.dim, 'Pretendard', 600); T(c, '2,748.31', 44, 282, 92, p.oat, 'Do Hyeon', 400, 'left', -.02); T(c, '▲ 11.52  (+0.42%)', 412, 278, 30, p.up, 'Pretendard', 800);
  const X = (i) => 44 + i * 13.3, n = 60, V = []; let v = 610; for (let i = 0; i < n; i++) { v += (r() - .56) * 34 - (i > 40 ? 2 : 0) + (i > 18 && i < 30 ? 9 : 0); V.push(v); } const lo = Math.min(...V), hi = Math.max(...V); V.forEach((q, i) => V[i] = 392 + (q - lo) / (hi - lo) * 208);
  box(c, 44, 318, 786, 402, p.pane);
  [380, 470, 560, 650].forEach(y => line(c, `M44 ${y}H830`, p.mid, 1.5));
  const d = V.map((y, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${y.toFixed(1)}`).join('');
  fill(c, d + 'L828.700 720L44 720Z', p.olive); fill(c, V.map((y, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${(y + 54 + Math.sin(i / 4) * 12).toFixed(1)}`).join('') + 'L828.700 720L44 720Z', al(p.moss, .5));
  line(c, d, p.oat, 4); dot(c, X(n - 1), V[n - 1], 10, p.up);
  ['10월', '11월', '12월'].forEach((s, i) => T(c, s, 60 + i * 266, 708, 19, p.oat, 'Pretendard', 700));
  // 종목
  T(c, '담아 둔 이름', 880, 194, 24, p.dim, 'Pretendard', 600);
  N.forEach(([s, w, q], i) => { const y = 226 + i * 62; if (i % 2 === 0) box(c, 866, y, 456, 62, p.pane); T(c, s, 884, y + 40, 24, p.oat, 'Pretendard', 700); T(c, w.toLocaleString('en-US'), 1120, y + 40, 22, p.dim, 'Pretendard', 600, 'right'); const k = q > 0 ? p.up : p.dn, L = Math.abs(q) * 11; box(c, q > 0 ? 1178 : 1178 - L, y + 20, L, 22, k); box(c, 1177, y + 10, 2, 42, p.moss); T(c, (q > 0 ? '+' : '-') + Math.abs(q).toFixed(1) + '%', 1310, y + 40, 21, k, 'Pretendard', 800, 'right'); });
  // 아래 칸
  box(c, 44, 752, 520, 228, p.mid); box(c, 44, 752, 520, 8, p.wood); T(c, '내일 볼 것 하나', 70, 802, 22, p.dim, 'Pretendard', 800); T.lh = 1.24; T(c, '바른조선\n넉 달 만의 새 계약', 70, 866, 46, p.glow, 'Do Hyeon', 400, 'left', -.01); T(c, '오전 10시 발표', 70, 962, 22, p.oat, 'Pretendard', 700);
  box(c, 588, 752, 242, 228, p.olive); T(c, '오른 이름', 612, 796, 22, p.oat, 'Pretendard', 700); T(c, '5', 612, 936, 146, p.oat, 'Do Hyeon', 400); T(c, '/ 8', 706, 936, 44, p.oat, 'Do Hyeon', 400);
  T(c, '거래는 줄고\n값은 조금 올랐다', 880, 806, 40, p.oat, 'Do Hyeon', 400, 'left', -.01); T.lh = 1.55; T(c, '큰 움직임은 배와 전지에서만 나왔다.\n나머지는 어제 자리에서 거의 멈췄다.\n이름과 숫자는 모두 지어낸 것이다.', 880, 898, 21, p.dim, 'Pretendard', 500); T.lh = 1.3;
  grain(c, W, H, .045);
}
