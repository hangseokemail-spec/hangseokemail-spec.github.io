// 아침 금융 화면: 재를 섞은 파스텔 하늘과 모래, 라임 한 조각
const W = 1366, H = 1024;
const P = {
  main: { top: '#c6c6d4', mid: '#dcc6d2', low: '#ecd9bd', sand: '#ecd7a9', far: '#b5aac6', near: '#8a7f9f', ink: '#28282c', dim: '#5c5660', lime: '#c3d94e', lime2: '#7f9a24', rind: '#f6f3cf', up: '#bb3a45', dn: '#3a6299', line: '#cbb583' },
  a: { top: '#a78bfa', mid: '#f472b6', low: '#fdba74', sand: '#fde047', far: '#8b5cf6', near: '#6d28d9', ink: '#28282c', dim: '#5c5660', lime: '#c3d94e', lime2: '#7f9a24', rind: '#f6f3cf', up: '#bb3a45', dn: '#3a6299', line: '#eab308' },
  b: { top: '#ffffff', mid: '#fbfbfc', low: '#f5f6f8', sand: '#ffffff', far: '#dfe3ea', near: '#b7bfcc', ink: '#28282c', dim: '#5c5660', lime: '#c3d94e', lime2: '#7f9a24', rind: '#f6f3cf', up: '#bb3a45', dn: '#3a6299', line: '#dfe3ea' },
};
function slice(c, x, y, s, p) { at(c, x, y, s, () => { dot(c, 0, 0, 70, p.lime2); dot(c, 0, 0, 62, p.rind); for (let i = 0; i < 8; i++) { const a = i * TAU / 8 + .2; at(c, Math.cos(a) * 8, Math.sin(a) * 8, 1, () => { fill(c, 'M0 0Q22-22 45-15Q51 0 45 15Q22 22 0 0Z', p.lime); fill(c, 'M10-2Q26-13 42-10Q30-4 10-2Z', al(p.rind, .55)); }, a); } }); }
function cloud(c, x, y, s, k) { at(c, x, y, s, () => { c.save(); c.filter = 'blur(2px)'; fill(c, 'M-150 10Q-120-14-84-8Q-60-32-20-20Q14-38 52-16Q90-24 116-2Q150-4 160 12Q90 26 10 18Q-80 28-150 10Z', k); c.restore(); }); }
function draw(c, p) {
  const r = rng(15), Y = 640;
  box(c, 0, 0, W, Y, grad(c, 0, 0, 0, Y, [[0, p.top], [.55, p.mid], [1, p.low]]));
  cloud(c, 210, 334, 1.1, al(p.near, .55)); cloud(c, 700, 262, .7, al(p.far, .8)); cloud(c, 1240, 210, .9, al(p.near, .45));
  const mk = (base, amp, seed, n = 90) => { const q = rng(seed), V = []; let v = 0; for (let i = 0; i < n; i++) { v += (q() - .5) * amp; v *= .93; V.push([i * W / (n - 1), base + v + Math.sin(i / 11 + seed) * amp * .8]); } return V; };
  const path = (V) => V.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('');
  const B = mk(520, 44, 3), A = mk(566, 40, 8); A.forEach((q, i) => { q[1] -= Math.max(0, i - 48) * 2.1; });
  fill(c, path(B) + `L${W} ${Y}L0 ${Y}Z`, grad(c, 0, 400, 0, Y, [[0, p.far], [1, mix(p.far, p.low, .6)]])); fill(c, path(A) + `L${W} ${Y}L0 ${Y}Z`, grad(c, 0, 420, 0, Y, [[0, p.near], [1, mix(p.near, p.sand, .75)]])); line(c, path(A), p.ink, 3.5);
  box(c, 0, Y, W, H - Y, p.sand);
  const hit = A[70]; c.save(); c.filter = 'blur(7px)'; dot(c, hit[0] + 10, Y + 12, 80, al(p.near, .5), 9); c.restore(); c.save(); c.filter = 'blur(30px)'; dot(c, hit[0], Y - 8, 210, al(p.lime, .24), 34); c.restore(); slice(c, hit[0], hit[1] - 62, 1.06, p); dot(c, hit[0], hit[1], 7, p.ink);
  T.lh = 1.2; T(c, '석 달 만에\n가장 높은 아침', 60, 124, 74, p.ink, 'Noto Serif KR', 600, 'left', -.05);
  T(c, '12월 24일 목요일 오전 8시', 1306, 78, 22, p.dim, 'Pretendard', 600, 'right'); T(c, '누리 종합', 1306, 126, 24, p.ink, 'Pretendard', 700, 'right'); T(c, '2,748', 1306, 200, 76, p.ink, 'Pretendard', 300, 'right', -.04);
  // 모래 위의 글과 표
  box(c, 60, 678, 176, 40, p.lime, 20); T(c, '오늘 볼 한 가지', 148, 706, 22, p.ink, 'Pretendard', 700, 'center'); T(c, '물가 발표\n밤 10시 30분', 60, 776, 46, p.ink, 'Noto Serif KR', 600, 'left', -.04); T.lh = 1.55; T(c, '예상보다 낮으면 석 달 고점을\n넘어선다. 높으면 라임이 놓인\n날의 값까지 되돌아온다.', 60, 890, 22, p.dim, 'Pretendard', 500); T.lh = 1.3;
  [['가람전자', 71800, 1.8], ['누리바이오', 24350, -2.6], ['바른조선', 53200, 3.4], ['새별화학', 38650, -1.1], ['다솜식품', 201500, 2.1]].forEach(([s, w, q], i) => { const y = 712 + i * 60, k = q > 0 ? p.up : p.dn; T(c, s, 560, y, 27, p.ink, 'Pretendard', 700); T(c, w.toLocaleString('en-US'), 900, y, 25, p.dim, 'Pretendard', 500, 'right'); T(c, (q > 0 ? '▲ ' : '▼ ') + Math.abs(q).toFixed(1) + '%', 1062, y, 25, k, 'Pretendard', 800, 'right'); const S = []; const g = rng(90 + i); let v = 0; for (let j = 0; j < 22; j++) { v += (g() - .5) * 9 - q * .5; S.push(`${j ? 'L' : 'M'}${1100 + j * 9.8} ${(y - 8 + 22 * Math.tanh(v / 24)).toFixed(1)}`); } line(c, S.join(''), k, 3.2); if (i) line(c, `M560 ${y - 38}H1306`, p.line, 1.5); });
  grain(c, W, H, .05);
}
