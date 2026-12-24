/* 캐릭터 시트용 돌려 그리기 틀.
   모든 부분을 입체 좌표(x 보는 쪽 오른쪽, y 위, z 캐릭터 앞)로 한 번만 정하고, 돌린 각도(yaw)로 눌러 SVG를 만든다.
   그래서 앞·옆·뒤가 언제나 같은 비율과 같은 장식을 갖는다. yaw 0은 정면, 90은 오른쪽을 본 옆, 180은 뒤. */
(function (root) {
  const D = Math.PI / 180, { sin, cos, sqrt, abs, max, min, hypot, atan2 } = Math, n = v => +v.toFixed(4);
  const lerp = (a, b, t) => a + (b - a) * t, clamp = (v, a, b) => max(a, min(b, v));
  let uid = 0;
  /* 점 목록 → 부드러운 길 */
  const line = (P, close) => 'M' + P.map(p => n(p[0]) + ' ' + n(-p[1])).join('L') + (close ? 'Z' : '');
  const smooth = (P, close) => { const N = P.length, g = i => close ? P[(i + N) % N] : P[clamp(i, 0, N - 1)]; let s = 'M' + n(P[0][0]) + ' ' + n(-P[0][1]); for (let i = 0; i < (close ? N : N - 1); i++) { const a = g(i - 1), b = g(i), c = g(i + 1), d = g(i + 2); s += `C${n(b[0] + (c[0] - a[0]) / 6)} ${n(-(b[1] + (c[1] - a[1]) / 6))} ${n(c[0] - (d[0] - b[0]) / 6)} ${n(-(c[1] - (d[1] - b[1]) / 6))} ${n(c[0])} ${n(-c[1])}`; } return s + (close ? 'Z' : ''); };
  const path = (d, fill, more = '') => `<path d="${d}" fill="${fill}" ${more}/>`;
  const stroke = (d, col, w, more = '') => `<path d="${d}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${more}/>`;
  const circ = (x, y, r, fill, more = '') => `<circle cx="${n(x)}" cy="${n(-y)}" r="${n(r)}" fill="${fill}" ${more}/>`;
  const ell = (x, y, rx, ry, fill, rot = 0, more = '') => `<ellipse cx="${n(x)}" cy="${n(-y)}" rx="${n(rx)}" ry="${n(ry)}" fill="${fill}" ${rot ? `transform="rotate(${n(-rot)} ${n(x)} ${n(-y)})"` : ''} ${more}/>`;
  const clip = (d, inner) => { const id = 'c' + (++uid) + (root.TURN_KEY || ''); return `<clipPath id="${id}"><path d="${d}"/></clipPath><g clip-path="url(#${id})">${inner}</g>`; };
  /* 돌리기 */
  const turner = yaw => { const c = cos(yaw * D), s = sin(yaw * D); return p => [p[0] * c + p[2] * s, p[1], p[2] * c - p[0] * s]; };
  /* 굵기가 달라지는 팔다리: 점마다 반지름 */
  const limb = (P, R) => { const L = [], Q = []; for (let i = 0; i < P.length; i++) { const a = P[max(0, i - 1)], b = P[min(P.length - 1, i + 1)], l = hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l; L.push([P[i][0] + nx * R[i], P[i][1] + ny * R[i]]); Q.unshift([P[i][0] - nx * R[i], P[i][1] - ny * R[i]]); } return [L, Q]; };
  /* 세 점을 지나는 부드러운 가운데 줄 */
  const bend = (a, b, c, k = 10) => { const o = []; const m = [2 * b[0] - (a[0] + c[0]) / 2, 2 * b[1] - (a[1] + c[1]) / 2, 2 * b[2] - (a[2] + c[2]) / 2]; for (let i = 0; i <= k; i++) { const t = i / k, u = 1 - t; o.push([0, 1, 2].map(j => u * u * a[j] + 2 * u * t * lerp(b[j], m[j], .55) + t * t * c[j])); } return o; };
  /* 원 둘을 감싼 모양(신발) */
  const hull = (x1, y1, r1, x2, y2, r2) => { const P = []; const d = hypot(x2 - x1, y2 - y1); if (d <= abs(r1 - r2) + 1e-4) { const [x, y, r] = r1 > r2 ? [x1, y1, r1] : [x2, y2, r2]; for (let i = 0; i < 24; i++) P.push([x + cos(i * 15 * D) * r, y + sin(i * 15 * D) * r]); return P; } const t = atan2(y2 - y1, x2 - x1), q = Math.acos((r1 - r2) / d); for (let i = 0; i <= 12; i++) { const a = t + q + (2 * Math.PI - 2 * q) * i / 12; P.push([x1 + cos(a) * r1, y1 + sin(a) * r1]); } for (let i = 0; i <= 12; i++) { const a = t - q + 2 * q * i / 12; P.push([x2 + cos(a) * r2, y2 + sin(a) * r2]); } return P; };
  root.Turn = { D, n, lerp, clamp, line, smooth, path, stroke, circ, ell, clip, turner, limb, bend, hull };
})(typeof window !== 'undefined' ? window : globalThis);
