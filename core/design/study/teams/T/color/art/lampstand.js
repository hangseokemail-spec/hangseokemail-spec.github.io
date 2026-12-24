// 켜지면 색상이 돈다: 새로 나온 앱만 켜진 진열장
const W = 930, H = 1024;
const P = {
  main: { wall: '#d6ccda', wall2: '#b3a3b6', shelf: '#f3edf2', edge: '#b59cab', off: ['#d2b6cc', '#ab89a8', '#6e5375'], on: ['#ffb7a6', '#ff6f5e', '#cf3d3b'], glow: '#ffb08a', mark: '#e6d6e4', markOn: '#fff6da', ink: '#5b2c42' },
  a: { wall: '#d6ccda', wall2: '#b3a3b6', shelf: '#f3edf2', edge: '#b59cab', off: ['#d2b6cc', '#ab89a8', '#6e5375'], on: ['#fbdde6', '#eebccd', '#b97a92'], glow: '#eee6ee', mark: '#e6d6e4', markOn: '#ffffff', ink: '#5b2c42' },
  b: { wall: '#2b2735', wall2: '#1d1a26', shelf: '#3a3446', edge: '#14111b', off: ['#6d5f86', '#4c4163', '#2a233b'], on: ['#ffe2a0', '#ffb648', '#d9771f'], glow: '#ff9f4a', mark: '#8d7fa8', markOn: '#fff8e0', ink: '#f3e9ff' },
};
// 이름과 표: 위에 솟은 무늬 하나
const A = [['차트', 'M-34 22V2M-12 22V-14M12 22V-4M34 22V-30'], ['신문', 'M-34-24H34M-34-4H34M-34 16H6'], ['앨범', 'M-34 22L-10-12L8 10L20-4L34 22ZM16-26h.1'], ['고래 게임', 'M-34 4Q-20-26 10-20Q28-14 34 2Q14 26-12 22Q-28 18-34 4M34 2L44-14'], ['수업', 'M0-20Q-20-32-38-24V22Q-18 14 0 26Q18 14 38 22V-24Q20-32 0-20V26'], ['유동성', 'M-38-12Q-19-30 0-12T38-12M-38 12Q-19-6 0 12T38 12'], ['일정', 'M-30-22H30V26H-30ZM-30-6H30M-14-32V-18M14-32V-18'], ['메모', 'M-26 26L-20 4L18-32L32-18L-6 18Z'], ['날씨', 'M0-14A14 14 0 1 1-.1-14M0-38V-30M0 30V38M-38 0H-30M30 0H38M-26-26L-21-21M21 21L26 26M26-26L21-21M-21 21L-26 26']];
const ON = [1, 3, 8];
function bun(c, x, y, p, i) {
  const on = ON.includes(i), k = on ? p.on : p.off;
  if (on) { c.save(); c.globalCompositeOperation = 'source-over'; dot(c, x, y - 60, 230, rad(c, x, y - 60, 40, 230, [[0, al(p.glow, .85)], [.45, al(p.glow, .32)], [1, al(p.glow, 0)]])); c.restore(); }
  c.save(); c.filter = 'blur(8px)'; dot(c, x - 8, y + 5, 86, al(on ? k[2] : p.edge, .55), 11); c.restore();
  const lay = (yy, rx, ry, q) => { c.save(); c.beginPath(); c.roundRect(x - rx, yy - ry, rx * 2, ry * 2, ry); c.clip(); box(c, x - rx, yy - ry, rx * 2, ry * 2, grad(c, x + rx * .5, yy - ry, x - rx * .4, yy + ry, on && q ? [[0, k[0]], [.5, k[1]], [1, mix(k[1], k[2], .45)]] : [[0, p.off[0]], [.55, p.off[1]], [1, p.off[2]]])); if (on && !q) box(c, x - rx, yy - ry, rx * 2, ry * 2, al(p.on[1], .28));
    // 켜진 이웃의 빛이 옆구리에 묻는다
    if (!on) [-1, 1].forEach(q => { const j = i % 3 + q; if (j >= 0 && j < 3 && ON.includes(i + q)) box(c, x - rx, yy - ry, rx * 2, ry * 2, grad(c, x + q * rx, 0, x + q * rx * .1, 0, [[0, al(p.on[1], .16)], [1, al(p.on[1], 0)]])); });
    c.restore(); };
  lay(y - 10, 62, 17, 0); lay(y - 34, 44, 15, 0);
  lay(y - 64, 92, 25, 1); lay(y - 106, 97, 28, 1); lay(y - 150, 90, 26, 1);
  c.save(); c.beginPath(); c.roundRect(x - 92, y - 172, 184, 130, 40); c.clip();
  if (on) dot(c, x, y - 108, 90, rad(c, x, y - 108, 4, 92, [[0, al(p.markOn, .55)], [1, al(p.markOn, 0)]]));
  at(c, x, y - 107, 1.12, () => { line(c, A[i][1], al(k[2], on ? .5 : .55), 9); }); at(c, x - 1.5, y - 110, 1.12, () => line(c, A[i][1], on ? p.markOn : p.mark, 7.5)); c.restore();
}
function draw(c, p) {
  box(c, 0, 0, W, H, grad(c, W, 0, 0, H, [[0, p.wall], [1, p.wall2]]));
  T(c, '오늘 불 켜진 앱 셋', 465, 104, 50, p.ink, 'Jua', 400, 'center', -.01);
  [0, 1, 2].forEach(k => {
    const y = 382 + k * 276;
    [0, 1, 2].forEach(j => { if (ON.includes(k * 3 + j)) { const x = 175 + j * 290; dot(c, x, y - 70, 250, rad(c, x, y - 70, 30, 250, [[0, al(p.glow, .75)], [.5, al(p.glow, .25)], [1, al(p.glow, 0)]])); } });
    box(c, 40, y, 850, 22, grad(c, 0, y, 0, y + 22, [[0, p.shelf], [1, mix(p.shelf, p.edge, .35)]]), 5); c.save(); c.filter = 'blur(6px)'; box(c, 52, y + 24, 826, 10, al(p.edge, .5)); c.restore();
    [0, 1, 2].forEach(j => { if (ON.includes(k * 3 + j)) { const x = 175 + j * 290; box(c, Math.max(40, x - 190), y, Math.min(890, x + 190) - Math.max(40, x - 190), 22, grad(c, x - 190, 0, x + 190, 0, [[0, al(p.on[1], 0)], [.5, al(p.on[1], .75)], [1, al(p.on[1], 0)]])); } });
    [0, 1, 2].forEach(j => { const i = k * 3 + j, x = 175 + j * 290; bun(c, x, y, p, i); });
  });
  A.forEach((a, i) => T(c, a[0], 175 + i % 3 * 290, 442 + Math.floor(i / 3) * 276, 25, p.ink, 'Jua', 400, 'center'));
  grain(c, W, H, .045);
}
