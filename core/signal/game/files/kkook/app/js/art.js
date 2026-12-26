// 천 조각 그리기: 천 그림 한 장(fabric.jpg, 240px 칸 열 개)에서 칸마다 이어짐 모양 16가지를 미리 구워 둔다.
(function (root) {
  const THREAD = ['#ffd9cf', '#fff0bf', '#c9f5e6', '#dfe9ff', '#fff3f1', '#fff7e8', '#f0dcff', '#f2ffd0', '#eaf7ff', '#c8b9a6'];
  const DARK = ['#7e1f19', '#8a5a08', '#0b4a43', '#1c2f57', '#a2555c', '#5a3820', '#3c1457', '#3c6a14', '#22608f', '#b9ab9b'];
  let S = 0, img = null, cache = {};
  function setup(size, im) { if (size === S && im === img) return; S = size; img = im; cache = {}; }
  const cv = (w, h) => { const c = document.createElement('canvas'); c.width = Math.ceil(w); c.height = Math.ceil(h); return c; };
  // 이어진 쪽은 끝까지, 열린 쪽은 조금 들여서 둥글게
  function path(g, m, s, inset, r) {
    const u = !(m & 1), R = !(m & 2), d = !(m & 4), l = !(m & 8), x0 = l ? inset : 0, x1 = R ? s - inset : s, y0 = u ? inset : 0, y1 = d ? s - inset : s, c = (a, b) => a && b ? r : 0;
    g.beginPath(); g.moveTo(x0 + c(u, l), y0); g.lineTo(x1 - c(u, R), y0); if (c(u, R)) g.quadraticCurveTo(x1, y0, x1, y0 + r); g.lineTo(x1, y1 - c(d, R)); if (c(d, R)) g.quadraticCurveTo(x1, y1, x1 - r, y1); g.lineTo(x0 + c(d, l), y1); if (c(d, l)) g.quadraticCurveTo(x0, y1, x0, y1 - r); g.lineTo(x0, y0 + c(u, l)); if (c(u, l)) g.quadraticCurveTo(x0, y0, x0 + r, y0); g.closePath();
  }
  function edges(g, m, s, k, r) { // 열린 변만 따라가는 박음질
    const u = !(m & 1), R = !(m & 2), d = !(m & 4), l = !(m & 8); g.beginPath();
    if (u) { g.moveTo(l ? k + r : 0, k); g.lineTo(R ? s - k - r : s, k); } if (u && R) g.quadraticCurveTo(s - k, k, s - k, k + r);
    if (R) { g.moveTo(s - k, u ? k + r : 0); g.lineTo(s - k, d ? s - k - r : s); } if (R && d) g.quadraticCurveTo(s - k, s - k, s - k - r, s - k);
    if (d) { g.moveTo(R ? s - k - r : s, s - k); g.lineTo(l ? k + r : 0, s - k); } if (d && l) g.quadraticCurveTo(k, s - k, k, s - k - r);
    if (l) { g.moveTo(k, d ? s - k - r : s); g.lineTo(k, u ? k + r : 0); } if (l && u) g.quadraticCurveTo(k, k, k + r, k);
  }
  function cell(f, m) {
    const key = f * 16 + m; if (cache[key]) return cache[key]; const s = S, c = cv(s, s), g = c.getContext('2d'), i = s * .025, r = s * .27;
    g.save(); path(g, m, s, i, r); g.clip();
    g.fillStyle = DARK[f]; g.fillRect(0, 0, s, s);
    const lip = m & 4 ? 0 : s * .075;                   // 밑면이 살짝 보여 두툼하게
    g.save(); g.translate(0, -lip); path(g, m, s, i, r); g.clip(); g.drawImage(img, f * 240 + 1, 1, 150, 150, 0, 0, s, s + lip);
    let q = g.createLinearGradient(0, 0, 0, s); q.addColorStop(0, m & 1 ? 'rgba(255,255,255,0)' : 'rgba(255,255,255,.34)'); q.addColorStop(.3, 'rgba(255,255,255,0)'); q.addColorStop(.66, 'rgba(20,8,50,0)'); q.addColorStop(1, m & 4 ? 'rgba(20,8,50,.04)' : 'rgba(20,8,50,.3)'); g.fillStyle = q; g.fillRect(0, 0, s, s);
    if (!(m & 2)) { q = g.createLinearGradient(s, 0, s * .72, 0); q.addColorStop(0, 'rgba(20,8,50,.26)'); q.addColorStop(1, 'rgba(20,8,50,0)'); g.fillStyle = q; g.fillRect(0, 0, s, s); }
    if (!(m & 8)) { q = g.createLinearGradient(0, 0, s * .24, 0); q.addColorStop(0, 'rgba(255,255,255,.2)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, s, s); }
    g.restore(); g.restore();
    g.lineCap = 'round'; g.lineWidth = s * .042; g.setLineDash([s * .085, s * .082]); g.translate(0, -lip * .5);
    g.strokeStyle = 'rgba(20,8,50,.4)'; g.save(); g.translate(0, s * .018); edges(g, m, s, s * .13, r * .72); g.stroke(); g.restore();
    g.strokeStyle = THREAD[f]; edges(g, m, s, s * .13, r * .72); g.stroke();
    return cache[key] = c;
  }
  function ice() { if (cache.ice) return cache.ice; const s = S, c = cv(s, s), g = c.getContext('2d'); path(g, 0, s, s * .03, s * .16); g.save(); g.clip(); let q = g.createLinearGradient(0, 0, s, s); q.addColorStop(0, '#f4feff'); q.addColorStop(.45, '#9fdcf7'); q.addColorStop(1, '#4b9ddb'); g.fillStyle = q; g.fillRect(0, 0, s, s); g.fillStyle = 'rgba(255,255,255,.55)'; g.beginPath(); g.moveTo(s * .1, s * .5); g.lineTo(s * .5, s * .08); g.lineTo(s * .68, s * .08); g.lineTo(s * .1, s * .7); g.fill(); g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = s * .03; g.beginPath(); g.moveTo(s * .55, s * .9); g.lineTo(s * .62, s * .62); g.lineTo(s * .86, s * .5); g.moveTo(s * .62, s * .62); g.lineTo(s * .45, s * .45); g.stroke(); g.restore(); g.strokeStyle = '#eaffff'; g.lineWidth = s * .04; path(g, 0, s, s * .05, s * .14); g.stroke(); return cache.ice = c; }
  function button(g, x, y, r, col = '#ffc93d', dk = '#c67c10') { g.save(); g.translate(x, y); g.fillStyle = 'rgba(20,8,50,.35)'; g.beginPath(); g.arc(0, r * .16, r, 0, 7); g.fill(); g.fillStyle = dk; g.beginPath(); g.arc(0, 0, r, 0, 7); g.fill(); g.fillStyle = col; g.beginPath(); g.arc(0, -r * .07, r * .93, 0, 7); g.fill(); g.strokeStyle = dk; g.lineWidth = r * .1; g.beginPath(); g.arc(0, -r * .04, r * .66, 0, 7); g.stroke(); g.fillStyle = dk; for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.beginPath(); g.arc(a * r * .22, b * r * .22 - r * .04, r * .12, 0, 7); g.fill(); } g.fillStyle = 'rgba(255,255,255,.75)'; g.beginPath(); g.ellipse(-r * .4, -r * .55, r * .26, r * .12, -.6, 0, 7); g.fill(); g.restore(); }
  function nest(g, x, y, s, t) { g.save(); g.translate(x + s / 2, y + s); const b = 1 + Math.sin(t * 2.4) * .03; // 자는 새
    g.fillStyle = '#ffd45c'; g.beginPath(); g.ellipse(0, -s * .45, s * .32, s * .36 * b, 0, 0, 7); g.fill(); g.fillStyle = '#ff8a3d'; g.beginPath(); g.moveTo(-s * .07, -s * .46); g.lineTo(s * .07, -s * .46); g.lineTo(0, -s * .36); g.fill(); g.strokeStyle = '#4a2a12'; g.lineWidth = s * .035; g.lineCap = 'round'; g.beginPath(); g.arc(-s * .14, -s * .55, s * .06, .2, 2.9); g.moveTo(s * .2, -s * .54); g.arc(s * .14, -s * .55, s * .06, .2, 2.9); g.stroke();
    g.fillStyle = '#8a4f27'; g.beginPath(); g.moveTo(-s * .47, -s * .36); g.quadraticCurveTo(0, -s * .2, s * .47, -s * .36); g.quadraticCurveTo(s * .42, -s * .02, 0, -s * .02); g.quadraticCurveTo(-s * .42, -s * .02, -s * .47, -s * .36); g.fill(); g.strokeStyle = '#d99a58'; g.lineWidth = s * .03; for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(-s * .4 + i * s * .06, -s * .27 + i * s * .06); g.quadraticCurveTo(0, -s * .16 + i * s * .05, s * .4 - i * s * .06, -s * .27 + i * s * .06); g.stroke(); } g.restore(); }
  // 구슬 눈 둘. 내려오는 조각은 갈 곳을 보고, 놓이면 감는다. mood: calm, good, bad, fall, hit, sleep
  function face(g, x, y, s, mood, blink, look) {
    const r = s * .09 * (mood === 'good' ? 1.25 : 1), cy = y + s * .47, cx = x + s * .5; g.save(); g.lineCap = 'round'; g.strokeStyle = g.fillStyle = '#17101f'; g.lineWidth = s * .055; const lx = (look || 0) * s * .03;
    for (const k of [-1, 1]) { const ex = cx + k * s * .23; g.beginPath();
      if (mood === 'hit') { g.moveTo(ex - k * r, cy - r); g.lineTo(ex + k * r * .7, cy); g.lineTo(ex - k * r, cy + r); g.stroke(); continue; }
      if (blink || mood === 'sleep') { g.arc(ex, cy - r * .5, r * 1.1, Math.PI * .1, Math.PI * .9); g.stroke(); continue; }
      g.fillStyle = 'rgba(255,255,255,.3)'; g.arc(ex + lx, cy + s * .012, r + s * .022, 0, 7); g.fill(); g.fillStyle = '#17101f'; g.beginPath(); g.ellipse(ex + lx, cy, r, r * (mood === 'fall' ? 1.25 : 1), 0, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(ex + lx - r * .3, cy - r * .35, r * .33, 0, 7); g.fill();
      if (mood === 'bad') { g.fillStyle = 'rgba(23,16,31,.45)'; g.strokeStyle = '#17101f'; g.beginPath(); g.moveTo(ex - r * 1.4, cy - r * .45); g.lineTo(ex + r * 1.4, cy - r * .45); g.stroke(); } }
    g.restore();
  }
  // 솜 한 덩이: 세 뭉치 구름, 회보라 그늘, 실밥 꼬리
  function cotton(g, x, y, r, a = 0) { g.save(); g.translate(x, y); g.rotate(a); g.strokeStyle = '#ffd45c'; g.lineWidth = r * .14; g.lineCap = 'round'; g.beginPath(); g.moveTo(-r * .6, r * .5); g.quadraticCurveTo(-r * 1.3, r * .5, -r * 1.35, r * 1.05); g.stroke(); for (const [c, d] of [['#a79bbd', r * .13], ['#fff4df', 0]]) { g.fillStyle = c; g.beginPath(); g.arc(-r * .45, r * .15 + d, r * .55, 0, 7); g.arc(r * .48, r * .18 + d, r * .52, 0, 7); g.arc(0, -r * .28 + d, r * .62, 0, 7); g.fill(); } g.fillStyle = '#fff'; g.beginPath(); g.arc(-r * .12, -r * .45, r * .26, 0, 7); g.fill(); g.restore(); }
  function piece(g, cells, masks, f, x, y, s, faceI, mood, blink, look) { cells.forEach(([a, b], i) => g.drawImage(cell(f, masks[i]), x + a * s, y + b * s, s + .6, s + .6)); if (faceI >= 0 && cells[faceI]) face(g, x + (cells[faceI][0] + KK.Game.prototype.faceOff(cells, faceI)) * s, y + cells[faceI][1] * s, s, mood || 'calm', blink, look); }
  const COL = ['#ef4b3f', '#f3b01c', '#12ab93', '#4d80dd', '#f59aa6', '#d9a56c', '#9a4be0', '#84cc3c', '#4fb9f2', '#fff4df'];
  // 특별한 칸의 표시: 솜폭탄, 로켓, 무지개
  function gift(g, k, x, y, s, t = 0) {
    g.save(); g.translate(x + s / 2, y + s / 2); const b = 1 + Math.sin(t * 6) * .06; g.scale(b, b); g.lineCap = g.lineJoin = 'round'; g.fillStyle = 'rgba(20,8,50,.55)'; g.beginPath(); g.arc(0, s * .03, s * .41, 0, 7); g.fill();
    if (k === 'b') { g.strokeStyle = '#ffd45c'; g.lineWidth = s * .07; g.beginPath(); g.moveTo(s * .1, -s * .2); g.quadraticCurveTo(s * .16, -s * .4, s * .32, -s * .32); g.stroke(); g.fillStyle = '#fff'; for (const [a, c, r] of [[-.13, .08, .2], [.14, .1, .19], [0, -.09, .21]]) { g.beginPath(); g.arc(a * s, c * s, r * s, 0, 7); g.fill(); } g.fillStyle = Math.sin(t * 22) > 0 ? '#ff5a3c' : '#ffe27a'; g.beginPath(); g.arc(s * .33, -s * .32, s * .085, 0, 7); g.fill(); }
    else if (k === 'r') { g.fillStyle = '#ffd84d'; g.strokeStyle = '#7a3d00'; g.lineWidth = s * .045; for (const d of [1, -1]) { g.save(); g.scale(1, d); g.beginPath(); g.moveTo(0, -s * .38); g.lineTo(s * .22, -s * .13); g.lineTo(s * .085, -s * .13); g.lineTo(s * .085, 0); g.lineTo(-s * .085, 0); g.lineTo(-s * .085, -s * .13); g.lineTo(-s * .22, -s * .13); g.closePath(); g.fill(); g.stroke(); g.restore(); } }
    else { for (let i = 0; i < 6; i++) { g.fillStyle = COL[[0, 1, 7, 2, 8, 6][i]]; const a = t * 1.6 + i * Math.PI / 3; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, s * .37, a, a + Math.PI / 3 + .02); g.fill(); } g.fillStyle = '#fff'; g.beginPath(); g.arc(0, 0, s * .15, 0, 7); g.fill(); }
    g.restore();
  }
  root.Art = { COL, gift, setup, cell, ice, button, nest, face, cotton, piece, cv, THREAD, DARK, get S() { return S; }, get img() { return img; } };
})(window);
