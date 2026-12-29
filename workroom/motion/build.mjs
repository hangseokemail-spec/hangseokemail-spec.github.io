/* 조리법(recipes.mjs) → 몸 파일(body/<이름>.json). 부드러운 덩어리를 한 겹 그물로 바꾸고 뼈 무게와 구석 그늘까지 미리 셈해 둔다.
   쓰는 법: node build.mjs [이름 …]   결과에는 멀리서 쓰는 가벼운 몸(lo)과 가까이서 쓰는 몸(hi)이 함께 들어간다. */
import { writeFileSync } from 'node:fs';
import { RECIPES } from './recipes.mjs';
export const BONES = ['hips', 'chest', 'head', 'uaR', 'faR', 'haR', 'uaL', 'faL', 'haL', 'thR', 'ftR', 'thL', 'ftL', 't0', 't1', 't2', 'earR', 'earL'];
const mixk = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k / 4; };
function dist(p, x, y, z) {
  if (p.t === 'e') {
    const X = (x - p.a[0]) / p.b[0], Y = (y - p.a[1]) / p.b[1], Z = (z - p.a[2]) / p.b[2], l = Math.hypot(X, Y, Z);
    const g = Math.hypot(X / p.b[0], Y / p.b[1], Z / p.b[2]); return g < 1e-6 ? -Math.min(...p.b) : l * (l - 1) / g;
  }
  const f = p.flat || 1, ax = x - p.a[0], ay = y - p.a[1], az = (z - p.a[2]) / f, bx = p.b[0] - p.a[0], by = p.b[1] - p.a[1], bz = (p.b[2] - p.a[2]) / f;
  const h = Math.min(1, Math.max(0, (ax * bx + ay * by + az * bz) / (bx * bx + by * by + bz * bz)));
  return (Math.hypot(ax - bx * h, ay - by * h, az - bz * h) - (p.r[0] + (p.r[1] - p.r[0]) * h)) * (f < 1 ? .8 : 1);
}
const sdf = (P, x, y, z) => { let d = 1e3; for (const p of P) d = mixk(d, dist(p, x, y, z), p.k); return d; };
function mesh(R, cell) {
  const P = R.prims, lo = [-.46, -.04, -.44], n = [Math.ceil(.92 / cell), Math.ceil(1.08 / cell), Math.ceil(.8 / cell)], [nx, ny, nz] = n, G = new Float32Array((nx + 1) * (ny + 1) * (nz + 1));
  const id = (i, j, k) => (k * (ny + 1) + j) * (nx + 1) + i;
  for (let k = 0; k <= nz; k++) for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) G[id(i, j, k)] = sdf(P, lo[0] + i * cell, lo[1] + j * cell, lo[2] + k * cell);
  const V = [], at = new Int32Array(nx * ny * nz).fill(-1), F = [], cid = (i, j, k) => (k * ny + j) * nx + i;
  const E = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const v = []; let s = 0; for (let c = 0; c < 8; c++) { v[c] = G[id(i + (c & 1), j + (c >> 1 & 1), k + (c >> 2))]; if (v[c] < 0) s++; }
    if (!s || s === 8) continue;
    let m = 0, X = 0, Y = 0, Z = 0;
    for (const [a, b] of E) if (v[a] < 0 !== v[b] < 0) { const t = v[a] / (v[a] - v[b]); m++; X += (a & 1) + ((b & 1) - (a & 1)) * t; Y += (a >> 1 & 1) + ((b >> 1 & 1) - (a >> 1 & 1)) * t; Z += (a >> 2) + ((b >> 2) - (a >> 2)) * t; }
    at[cid(i, j, k)] = V.length / 3; V.push(lo[0] + (i + X / m) * cell, lo[1] + (j + Y / m) * cell, lo[2] + (k + Z / m) * cell);
  }
  const quad = (a, b, c, d, f) => f ? F.push(a, b, c, a, c, d) : F.push(a, c, b, a, d, c);
  for (let k = 1; k < nz; k++) for (let j = 1; j < ny; j++) for (let i = 1; i < nx; i++) {
    const o = G[id(i, j, k)] < 0;
    if (o !== G[id(i + 1, j, k)] < 0) quad(at[cid(i, j - 1, k - 1)], at[cid(i, j, k - 1)], at[cid(i, j, k)], at[cid(i, j - 1, k)], o);
    if (o !== G[id(i, j + 1, k)] < 0) quad(at[cid(i - 1, j, k - 1)], at[cid(i - 1, j, k)], at[cid(i, j, k)], at[cid(i, j, k - 1)], o);
    if (o !== G[id(i, j, k + 1)] < 0) quad(at[cid(i - 1, j - 1, k)], at[cid(i, j - 1, k)], at[cid(i, j, k)], at[cid(i - 1, j, k)], o);
  }
  const N = V.length / 3, pos = new Int16Array(V.length), nor = new Int8Array(V.length), ao = new Uint8Array(N), si = new Uint8Array(N * 4), sw = new Uint8Array(N * 4);
  for (let i = 0; i < N; i++) {
    let x = V[3 * i], y = V[3 * i + 1], z = V[3 * i + 2]; const e = .004;
    const g = [sdf(P, x + e, y, z) - sdf(P, x - e, y, z), sdf(P, x, y + e, z) - sdf(P, x, y - e, z), sdf(P, x, y, z + e) - sdf(P, x, y, z - e)], l = Math.hypot(...g) || 1, q = g.map(v => v / l);
    let o = 0; for (const s of [.03, .07, .12]) o += Math.max(0, s - sdf(P, x + q[0] * s, y + q[1] * s, z + q[2] * s)) / s; ao[i] = 255 * Math.max(.3, 1 - o * .28);
    pos.set([x, y, z].map(v => Math.round(v * 20000)), 3 * i); nor.set(q.map(v => Math.round(v * 127)), 3 * i);
    const W = {}; for (const p of P) { const w = Math.exp(-Math.max(0, dist(p, x, y, z)) / .011); W[p.bone] = Math.max(W[p.bone] || 0, w); }
    const T = Object.entries(W).sort((a, b) => b[1] - a[1]).slice(0, 4), S = T.reduce((a, t) => a + t[1], 0); let left = 255;
    T.forEach(([b, w], j) => { const u = j === T.length - 1 ? left : Math.min(left, Math.round(w / S * 255)); left -= u; const bi = BONES.indexOf(b); if (bi < 0) throw new Error('뼈 이름 ' + b); si[4 * i + j] = bi; sw[4 * i + j] = u; });
  }
  if (N > 65535) throw new Error('점이 너무 많음');
  const b64 = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');
  return { n: N, tri: F.length / 3, pos: b64(pos), nor: b64(nor), ao: b64(ao), si: b64(si), sw: b64(sw), idx: b64(new Uint16Array(F)) };
}
const pick = process.argv.slice(2);
for (const [name, R] of Object.entries(RECIPES)) {
  if (pick.length && !pick.includes(name)) continue;
  const { prims, ...rest } = R, out = { name, bones: BONES, ...rest, lo: mesh(R, .024), hi: mesh(R, .0135) };
  const s = JSON.stringify(out); writeFileSync(new URL(`./body/${name}.json`, import.meta.url), s);
  console.log(name, 'lo', out.lo.tri, 'hi', out.hi.tri, '세모', (s.length / 1024 | 0) + 'KB');
}
