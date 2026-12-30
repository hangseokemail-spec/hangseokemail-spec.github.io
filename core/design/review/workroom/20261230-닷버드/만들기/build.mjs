// 닷과 버드의 몸을 코드로 만들어 glb로 굽는다: node build2.mjs <나갈 폴더>
import * as T from 'three'; import fs from 'fs';
const { sin, cos, max, min, PI, abs } = Math, ss = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
function pack(out, bones, parts) {   // bones: [이름, 부모, 자리]. parts: [geometry, 재질 번호, 무게 셈(x,y,z)=>{뼈:무게}]
  const I = Object.fromEntries(bones.map((b, i) => [b[0], i])), P = [], N = [], K = [], J = [], W = [], X = [];
  for (const [g, k, wf] of parts) { const p = g.attributes.position, n = g.attributes.normal, o = P.length / 3, ix = g.index ? [...g.index.array] : [...Array(p.count).keys()];
    for (let i = 0; i < p.count; i++) { const v = [p.getX(i), p.getY(i), p.getZ(i)], w = Object.entries(typeof wf === 'string' ? { [wf]: 1 } : wf(...v)).filter(q => q[1] > .004).sort((a, b) => b[1] - a[1]).slice(0, 4), s = w.reduce((a, q) => a + q[1], 0); const u = w.map(q => Math.floor(q[1] / s * 255)); u[0] += 255 - u.reduce((a, b) => a + b, 0);
      P.push(...v); N.push(...[n.getX(i), n.getY(i), n.getZ(i)].map(q => Math.round(max(-1, min(1, q)) * 127)), 0); K.push(k, 0, 0, 0); for (let j = 0; j < 4; j++) { J.push(w[j] ? I[w[j][0]] : 0); W.push(u[j] || 0); } }
    X.push(...ix.map(q => q + o)); }
  const n = P.length / 3, V = [], A = []; let bin = Buffer.alloc(0);
  const add = (a, ct, ty, count, o = {}) => { const b = Buffer.from(a.buffer); V.push({ buffer: 0, byteOffset: bin.length, byteLength: b.length, ...(o.st ? { byteStride: o.st } : {}), ...(o.tg ? { target: o.tg } : {}) }); bin = Buffer.concat([bin, b, Buffer.alloc((4 - b.length % 4) % 4)]); A.push({ bufferView: V.length - 1, componentType: ct, count, type: ty, ...(o.nz ? { normalized: true } : {}), ...(o.mm || {}) }); return A.length - 1; };
  const mm = { min: [0, 1, 2].map(i => min(...P.filter((_, j) => j % 3 === i))), max: [0, 1, 2].map(i => max(...P.filter((_, j) => j % 3 === i))) }, F = 34962;
  const at = { POSITION: add(new Float32Array(P), 5126, 'VEC3', n, { mm: { min: mm.min.map(Math.fround), max: mm.max.map(Math.fround) }, tg: F }), NORMAL: add(new Int8Array(N), 5120, 'VEC3', n, { st: 4, nz: 1, tg: F }), _PART: add(new Uint8Array(K), 5121, 'SCALAR', n, { st: 4, tg: F }), JOINTS_0: add(new Uint8Array(J), 5121, 'VEC4', n, { tg: F }), WEIGHTS_0: add(new Uint8Array(W), 5121, 'VEC4', n, { nz: 1, tg: F }) };
  const idx = add(new Uint16Array(X), 5123, 'SCALAR', X.length, { tg: 34963 }), ib = add(new Float32Array(bones.flatMap(b => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -b[2][0], -b[2][1], -b[2][2], 1])), 5126, 'MAT4', bones.length);
  const nodes = bones.map(([name, par, p]) => { const q = par ? bones[I[par]][2] : [0, 0, 0], ch = bones.map((b, i) => b[1] === name ? i : -1).filter(i => i >= 0); return { name, translation: p.map((v, i) => v - q[i]), ...(ch.length ? { children: ch } : {}) }; }), nm = out.split('/').pop().replace('.glb', ''); nodes.push({ name: nm, mesh: 0, skin: 0 }, { name: 'root', children: [0, bones.length] });
  const js = { asset: { version: '2.0' }, extensionsUsed: ['KHR_mesh_quantization'], extensionsRequired: ['KHR_mesh_quantization'], scene: 0, scenes: [{ nodes: [nodes.length - 1] }], nodes, meshes: [{ primitives: [{ attributes: at, indices: idx, material: 0 }] }], skins: [{ joints: bones.map((_, i) => i), inverseBindMatrices: ib }], materials: [{ name: nm }], accessors: A, bufferViews: V, buffers: [{ byteLength: bin.length }] };
  let s = Buffer.from(JSON.stringify(js)); s = Buffer.concat([s, Buffer.alloc((4 - s.length % 4) % 4, 32)]); const h = (l, t) => { const b = Buffer.alloc(8); b.writeUInt32LE(l, 0); b.writeUInt32LE(t, 4); return b; }, H = Buffer.alloc(12); H.writeUInt32LE(0x46546C67, 0); H.writeUInt32LE(2, 4); H.writeUInt32LE(28 + s.length + bin.length, 8);
  fs.writeFileSync(out, Buffer.concat([H, h(s.length, 0x4E4F534A), s, h(bin.length, 0x4E4942), bin])); console.log(nm, '점', n, '면', X.length / 3, Math.round((28 + s.length + bin.length) / 1024) + 'KB');
}
const O = process.argv[2] || '.', M = (g, { p = [0, 0, 0], r = [0, 0, 0], s = [1, 1, 1] } = {}) => g.clone().applyMatrix4(new T.Matrix4().compose(new T.Vector3(...p), new T.Quaternion().setFromEuler(new T.Euler(...r)), new T.Vector3(...s))), v2 = L => L.map(p => new T.Vector2(...p));

/* ---- 닷: 재질 번호 0 겉 공, 1 짙은 쇠, 2 옅은 쇠, 3 눈 유리 ---- */
{ const R = .355, C = [0, R, 0], lr = .182, lz = Math.sqrt(R * R - lr * lr), S = [], y0 = 2 * R;
  S.push([M(new T.SphereGeometry(R, 48, 34), { p: C }), 0, 'ball']);
  S.push([M(new T.LatheGeometry(v2([[lr + .034, -.02], [lr + .036, .004], [lr + .024, .022], [lr + .006, .026], [lr - .010, .018], [lr - .016, .004]]), 48), { p: [0, R, lz], r: [PI / 2, 0, 0] }), 1, 'face']);
  const g = new T.SphereGeometry(R + .012, 36, 10, 0, PI * 2, 0, Math.asin(lr / (R + .012))); g.rotateX(PI / 2); S.push([M(g, { p: C }), 3, 'face']);
  const disc = new T.LatheGeometry(v2([[.104, -.03], [.102, .024], [.090, .036], [.064, .036], [.060, .028]]), 36), hub = new T.LatheGeometry(v2([[.061, .026], [.054, .034], [.0001, .036]]), 28);
  for (const s of [-1, 1]) S.push([M(disc, { p: [s * (R - .008), R, 0], r: [0, 0, -s * PI / 2] }), 2, 'face'], [M(hub, { p: [s * (R - .008), R, 0], r: [0, 0, -s * PI / 2] }), 1, 'face']);
  S.push([M(new T.SphereGeometry(.072, 24, 8, 0, PI * 2, 0, PI / 2), { p: [0, y0 - .012, 0], s: [1, .42, 1] }), 1, 'face']);
  const an = (x, y) => { const u = (y - y0) / .19, a = ss(.02, .3, u), b = ss(.3, .6, u), c = ss(.6, .9, u); return { face: 1 - a, tail0: a - b, tail1: b - c, tail2: c }; };
  S.push([M(new T.CylinderGeometry(.0115, .015, .17, 12, 8), { p: [0, y0 + .095, 0] }), 2, an], [M(new T.SphereGeometry(.041, 20, 14), { p: [0, y0 + .20, 0] }), 1, 'tail2']);
  // body와 head는 공 한가운데에 겹쳐 둠: 고개 숙임과 갸웃이 눈에 그대로 전해짐
  pack(O + '/dot.glb', [['hip', '', C], ['ball', 'hip', C], ['body', 'hip', C], ['head', 'body', C], ['face', 'head', C], ['tail0', 'face', [0, y0 + .01, 0]], ['tail1', 'tail0', [0, y0 + .065, 0]], ['tail2', 'tail1', [0, y0 + .12, 0]]], S); }

/* ---- 버드: 0 몸, 1 날개, 2 발 ---- */
{ const S = [], loft = (at, n, k) => { const P = [], I = []; for (let i = 0; i <= n; i++) { const [c, rx, ry, up] = at(i / n); for (let j = 0; j <= k; j++) { const a = j / k * PI * 2; P.push(c[0] + cos(a) * rx, c[1] + sin(a) * ry * cos(up), c[2] + sin(a) * ry * sin(up)); } } for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) { const a = i * (k + 1) + j, b = a + k + 1; I.push(a, b, a + 1, b, b + 1, a + 1); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals();
      const N = g.attributes.normal; for (let i = 0; i <= n; i++) { const a = i * (k + 1), q = new T.Vector3(N.getX(a) + N.getX(a + k), N.getY(a) + N.getY(a + k), N.getZ(a) + N.getZ(a + k)).normalize(); for (const j of [a, a + k]) N.setXYZ(j, q.x, q.y, q.z); } for (const [i, z] of [[0, 1], [n, -1]]) for (let j = 0; j <= k; j++) N.setXYZ(i * (k + 1) + j, 0, 0, z); return g; };
  const Y = .40, body = u0 => { const u = .5 - .5 * cos(PI * u0), z = .27 - u * .70, r = u < .42 ? Math.sqrt(max(0, 1 - ((.42 - u) / .42) ** 2)) : Math.pow(max(0, 1 - ((u - .42) / .58) ** 2.7), .56), b = max(0, u - .4); return [[0, Y + b * b * .06, z], .262 * r * (1 - .25 * b), .285 * r * (1 - .42 * b), -.5 * b]; };
  const hw = (x, y, z) => { const h = .85 * ss(-.16, .16, z + (y - Y) * .6), t = ss(-.16, -.36, z), a = ss(.24, .14, y) * (1 - t); return { head: h * (1 - a), hip: (1 - h) * (1 - t) * .5 + a, body: (1 - h) * (1 - t) * .5 * (1 - a), tail0: t * (1 - ss(-.30, -.42, z)), tail1: t * ss(-.30, -.42, z) }; };
  S.push([loft(body, 48, 40), 0, hw]);
  // 날개는 몸 겉면을 따라 붙인다: 그 자리 몸의 옆 너비를 찾아 살짝 띄움
  const ring = Array.from({ length: 101 }, (_, i) => body(i / 100)), surf = (y, z) => { let q = ring[0]; for (const r of ring) if (abs(r[0][2] - z) < abs(q[0][2] - z)) q = r; const h = (y - q[0][1]) / max(.01, q[2]); return max(.10, q[1] * Math.sqrt(max(0, 1 - h * h * .8))); };
  const add = (s, len, w, a, y, z, x) => loft(u0 => { const u = .5 - .5 * cos(PI * u0), v = Math.pow(max(0, sin(PI * Math.pow(u, .72))), .62), d = u * len, cy = Y + y - sin(a) * d, cz = z - cos(a) * d; return [[s * (surf(cy, cz) + x + .035 * u), cy, cz], .030 * v, w * v, 0]; }, 26, 22);
  for (const s of [-1, 1]) for (const f of [[.46, .118, .10, .02, .10, .004], [.34, .080, .48, -.075, .05, .010], [.24, .060, .80, -.13, .03, .012]]) S.push([add(s, ...f), 1, s < 0 ? 'wingL' : 'wingR']);
  for (const s of [-1, 1]) { const x = s * .088, L = s < 0 ? 'L' : 'R'; S.push([M(new T.CylinderGeometry(.018, .021, .12, 12, 3), { p: [x, .10, .015] }), 2, (a, y) => ({ ['leg' + L]: ss(.05, .08, y), ['foot' + L]: 1 - ss(.05, .08, y) })], [M(new T.SphereGeometry(1, 20, 12), { p: [x, .026, .043], s: [.048, .026, .066] }), 2, 'foot' + L]); for (const q of [-.027, 0, .027]) S.push([M(new T.SphereGeometry(.020, 12, 8), { p: [x + q, .02, .095 - abs(q) * .5] }), 2, 'foot' + L]); }
  const B = [['hip', '', [0, .22, 0]], ['body', 'hip', [0, .30, 0]], ['head', 'body', [0, .36, 0]], ['tail0', 'hip', [0, .41, -.20]], ['tail1', 'tail0', [0, .43, -.30]], ['tail2', 'tail1', [0, .45, -.38]]];
  for (const [L, s] of [['L', -1], ['R', 1]]) B.push(['ear' + L, 'head', [s * .1, .62, 0]], ['arm' + L, 'body', [s * .22, .42, .03]], ['hand' + L, 'arm' + L, [s * .27, .30, .06]], ['wing' + L, 'body', [s * .17, Y + .05, .02]], ['leg' + L, 'hip', [s * .088, .15, .015]], ['foot' + L, 'leg' + L, [s * .088, .045, .015]]);
  pack(O + '/bird.glb', B, S); }
