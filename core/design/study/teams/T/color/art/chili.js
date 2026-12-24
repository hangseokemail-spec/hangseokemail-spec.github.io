// 매운맛: 빨강 위에 연둣빛 글자가 번진다
const W = 390, H = 844;
const P = {
  main: { bg: '#b01c0b', hi: '#d2300f', deep: '#6d1206', seed: '#ff6a1f', seed2: '#ffb03a', acid: '#2fee12', soft: '#4caa0c', white: '#fff4e6', btn: '#fff4e6', on: '#3d0a03' },
  a: { bg: '#b01c0b', hi: '#d2300f', deep: '#6d1206', seed: '#ff6a1f', seed2: '#ffb03a', acid: '#ffffff', soft: '#e9b9ae', white: '#fff4e6', btn: '#fff4e6', on: '#3d0a03' },
  b: { bg: '#3f8f1d', hi: '#4cae28', deep: '#205c0d', seed: '#93dc7e', seed2: '#d3f5b8', acid: '#e61a05', soft: '#93330e', white: '#f6ffe9', btn: '#f6ffe9', on: '#123d06' },
};
const SD = 'M-24 3C-26-9-6-15 10-13C24-11 27 1 17 9C6 16-8 9-14 12C-20 13-24 9-24 3Z';
function seed(c, x, y, s, a, p) {
  at(c, x + 5 * s, y + 9 * s, s, () => fill(c, SD, al(p.deep, .55)), a);
  at(c, x, y, s, () => { fill(c, SD, al(p.seed, .72)); fill(c, 'M-15 0C-12-8 2-10 11-7C18-4 17 3 10 5C2 8-6 2-15 0Z', al(p.seed2, .8)); }, a);
}
function pepper(c, x, y, s, a, k, p, tip) { at(c, x, y, s, () => { fill(c, 'M-10-34Q20-40 24-14C28 26 10 62-22 78C-4 46-18 8-22-12Q-24-30-10-34Z', k); line(c, 'M12-24Q14 14-2 44', al(p.white, tip), 5); fill(c, 'M-20-22Q-10-46 6-42Q24-42 24-18Q12-28 4-20Q-8-30-20-22Z', p.soft); line(c, 'M2-40Q0-56 14-64', p.soft, 7); }, a); }
function draw(c, p) {
  const r = rng(31);
  box(c, 0, 0, W, H, p.bg);
  c.save(); c.filter = 'blur(26px)'; for (let i = 0; i < 22; i++) dot(c, r() * W, r() * H, 30 + r() * 70, i % 2 ? p.hi : p.deep, 16 + r() * 34, r() * 3); c.restore();
  c.save(); c.filter = 'blur(2px)'; for (let i = 0; i < 26; i++) { const x = r() * W, y = r() * H; line(c, `M${x} ${y}q${60 - r() * 120} ${40 - r() * 80} ${160 - r() * 320} ${70 - r() * 140}`, al(i % 2 ? p.deep : p.hi, .45), 1.5 + r() * 5); } c.restore();
  const clear = (y) => y > 214 && y < 500;
  // 씨는 흐린 정도가 같은 것끼리 한 겹에 모은다
  const lay = { 0: [], 1.2: [], 1.5: [], 3.5: [] };
  for (let i = 0; i < 46; i++) { const y = r() * H, x = r() * W; if (Math.abs(y - 490) < 30 || Math.abs(y - 68) < 26) continue; lay[clear(y) ? 1.5 : i % 3 ? 0 : 1.2].push([x, y, (clear(y) ? .42 : .7) + r() * .5, r() * 6]); }
  for (let i = 0; i < 6; i++) lay[3.5].push([[-6, 384, 20, 372, 330, 60][i], [150, 96, 560, 610, 838, 826][i], 2.1, i * 1.3]);
  Object.entries(lay).forEach(([k, L]) => { const go = (x) => L.forEach(q => seed(x, ...q, p)); +k ? c.drawImage(soft(W, H, +k, go, k > 3 ? 2 : .5), 0, 0, W, H) : go(c); });
  for (let i = 0; i < 300; i++) dot(c, r() * W, r() * H, .6 + r() * 1.7, al(i % 2 ? p.deep : p.seed2, .75));
  // 번진 글자
  const word = (b, k, dx, dy) => { c.save(); if (b) c.filter = `blur(${b}px)`; at(c, 195 + dx, 414 + dy, 1, () => T(c, '맵다', 0, 0, 178, k, 'Black Han Sans', 400, 'center', -.07), 0, 1.34); c.restore(); };
  word(12, p.soft, 0, 10); word(6, al(p.acid, .7), 0, 0); word(.7, p.acid, 0, 0);
  T(c, '떡볶이 연구소', 195, 76, 25, p.white, 'Black Han Sans', 400, 'center'); T(c, '손님이 세 숟갈 만에 물을 찾았어요', 195, 496, 19, p.white, 'Pretendard', 700, 'center');
  box(c, 24, 560, 342, 118, al(p.deep, .82), 22); [0, 1, 2, 3, 4].forEach(i => pepper(c, 68 + i * 64, 612, .66, .25, i < 4 ? p.hi : al(p.white, .16), p, i < 4 ? .5 : 0));
  box(c, 24, 712, 342, 76, p.btn, 38); T(c, '한 숟갈 더 넣기', 195, 760, 28, p.on, 'Black Han Sans', 400, 'center');
  grain(c, W, H, .13);
}
