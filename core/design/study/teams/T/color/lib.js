// 색 카드가 함께 쓰는 그리기 도구. 그림은 color(p)만 바뀌고 자리와 크기는 씨앗이 같은 난수에서 나온다.
const TAU = Math.PI * 2;
const rng = (s) => () => ((s = Math.imul(s ^ s >>> 15, 1 | s), s ^= s + Math.imul(s ^ s >>> 7, 61 | s), (s ^ s >>> 14) >>> 0) / 4294967296);
const rgb = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, t) => { a = rgb(a); b = rgb(b); return '#' + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, '0')).join(''); };
const al = (h, a) => `rgba(${rgb(h).join(',')},${a})`;
const lerp = (a, b, t) => a + (b - a) * t;
function grad(c, x0, y0, x1, y1, stops) { const g = c.createLinearGradient(x0, y0, x1, y1); stops.forEach(([t, k]) => g.addColorStop(t, k)); return g; }
function rad(c, x, y, r0, r1, stops) { const g = c.createRadialGradient(x, y, r0, x, y, r1); stops.forEach(([t, k]) => g.addColorStop(t, k)); return g; }
function box(c, x, y, w, h, k, r = 0) { c.fillStyle = k; if (r) { c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); } else c.fillRect(x, y, w, h); }
function dot(c, x, y, r, k, ry = r, rot = 0) { c.fillStyle = k; c.beginPath(); c.ellipse(x, y, r, ry, rot, 0, TAU); c.fill(); }
function fill(c, d, k) { c.fillStyle = k; c.fill(new Path2D(d)); }
function line(c, d, k, w = 2) { c.strokeStyle = k; c.lineWidth = w; c.lineCap = c.lineJoin = 'round'; c.stroke(new Path2D(d)); }
function at(c, x, y, s, f, rot = 0, sy = s) { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, sy); f(c); c.restore(); }
function T(c, s, x, y, px, k, font = 'Pretendard', wt = 700, align = 'left', sp = 0) {
  c.fillStyle = k; c.font = `${wt} ${px}px "${font}", Pretendard, "Apple SD Gothic Neo", sans-serif`; c.textAlign = align; c.letterSpacing = sp * px + 'px'; c.textBaseline = 'alphabetic';
  s.split('\n').forEach((l, i) => c.fillText(l, x, y + i * px * (T.lh || 1.3))); c.letterSpacing = '0px';
}
// 붓으로 한 번 그은 자국: 두께가 고르지 않고 끝이 뭉툭하다
function brush(c, pts, w, k, r) {
  const L = [], R = [];
  for (let i = 0; i < pts.length; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, t = i / (pts.length - 1);
    const h = w * Math.pow(Math.sin(Math.PI * lerp(.06, .94, t)), .45) * (.74 + r() * .5) / 2;
    const nx = -(b[1] - a[1]) / n, ny = (b[0] - a[0]) / n; L.push([pts[i][0] + nx * h, pts[i][1] + ny * h]); R.unshift([pts[i][0] - nx * h, pts[i][1] - ny * h]);
  }
  const Q = [...L, ...R], m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; c.fillStyle = k; c.beginPath(); c.moveTo(...m(Q[Q.length - 1], Q[0])); Q.forEach((p, i) => c.quadraticCurveTo(...p, ...m(p, Q[(i + 1) % Q.length]))); c.closePath(); c.fill();
}
// 종이 결: 밝기만 흔든다
function grain(c, W, H, a = .05, seed = 9) {
  const r = rng(seed), n = document.createElement('canvas'); n.width = n.height = 256; const x = n.getContext('2d'), d = x.createImageData(256, 256);
  for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = r() < .5 ? 0 : 255; d.data[i + 3] = r() * 255 * a; } x.putImageData(d, 0, 0);
  c.save(); c.fillStyle = c.createPattern(n, 'repeat'); c.fillRect(0, 0, W, H); c.restore();
}
// 흐린 것은 작은 그림에 모두 그린 뒤 한 번만 흐리게 해서 키운다. 하나씩 흐리면 화면이 몇 초씩 멈춘다
function soft(W, H, b, f, k = 3) {
  const m = () => { const n = document.createElement('canvas'); n.width = Math.ceil(W / k); n.height = Math.ceil(H / k); return n; }, a = m(), z = m(), x = a.getContext('2d'), y = z.getContext('2d');
  x.scale(1 / k, 1 / k); f(x); y.filter = `blur(${b / k}px)`; y.drawImage(a, 0, 0); return z;
}
