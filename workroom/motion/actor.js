/* 몸 하나: 몸 파일(body/*.json) → 뼈대, 얼굴, 용수철로 움직이는 3D 캐릭터.
   바깥(집 화면)은 땅 위의 자리와 방향, 속도만 준다. 발은 땅에 붙고, 무게와 흔들림은 여기서 셈한다.
   단위: 몸 안은 키 1, 땅은 지도 바닥 단위(HPX = 키 1이 지도 몇 px인가) */
import * as THREE from 'three';
import { dress, look } from './glb.js';
const { sin, cos, abs, min, max, PI, exp, hypot, sqrt, atan2, sign } = Math;
export const HPX = 40, PITCH = 11 * PI / 180, GROUND = .85;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = (x, a, b) => min(b, max(a, x)), lerp = (a, b, t) => a + (b - a) * t;
export const wrapA = a => { a = (a + PI) % (2 * PI); return a < 0 ? a + PI : a - PI; };
const dec = (s, T) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new T(u.buffer); };

/* ---- 몸 자세를 이루는 값들. 행동은 '목표값'만 적고, 실제 값은 용수철이 따라간다(그래서 멈출 때 출렁이고 이어짐이 끊기지 않는다) ---- */
export const REST = {
  hx: 0, hy: 0, hz: 0, hrx: 0, hry: 0, hrz: 0,            // 엉덩이 옮김, 기울임
  crx: 0, cry: 0, crz: 0, nrx: 0, nry: 0, nrz: 0,         // 가슴, 머리(x 앞으로 숙임, y 돌림, z 옆으로 기울임)
  lx: -.262, ly: .245, lz: .05, rx: .262, ry: .245, rz: .05,   // 두 손 자리(몸을 똑바로 세웠을 때 기준)
  fl: 0, fr: 0, flz: 0, frz: 0, ftl: 0, ftr: 0,          // 발 들기, 앞으로 내밀기, 발끝 들기
  s: 1, ear: 0, tail: 0, tside: 0, lie: 0,                       // 눌림과 늘어남, 귀 눕힘, 꼬리 들기, 꼬리 옆으로
  eye: 1, lx2: 0, ly2: 0, brow: 0, bang: 0, mouth: 0, blush: .22, smile: .5, lid: 0 };
const SPR = { hx: [3, .8], hy: [3.4, .62], hz: [3, .8], hrx: [2.6, .6], hry: [2.6, .7], hrz: [2.6, .6], crx: [3, .6], cry: [3, .65], crz: [3, .6], nrx: [3.4, .58], nry: [3.2, .7], nrz: [3, .55],
  lx: [4, .66], ly: [4, .62], lz: [4, .66], rx: [4, .66], ry: [4, .62], rz: [4, .66], s: [5, .42], ear: [4, .4], tail: [2, .45], tside: [2, .5], eye: [9, 1], lx2: [7, 1], ly2: [7, 1], brow: [6, .8], bang: [6, .8], mouth: [8, .8], blush: [2, 1], smile: [6, 1], fl: [6, .8], fr: [6, .8], flz: [4, .7], frz: [4, .7], ftl: [5, .6], ftr: [5, .6], lid: [8, 1], lie: [1.1, .95] };
const KEYS = Object.keys(REST);

const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: .55, ...o });
/* 부드러운 장난감 살갗: 칠은 몸의 처음 자리(bp)로 정해 가장자리가 또렷하고, 가장자리에 따뜻한 빛이 돈다 */
function skin(B) {
  const n = B.paint.length, m = new THREE.MeshStandardMaterial({ color: B.base, roughness: .62 }), C = c => new THREE.Color(c);
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { pC: { value: B.paint.map(p => V(...p.c)) }, pR: { value: B.paint.map(p => V(...p.r)) }, pK: { value: B.paint.map(p => { const c = C(p.col); return new THREE.Vector4(c.r, c.g, c.b, p.soft); }) } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aoB; varying vec3 vB; varying float vA;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvB = position; vA = aoB;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vB; varying float vA; uniform vec3 pC[${n}]; uniform vec3 pR[${n}]; uniform vec4 pK[${n}];
float h3(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719))) * 43758.5453); }
float n3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
for (int i = 0; i < ${n}; i++) { float d = length((vB - pC[i]) / pR[i]); diffuseColor.rgb = mix(diffuseColor.rgb, pK[i].rgb, 1. - smoothstep(1. - pK[i].w, 1. + pK[i].w, d)); }
${B.fur ? 'float fu = n3(vB * vec3(150., 26., 150.)) * .6 + n3(vB * vec3(70., 14., 70.)) * .4; diffuseColor.rgb *= .965 + .065 * fu;' : ''}
diffuseColor.rgb *= mix(vec3(.74, .62, .61), vec3(1.), smoothstep(.25, 1., vA));`)
      .replace('#include <opaque_fragment>', `float rim = pow(1. - clamp(dot(normalize(vViewPosition), normal), 0., 1.), 2.6); outgoingLight += diffuseColor.rgb * rim * .42;\n#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'skin' + n + (B.fur || 0);
  return m;
}
/* 털: 같은 그물을 겉면 밖으로 조금씩 밀어 여러 겹 그리고, 겹마다 털이 있는 자리만 남긴다(가까이 볼 때만) */
function furry(B, u) {
  const m = skin(B), base = m.onBeforeCompile;
  m.onBeforeCompile = s => {
    base(s); const L = (B.fur * .013).toFixed(4);
    s.vertexShader = s.vertexShader.replace('vB = position; vA = aoB;', `vB = position; vA = aoB; float face = smoothstep(.13, .2, position.z) * smoothstep(.5, .54, position.y) * (1. - smoothstep(.78, .84, position.y)) * (1. - smoothstep(.2, .26, abs(position.x))); transformed += (1. - face) * (normal + vec3(0., -.75, 0.) * ${u.toFixed(3)}) * ${(u * L).toFixed(5)};`);
    s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', `float st = n3(vB * vec3(120., 60., 120.) + 7.) * .62 + n3(vB * vec3(230., 90., 230.)) * .38; if (st < ${(.3 + .42 * u).toFixed(3)}) discard; if (vB.z > .16 && vB.y > .52 && vB.y < .8 && abs(vB.x) < .23) discard;\n#include <color_fragment>\ndiffuseColor.rgb *= ${(.98 + .05 * u).toFixed(3)};`);
  };
  m.customProgramCacheKey = () => 'fur' + u + B.name; return m;
}
function geom(L) {
  const g = new THREE.BufferGeometry(), p = dec(L.pos, Int16Array), P = new Float32Array(p.length); for (let i = 0; i < p.length; i++) P[i] = p[i] / 20000;
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(dec(L.nor, Int8Array), 3, true));
  g.setAttribute('aoB', new THREE.BufferAttribute(dec(L.ao, Uint8Array), 1, true)); g.setAttribute('skinIndex', new THREE.BufferAttribute(dec(L.si, Uint8Array), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(dec(L.sw, Uint8Array), 4, true));
  g.setIndex(new THREE.BufferAttribute(dec(L.idx, Uint16Array), 1)); return g;
}
const tube = (pts, r, mat, seg = 14) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => V(...p))), seg, r, 7), mat);
const ball = (r, mat, s) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 18, 14), mat); if (s) m.scale.set(...s); return m; };
const arc = (w, h, r, mat) => tube([[-w, 0, 0], [-w * .6, h * .72, .004], [0, h, .006], [w * .6, h * .72, .004], [w, 0, 0]], r, mat);
const starGeo = (R, r, d) => { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i * PI / 5 + PI / 2, q = i % 2 ? r : R; s[i ? 'lineTo' : 'moveTo'](cos(a) * q, sin(a) * q); } s.closePath(); return new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelSize: .008, bevelThickness: .008, bevelSegments: 3 }).center(); };

export class Actor {
  constructor(B, mind = {}) {
    this.B = B; this.mind = mind; this.t = Math.random() * 9;
    this.scene = new THREE.Scene(); this.root = new THREE.Group(); this.scene.add(this.root); this.props = {};
    this.p = { ...REST }; this.v = Object.fromEntries(KEYS.map(k => [k, 0])); this.T = { ...REST };
    this.x = 0; this.y = 0; this.vx = 0; this.vy = 0; this.ax = 0; this.ay = 0; this.yaw = 0; this.yawV = 0; this.phase = 0; this.amp = 0; this.air = 0; this.airV = 0;
    this.sec = { tx: [0, 0], ty: [0, 0], ear: [0, 0], an: [0, 0], az: [0, 0] };   // 딸려 움직이는 것(꼬리, 귀, 더듬이)
    if (B.hand) { const [hx, hy, hz] = B.hand; this.rest = { ...REST, lx: -hx, rx: hx, ly: hy, ry: hy, lz: hz, rz: hz }; } else this.rest = { ...REST }; Object.assign(this.p, this.rest); Object.assign(this.T, this.rest); this.expr = 'calm'; this.blinkT = 2; this.fx = []; this.light();
    const J = B.joint, bone = {}, mk = (n, at, par, pat) => { const b = new THREE.Bone(); b.position.set(at[0] - (pat?.[0] || 0), at[1] - (pat?.[1] || 0), at[2] - (pat?.[2] || 0)); par.add(b); bone[n] = b; b.bind = b.position.clone(); return b; };
    this.sq = new THREE.Group(); this.root.add(this.sq);
    const h = mk('hips', J.hips, this.sq), c = mk('chest', J.chest, h, J.hips), hd = mk('head', J.head, c, J.chest);
    for (const [S, sx] of [['R', 1], ['L', -1]]) {
      const m = v => [v[0] * sx, v[1], v[2]];
      mk('ua' + S, m(J.ua), c, J.chest); mk('fa' + S, m(J.fa), c, J.chest); mk('ha' + S, m(J.ha), c, J.chest);
      mk('th' + S, m(J.th), this.sq); mk('ft' + S, m(J.ft), this.sq); mk('ear' + S, m(J.ear), hd, J.head);
    }
    mk('t0', J.t0, h, J.hips); mk('t1', J.t1, bone.t0, J.t0); mk('t2', J.t2, bone.t1, J.t1);
    this.bone = bone; this.scene.updateMatrixWorld(true);
    this.body = {}; if (B.model) this.fit = dress(this); else { this.skel = new THREE.Skeleton(B.bones.map(n => bone[n])); this.mat = skin(B); }
    for (const q of ['lo', 'hi']) if (B[q]) { const s = new THREE.SkinnedMesh(geom(B[q]), this.mat); s.frustumCulled = false; s.bind(this.skel, new THREE.Matrix4()); this.root.add(s); this.body[q] = s; }
    if (B.fur && this.body.hi) for (let i = 1; i <= 7; i++) { const f = new THREE.SkinnedMesh(this.body.hi.geometry, furry(B, i / 7)); f.frustumCulled = false; f.bind(this.skel, new THREE.Matrix4()); this.body.hi.add(f); }
    this.quality('hi'); if (B.face) this.face();
    this.yArm = { l1: hypot(J.fa[0] - J.ua[0], J.fa[1] - J.ua[1]), l2: hypot(J.ha[0] - J.fa[0], J.ha[1] - J.fa[1]) };
  }
  quality(q) { for (const k in this.body) this.body[k].visible = k === q || !this.body[q]; }
  light() {
    const s = this.scene; this.hemi = new THREE.HemisphereLight('#fff9f2', '#d9bfae', 2.0); this.key = new THREE.DirectionalLight('#fff6ea', 1.75); this.key.position.set(-1.6, 2.6, 2.2);
    this.rim = new THREE.DirectionalLight('#ffe9d8', .8); this.rim.position.set(2, 1.6, -1.8); s.add(this.hemi, this.key, this.rim);
  }
  /* 얼굴: 머리 달걀의 겉면을 셈해 눈, 입, 눈썹을 그 위에 얹는다 */
  face() {
    const F = this.B.face, J = this.B.joint.head, hd = this.bone.head, G = this.fg = new THREE.Group(), [C, R] = F.skull;
    G.position.set(-J[0], -J[1], -J[2]); hd.add(G);
    const zE = ([c, r], x, y) => c[2] + r[2] * sqrt(max(.02, 1 - ((x - c[0]) / r[0]) ** 2 - ((y - c[1]) / r[1]) ** 2)), zAt = (x, y) => max(zE(F.skull, x, y), F.muzzle ? zE(F.muzzle, x, y) + .004 : -9);
    const put = (o, x, y, dz = 0) => { const z = zAt(x, y); o.position.set(x, y, z + dz); o.rotation.set(-(y - C[1]) / R[1] ** 2 * .035, (x - C[0]) / R[0] ** 2 * .045, 0); return o; };
    const dk = std(F.iris, { roughness: .18 }), ln = std(F.kind === 'cat' ? '#4a2621' : '#2b2f33', { roughness: .5 }), wh = new THREE.MeshBasicMaterial({ color: '#fff' });
    this.eyes = [-1, 1].map(s => {
      const g = put(new THREE.Group(), s * F.eye[0], F.eye[1], .001), op = new THREE.Group(), e = ball(1, dk, [F.eyeR[0], F.eyeR[1], .02]), h1 = ball(.011, wh, [1, 1, .5]), h2 = ball(.0055, wh, [1, 1, .5]);
      h1.position.set(-.011, .015, .019); h2.position.set(.012, -.013, .018); op.add(e, h1, h2);
      const up = arc(.034, .026, .0072, ln), dn = arc(.034, -.018, .0072, ln), sq = tube([[-.028 * s, .02, 0], [.02 * s, 0, .006], [-.028 * s, -.02, 0]], .0072, ln, 10);
      g.add(op, up, dn, sq); G.add(g); return { g, op, up, dn, sq, x: g.position.x, y: g.position.y };
    });
    const bm = std(F.brow, { roughness: .8 });
    this.brows = [-1, 1].map(s => { const b = put(tube([[-.034, 0, 0], [0, .008, .005], [.034, 0, 0]], .0095, bm, 8), s * F.eye[0], F.eye[1] + .1, .008); b.userData = { x: b.position.x, y: b.position.y, s }; G.add(b); return b; });
    const pk = new THREE.MeshBasicMaterial({ color: '#ff6f78', transparent: true, opacity: 0, depthWrite: false }); this.blushM = pk;
    for (const s of [-1, 1]) G.add(put(ball(1, pk, [.042, .026, .006]), s * F.blush[0], F.blush[1], .001));
    const red = std('#7b2028', { roughness: .7 }), tg = std('#ff8d8f', { roughness: .5 });
    if (F.kind === 'cat') {
      G.add(put(ball(1, std('#b9584c', { roughness: .3 }), [.024, .016, .013]), 0, F.nose[0], .006));
      const mm = std(F.mc, { roughness: .6 }), M = put(new THREE.Group(), 0, F.mouth[0], .004); G.add(M);
      const sm = new THREE.Group(); sm.add(tube([[-.054, .014, -.002], [-.042, -.004, .001], [-.026, -.01, .003], [-.008, -.002, .004], [0, .014, .004]], .0068, mm), tube([[0, .014, .004], [.008, -.002, .004], [.026, -.01, .003], [.042, -.004, .001], [.054, .014, -.002]], .0068, mm));
      const fr = tube([[-.032, -.012, 0], [0, .008, .004], [.032, -.012, 0]], .006, mm), op = new THREE.Group(), t = ball(1, tg, [.022, .014, .012]); t.position.set(0, -.016, .006);
      op.add(ball(1, red, [.036, .034, .012]), t); op.position.y = -.012; M.add(sm, fr, op); this.mo = { sm, fr, op };
    } else {
      const og = std('#f2a02d', { roughness: .4 }), M = put(new THREE.Group(), 0, F.beak[0], -.006); M.rotation.set(0, 0, 0); G.add(M);
      const up = ball(1, og, [.055, .026, .062]), lo = ball(1, og, [.042, .016, .05]), inn = ball(1, red, [.032, .012, .04]); up.position.set(0, .008, .012); lo.position.set(0, -.006, .006); inn.position.set(0, -.002, .006);
      const jaw = new THREE.Group(); jaw.add(lo, inn); M.add(up, jaw); this.mo = { up, jaw };
    }
    if (F.glasses) {
      const g = F.glasses, m = std(g.col, { roughness: .35 }), lens = new THREE.MeshStandardMaterial({ color: '#fff', transparent: true, opacity: .26, roughness: .05, depthWrite: false }), W = this.specs = new THREE.Group();
      for (const s of [-1, 1]) { const q = new THREE.Group(); q.add(new THREE.Mesh(new THREE.TorusGeometry(g.r, .0082, 10, 40), m), new THREE.Mesh(new THREE.CircleGeometry(g.r, 28), lens)); q.position.set(s * g.x, g.y, .243); q.rotation.y = s * .2; W.add(q); W.add(tube([[s * (g.x + g.r - .004), g.y + .006, .222], [s * .285, g.y + .008, .12], [s * .272, g.y + .012, -.02]], .007, m)); }
      W.add(tube([[-(g.x - g.r + .004), g.y + .008, .262], [0, g.y + .024, .272], [g.x - g.r + .004, g.y + .008, .262]], .0075, m)); G.add(W);
    }
    if (F.goggles) {
      const gr = std('#b3b9c6', { roughness: .3, metalness: .25 }), bl = std('#8fd0d6', { roughness: .4 }), W = this.specs = new THREE.Group(), y = .636, pt = (a, r, dy = 0) => [sin(a) * r * 1.08, y + dy, cos(a) * r];
      const rim = (dy, r) => tube(Array.from({ length: 13 }, (_, i) => pt(-1.02 + i * .17, r, dy)), .0095, gr, 40); W.add(rim(.05, .25), rim(-.045, .262));
      for (const s of [-1, 1]) { W.add(tube([pt(s * 1.02, .25, .05), pt(s * 1.1, .256, 0), pt(s * 1.02, .262, -.045)], .0095, gr), tube([pt(s * 1.1, .256), pt(s * 1.3, .25), pt(s * 1.6, .25)], .012, gr)); const c = new THREE.Mesh(new THREE.CylinderGeometry(.058, .062, .045, 26), gr), d = new THREE.Mesh(new THREE.CylinderGeometry(.043, .046, .06, 26), bl); for (const q of [c, d]) { q.rotation.z = PI / 2; q.position.set(s * .276, y, -.01); W.add(q); } }
      W.add(tube(Array.from({ length: 11 }, (_, i) => { const a = PI / 2 + .1 + i * (PI - .2) / 10; return [sin(a) * .268, y, cos(a) * .238]; }), .011, gr, 30));
      const lens = new THREE.Mesh(new THREE.CylinderGeometry(.252, .26, .09, 32, 1, true, -1.0, 2.0), new THREE.MeshStandardMaterial({ color: '#dff4f6', transparent: true, opacity: .2, roughness: .05, depthWrite: false, side: THREE.DoubleSide })); lens.scale.x = 1.08; lens.position.y = y + .002; W.add(lens); G.add(W);
    }
    if (F.antenna) { const A = this.ant = new THREE.Group(); A.position.set(0, .815, 0); const st = tube([[0, 0, 0], [0, .06, 0], [0, .105, 0]], .0085, std('#5fb3a6')), q = new THREE.Mesh(starGeo(.056, .029, .022), std('#f5dc5c', { roughness: .35 })); q.position.y = .142; this.star = q; A.add(st, q); G.add(A); }
  }
  /* 손에 드는 것 */
  prop(name) {
    if (this.props[name]) return this.props[name];
    const g = new THREE.Group(), add = (geo, col, x, y, z, o) => { const m = new THREE.Mesh(geo, std(col, o)); m.position.set(x, y, z); g.add(m); return m; }, box = (a, b, c) => new THREE.BoxGeometry(a, b, c);
    if (name === 'box') { add(box(.3, .2, .22), '#c98f56', 0, 0, 0, { roughness: .85 }); add(box(.055, .203, .223), '#e4bb86', 0, 0, 0, { roughness: .7 }); }
    if (name === 'mug') { add(new THREE.CylinderGeometry(.043, .038, .08, 22), '#fbf6ee', 0, 0, 0); add(new THREE.CylinderGeometry(.038, .038, .004, 22), '#6b3f28', 0, .039, 0); const h = add(new THREE.TorusGeometry(.024, .008, 8, 16), '#fbf6ee', .045, 0, 0); }
    if (name === 'book') { for (const s of [-1, 1]) { const p = add(box(.11, .008, .15), '#fffaf0', s * .053, .012, 0); p.rotation.z = s * .3; const c = add(box(.12, .01, .16), '#a8322f', s * .056, .002, 0); c.rotation.z = s * .3; } }
    if (name === 'note') { add(box(.11, .012, .14), '#f4eee0', 0, 0, 0); add(box(.115, .008, .145), '#6e7d52', 0, -.01, 0); }
    if (name === 'pencil') { const p = add(new THREE.CylinderGeometry(.008, .008, .11, 8), '#d49a3a', 0, .03, 0); p.rotation.z = -.5; }
    if (name === 'paper') { for (let i = 0; i < 4; i++) { const p = add(box(.15, .006, .19), i % 2 ? '#fffdf7' : '#f1ead9', (i % 2) * .008, i * .009, 0); p.rotation.y = (i - 1.5) * .05; } }
    if (name === 'laptop') { add(box(.24, .012, .16), '#c5cad2', 0, 0, 0, { metalness: .4, roughness: .35 }); const s = add(box(.24, .15, .01), '#aeb5bf', 0, .075, .085, { metalness: .4, roughness: .35 }); s.rotation.x = .25; }
    this.root.add(g); g.visible = false; g.w = 0; g.vel = V(); return this.props[name] = g;
  }
  /* 떠오르는 작은 표시(땀, 느낌표, 별, 하트, 잠, 김) — 튀어나와 중력을 받아 떨어지거나 떠오른다 */
  puff(kind, n = 1) {
    for (let i = 0; i < n; i++) {
      let m, o = { life: 1.4, g: 0, vy: .25, vx: 0, spin: 0 };
      if (kind === 'sweat') { m = ball(1, std('#7cc7f0', { roughness: .15 }), [.019, .03, .019]); o = { life: .9, g: -1.5, vy: .42, vx: (i % 2 ? -1 : 1) * .32, x: (i % 2 ? -1 : 1) * .24, y: .86 }; }
      if (kind === 'conf') { m = new THREE.Mesh(starGeo(.032, .016, .01), std(['#ffcf4d', '#ff8b7a', '#74c9b7', '#8fb4ff'][i % 4], { roughness: .4 })); const a = -1 + 2 * (i + .5) / n; o = { life: 1.35, g: -2.3, vy: 1.15 + .25 * (i % 3), vx: a * .75, x: a * .1, y: .95, spin: 6 }; }
      if (kind === 'heart') { const s = new THREE.Shape(); s.moveTo(0, -.03); s.bezierCurveTo(-.055, .01, -.03, .045, 0, .018); s.bezierCurveTo(.03, .045, .055, .01, 0, -.03); m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .012, bevelSize: .005, bevelThickness: .005 }), std('#ff6b7d', { roughness: .35 })); o = { life: 1.5, g: 0, vy: .22, vx: .1 * (i % 2 ? -1 : 1), x: .18 * (i % 2 ? -1 : 1), y: .95 + .05 * i }; }
      if (kind === 'bang') { m = new THREE.Group(); const c = std('#e0453b', { roughness: .35 }), a = new THREE.Mesh(new THREE.CylinderGeometry(.021, .011, .085, 12), c), b = ball(.014, c); a.position.y = .035; b.position.y = -.03; m.add(a, b); o = { life: 1.1, g: 0, vy: .05, x: .33, y: 1, pop: 1 }; }
      if (kind === 'z') { const c = std('#7d8fc4', { roughness: .5 }); m = tube([[-.025, .03, 0], [.025, .03, 0], [.024, .028, 0], [-.024, -.028, 0], [-.025, -.03, 0], [.025, -.03, 0]], .008, c, 30); o = { life: 2.4, g: 0, vy: .13, vx: .06, x: .2, y: .85 }; }
      if (kind === 'sigh' || kind === 'steam') { m = ball(.026, new THREE.MeshBasicMaterial({ color: '#fff', transparent: true, opacity: .75, depthWrite: false })); o = kind === 'sigh' ? { life: .9, g: 0, vy: -.02, vz: .3, vx: .16, x: .07, y: .58, z: .3, grow: 1.6, fade: .75 } : { life: 1.2, g: 0, vy: .2, vx: .02, x: this.steam?.x ?? .1, y: this.steam?.y ?? .5, z: this.steam?.z ?? .3, grow: 1, fade: .5 }; }
      m.position.set(o.x || 0, (o.y || .9) * (this.mind.size || 1), o.z ?? .12); this.root.add(m); m.scale.multiplyScalar(.01); this.fx.push({ m, o, t: -(i * (kind === 'conf' ? .015 : .16)), s: m.scale.clone().multiplyScalar(100) });
    }
  }
  tickFx(dt) {
    this.fx = this.fx.filter(f => {
      f.t += dt; if (f.t < 0) return true; const { m, o } = f, u = f.t / o.life;
      if (u >= 1) { this.root.remove(m); m.traverse(q => { q.geometry?.dispose(); q.material?.dispose(); }); return false; }
      o.vy += (o.g || 0) * dt; m.position.x += (o.vx || 0) * dt; m.position.y += o.vy * dt; m.position.z += (o.vz || 0) * dt; m.rotation.z += (o.spin || 0) * dt; m.rotation.y = -this.root.rotation.y;
      const k = (u < .15 ? u / .15 * (1 + .25 * sin(u / .15 * PI)) : u > .75 ? (1 - u) / .25 : 1) * (1 + (o.grow || 0) * u); m.scale.copy(f.s).multiplyScalar(max(.01, k)); if (o.fade) m.material.opacity = o.fade * (1 - u); return true;
    });
  }
  /* 한 걸음 셈: 바깥에서 x, y, vx, vy, yaw(바라볼 쪽)를 먼저 고친 뒤 부른다 */
  step(dt) {
    dt = min(dt, .05); this.t += dt; const M = this.mind, T = this.T, sp = hypot(this.vx, this.vy), yaw = this.yaw, fwd = [sin(yaw), cos(yaw)];
    const af = (this.ax * fwd[0] + this.ay * fwd[1]) / HPX, al = (this.ax * cos(yaw) - this.ay * sin(yaw)) / HPX;   // 앞뒤, 옆 가속
    // 걸음: 빠르기에 맞춰 보폭과 걸음 수가 함께 는다. 땅에 닿은 발은 땅과 같은 빠르기로 뒤로 간다 → 미끄러지지 않음
    const run = clamp((sp - 62) / 45, 0, 1), k = min(1, sp / 9), spH = sp / HPX, turn = min(1, abs(this.yawV) / 2.5) * (1 - k), S = (M.stride || .34) * lerp(.62, 1, clamp(sp / 46, 0, 1)) * lerp(1, 1.5, run), duty = lerp(.6, .42, run);
    this.phase = (this.phase + dt * (spH / S + turn * 1.6)) % 1; this.amp += (max(k, turn * .5) - this.amp) * min(1, dt * 14);
    const A = S * duty / 2 * k, w = this.amp, ph = this.phase, d = sp > 1 ? [this.vx / sp, this.vy / sp] : fwd, legs = [];
    for (let i = 0; i < 2; i++) { const u = (ph + i * .5) % 1; let o, h = 0, q = 0; if (u < duty) { o = A * (1 - 2 * u / duty); } else { const s = (u - duty) / (1 - duty), e = s * s * (3 - 2 * s); o = A * (2 * e - 1); h = sin(PI * s) * (M.lift || .06) * w * lerp(1, 1.5, run); q = s < .5 ? .55 : -.35 * (1 - s); } legs.push({ o, h, q: q * w }); }
    if (M.gait === 'hop') { const u = ph, s = (u - duty) / (1 - duty), up = u < duty ? 0 : sin(PI * s) * (M.lift || .07) * w * lerp(1, 1.4, run); for (const g of legs) { g.o = legs[0].o; g.h = up; g.q = legs[0].q * .6; } this.hopY = u < duty ? -.03 * w * sin(PI * u / duty) : up; } else this.hopY = 0;   // 두 발 모아 콩콩: 디딜 때 움츠렸다가 같이 뜬다
    const c2 = cos(4 * PI * (ph - .06)), sw = sin(2 * PI * (ph + .2)), G = this.gait = {   // 몸통의 흔들림: 디딘 발 쪽으로 무게가 실린다
      hy: w * ((M.bob || .016) * (c2 * -1) - .006) + run * w * .025 * abs(sin(2 * PI * ph)), hx: w * -sw * (M.sway || .02), hrz: w * sw * (M.roll || .07), hry: w * sw * .12, cry: w * -sw * .2, crz: w * -sw * (M.roll || .07) * .7, hrx: run * .22 * w + clamp(af * .05, -.2, .2) + sp / 62 * .05, nrz: w * -sw * (M.roll || .07) * -.2, arm: w * sw * (M.arm ?? .085) * lerp(1, 1.5, run), crz2: clamp(-al * .035, -.15, .15) };
    if (M.gait === 'hop' || M.gait === 'roll') { for (const q of ['hx', 'hrz', 'hry', 'cry', 'crz', 'nrz', 'arm']) G[q] = 0; G.hy = this.hopY; }
    if (M.gait === 'roll') { G.hrx = 0; const R = (this.B.radius || .3) * (M.size || 1), Q = this.ballQ ||= new THREE.Quaternion(), q = new THREE.Quaternion();   // 굴러가기: 간 거리만큼만 구르고(미끄러지지 않음), 멈추면 바로 선다
      if (sp > 1) Q.premultiply(q.setFromAxisAngle(V(d[1], 0, -d[0]), spH * dt / R)).normalize(); else Q.slerp(q.identity(), min(1, dt * 7)); }
    const NS = Math.ceil(dt / .009); for (const K of KEYS) { const [f, z] = SPR[K], q = 2 * PI * f * (M.snap || 1); let n = NS, h = dt / n; while (n--) { this.v[K] = (this.v[K] + q * q * h * (T[K] - this.p[K])) / (1 + 2 * z * q * h + q * q * h * h); this.p[K] += this.v[K] * h; } /* 음해 적분: 화면이 느려도 튀지 않는다 */ }
    if (this.air > 0 || this.airV > 0) { this.airV -= 5.2 * dt; this.air += this.airV * dt; if (this.air <= 0) { this.v.s -= min(3.2, abs(this.airV) * 1.6); this.air = 0; this.airV = 0; this.onLand?.(); } }
    const p = this.p, b = this.bone, br = sin(this.t * (M.breath || 1.9)) * .006;
    // 눌림과 늘어남: 부피는 그대로. 공중에서는 빠를수록 길어진다
    const sq = clamp(p.s + clamp(abs(this.airV) * .07, 0, .1) * (this.air > 0 ? 1 : 0), .72, 1.25), sx = 1 / sqrt(sq);
    const Z = M.size || 1; this.sq.scale.set(sx * Z, sq * Z, sx * Z); this.root.rotation.y = yaw - (this.B.turn || .3) * sin(yaw) * (this.flat ? 0 : 1); this.root.position.y = this.air + (this.base || 0); this.root.rotation.x = -.87 * p.lie;   // 눕기: 머리가 지도의 위쪽으로 가고 얼굴은 보인다
    const J = this.B.joint, H = b.hips; H.position.set(J.hips[0] + p.hx + G.hx, J.hips[1] + p.hy + G.hy, J.hips[2] + p.hz); H.rotation.set(p.hrx + G.hrx, p.hry + G.hry, p.hrz + G.hrz);
    b.chest.rotation.set(p.crx - br * 2, p.cry + G.cry, p.crz + G.crz + G.crz2); b.chest.scale.setScalar(1 + br);
    b.head.rotation.set(-.03 + p.nrx - (p.hrx + G.hrx) * .55 - p.crx * .3, p.nry - (G.hry + G.cry) * .8, p.nrz + G.nrz - G.crz2);
    this.arms(p, G); H.updateMatrix(); this.legs(p, legs, d); this.second(dt, af, al, w, ph); if (this.B.face || this.mat?.face) this.expression(dt); this.fit?.(); this.tickFx(dt);
  }
  arms(p, G) {
    const b = this.bone, J = this.B.joint, c = J.chest, { l1, l2 } = this.yArm, u = V(), q = V(), bd = V(), P = V();
    for (const S of ['R', 'L']) {
      const sx = S === 'R' ? 1 : -1, sh = V(J.ua[0] * sx, J.ua[1], J.ua[2]), g = S === 'R' ? 1 : -1, t = V(p[S === 'R' ? 'rx' : 'lx'], p[S === 'R' ? 'ry' : 'ly'] + abs(G.arm) * .25, p[S === 'R' ? 'rz' : 'lz'] + G.arm * g * (this.hold ? .15 : 1));
      u.copy(t).sub(sh); let L = u.length() || 1e-3; const mx = (l1 + l2) * 1.38; if (L > mx) { u.multiplyScalar(mx / L); L = mx; t.copy(sh).add(u); } u.normalize();
      const f = max(1, L / (l1 + l2) * 1.001), a = l1 * f, bb = l2 * f, co = clamp((a * a + L * L - bb * bb) / (2 * a * L), -1, 1), si = sqrt(1 - co * co);
      P.set(sx * .8, -.55, -.35); P.addScaledVector(u, -P.dot(u)).normalize(); const el = sh.clone().addScaledVector(u, a * co).addScaledVector(P, a * si);
      const set = (n, at, dir, b0, b1) => { bd.set((b1[0] - b0[0]) * sx, b1[1] - b0[1], b1[2] - b0[2]).normalize(); b[n].position.set(at.x - c[0], at.y - c[1], at.z - c[2]); b[n].quaternion.setFromUnitVectors(bd, dir); };
      set('ua' + S, sh, q.copy(el).sub(sh).normalize().clone(), J.ua, J.fa); set('fa' + S, el, q.copy(t).sub(el).normalize().clone(), J.fa, J.ha); set('ha' + S, t, q.clone(), J.fa, J.ha);
    }
  }
  legs(p, L, d) {   // 발은 땅의 실제 자리에. 지도는 위에서 비스듬히 본 땅이라, 멀어지는 발은 화면에서도 그만큼 위로 간다
    this.gl = L; const b = this.bone, J = this.B.joint, yw = this.root.rotation.y, cy = cos(yw), sy = sin(yw), v = V(), o = V(), H = b.hips.matrix;
    [['R', 0, 1], ['L', 1, -1]].forEach(([S, i, sx]) => {
      const g = L[i], wx = d[0] * g.o, wz = d[1] * g.o * GROUND, up = (-GROUND * d[1] * g.o + wz * sin(PITCH)) / cos(PITCH), fz = p[S === 'R' ? 'frz' : 'flz'], fl = p[S === 'R' ? 'fr' : 'fl'], tip = p[S === 'R' ? 'ftr' : 'ftl'];
      const F = b['ft' + S]; F.position.set(J.ft[0] * sx + wx * cy - wz * sy + p.hx * fz, J.ft[1] + g.h + fl + up, J.ft[2] + wx * sy + wz * cy + fz); F.rotation.set(g.q - tip, 0, 0);
      v.set(J.th[0] * sx - J.hips[0], J.th[1] - J.hips[1], J.th[2] - J.hips[2]).applyMatrix4(H); const T = b['th' + S]; T.position.copy(v); o.copy(F.position).sub(v); const l = o.length(), l0 = J.th[1] - J.ft[1]; T.quaternion.setFromUnitVectors(V(0, -1, 0), o.normalize()); T.scale.set(1, clamp(l / l0, .55, 1.7), 1);
    });
  }
  second(dt, af, al, w, ph) {   // 꼬리, 귀, 더듬이: 몸이 움직인 만큼 늦게 따라오는 용수철
    const M = this.mind, s = this.sec, b = this.bone, p = this.p, sp = (k, t, f, z) => { const q = 2 * PI * f, a = s[k]; let n = Math.ceil(dt / .009), h = dt / n; while (n--) { a[1] = (a[1] + q * q * h * (t - a[0])) / (1 + 2 * z * q * h + q * q * h * h); a[0] += a[1] * h; } return a[0]; };
    const vy = this.v.hy + this.airV, wag = sin(this.t * (this.wagF || 1.6)) * (this.wag ?? .22);
    const tx = sp('tx', p.tail - vy * .35 - af * .04, 2.1, .32), ty = sp('ty', p.tside + wag + sin(2 * PI * ph) * w * .3 - this.yawV * .12, 1.8, .35);
    b.t0.rotation.set(tx * .5, ty * .5, 0); b.t1.rotation.set(tx * .55, ty * .8, 0); b.t2.rotation.set(tx * .7 + sin(this.t * 2.3) * .08, ty * .9, sin(this.t * 1.9 - 1) * .1);
    const e = sp('ear', p.ear - vy * .35, 4.2, .28), tw = this.earTw > 0 ? sin(this.earTw * 45) * .3 : 0; if (this.earTw > 0) this.earTw -= dt;
    b.earR.rotation.set(e * -.35, 0, -e * .55); b.earL.rotation.set(e * -.35, 0, e * .55 + tw);
    if (this.ant) { this.ant.rotation.x = sp('an', -af * .1 - this.v.nrx * .06 - this.v.hrx * .05, 2.6, .13); this.ant.rotation.z = sp('az', al * .1 + this.v.nrz * .07 - this.v.hrz * .05 - this.gait.hrz * 1.4, 2.4, .13) + (this.antDroop || 0); this.star.rotation.y = this.t * .6; }
  }
  expression(dt) {
    const p = this.p, E = this.eyeKind || 'open'; this.blinkT -= dt; if (p.eye > 1.12 || this.expr === 'wow') this.blinkT = max(this.blinkT, .8); if (this.blinkT < -.13) this.blinkT = 1.8 + Math.random() * 3.6; const bl = this.blinkT < 0 && E === 'open' ? .08 : 1;
    if (this.mat.face) return look(this, E, p.eye * (this.blinkT < 0 && E === 'open' ? (this.blinkT > -.04 || this.blinkT < -.1 ? .5 : .08) : 1));
    this.eyes.forEach((e, i) => {
      const o = E === 'open' ? clamp(p.eye * bl, .06, 1.35) : 0; e.op.visible = o > .16; e.op.scale.set(lerp(1.05, 1, o) * max(1, o * .96), min(1.3, o), 1); e.up.visible = E === 'happy'; e.sq.visible = E === 'squint'; e.dn.visible = E === 'shut' || E === 'open' && o <= .16;
      e.g.position.x = e.x + p.lx2 * .02; e.g.position.y = e.y + p.ly2 * .018; });
    this.brows.forEach(b => { const u = b.userData, a = abs(p.bang) + abs(p.brow); b.visible = a > .12; b.position.y = u.y + p.brow * .03; b.rotation.z = u.s * p.bang * .5; b.scale.setScalar(clamp(a * 1.8, .01, 1)); });
    this.blushM.opacity = clamp(p.blush, 0, 1) * .5; const m = this.mo, o = clamp(p.mouth, 0, 1);
    if (m.jaw) { m.jaw.rotation.x = o * .62; m.up.rotation.x = -o * .16 + (p.smile < 0 ? .12 : 0); }
    else { m.op.visible = o > .12; m.op.scale.set(this.expr === 'yawn' ? lerp(.6, 1.15, o) : lerp(.6, 1.1, this.round ? .25 : o), max(.1, o * (this.expr === 'yawn' ? 1.75 : 1.2)), 1); m.sm.visible = p.smile > .6 || o <= .3 && p.smile >= -.1; m.fr.visible = o <= .12 && p.smile < -.1; m.sm.scale.set(lerp(.72, 1.08, clamp(p.smile, 0, 1)), lerp(.35, 1.1, clamp(p.smile, 0, 1)), 1); }
  }
  /* 손에 든 것의 자리: 두 손 사이(또는 오른손)를 용수철로 따라간다 → 무거우면 처진다 */
  carry(name, on, at, dt, heavy = 0) {
    const g = this.prop(name); g.w += ((on ? 1 : 0) - g.w) * min(1, dt * 12); g.visible = g.w > .04; if (!g.visible) return; const c = this.bone.chest, R = V(), L = V(); this.root.updateMatrixWorld(true);
    this.bone.haR.getWorldPosition(R); this.bone.haL.getWorldPosition(L); this.root.worldToLocal(R); this.root.worldToLocal(L);
    const t = at === 'R' ? R : at === 'L' ? L : R.add(L).multiplyScalar(.5); if (heavy) t.y += -.02; t.add(V(...(this.offs || [0, 0, 0]))); t.z += this.B.reach || 0; g.position.copy(t); g.rotation.set(at === 'C' ? this.p.crx + this.p.hrx : .1, 0, 0); g.scale.setScalar(max(.01, g.w) * (name === 'book' ? 1.3 : 1)); if (name === 'book') g.rotation.x -= .95;   /* 책은 읽는 이 쪽으로 세워 앞에서는 표지가 보인다 */
    if (name === 'mug') this.steam = { x: g.position.x, y: g.position.y + .07, z: g.position.z };
  }
}

/* 그리는 곳: 화면 밖의 도화지 하나에 캐릭터를 한 칸씩 그려 돌려준다(캐릭터가 늘어도 그림판은 하나) */
export class Painter {
  constructor(px = 256) {
    this.px = px; this.canvas = document.createElement('canvas'); this.r = new THREE.WebGLRenderer({ canvas: this.canvas, alpha: true, antialias: true, powerPreference: 'low-power', premultipliedAlpha: true });
    this.r.setPixelRatio(1); this.r.setSize(px, px, false); this.r.toneMapping = THREE.NoToneMapping; this.r.setClearColor(0, 0); this.W = 1.7;   // 칸 하나 = 키의 1.7배
    const c = this.cam = new THREE.OrthographicCamera(-.85, .85, 1.4, -.3, .1, 10); this.look(0);
  }
  look(yaw = 0, pitch = PITCH) { const c = this.cam; c.position.set(sin(yaw) * cos(pitch) * 4, sin(pitch) * 4, cos(yaw) * cos(pitch) * 4); c.lookAt(0, 0, 0); }
  size(px) { if (px !== this.px) { this.px = px; this.r.setSize(px, px, false); } }
  /* 여럿을 한 장에 모아 그린다. WebGL에서 2D로 옮기는 일이 가장 비싸서 한 장면에 한 번만 한다. 돌려주는 것은 2D 도화지와 칸 자리 */
  sheet(L, px, before) {
    const n = L.length, w = min(4, n), h = Math.ceil(n / w), r = this.r, key = px + 'x' + max(this.sw || 0, w) + 'x' + max(this.sh || 0, h); if (this.sp !== px) { this.sw = 0; this.sh = 0; this.sp = px; } this.sw = max(this.sw, w); this.sh = max(this.sh, h);
    if (this.px !== key) { this.px = px + 'x' + this.sw + 'x' + this.sh; r.setSize(px * this.sw, px * this.sh, false); } r.setScissorTest(false); r.clear(); r.autoClear = false; r.setScissorTest(true); const H = px * this.sh, at = [];
    L.forEach((a, i) => { const x = i % w * px, y = (i / w | 0) * px; r.setViewport(x, H - y - px, px, px); r.setScissor(x, H - y - px, px, px); before?.(a, 1); r.render(a.scene, this.cam); before?.(a, 0); at.push([x, y]); }); r.autoClear = true; r.setScissorTest(false); r.setViewport(0, 0, px * this.sw, H);
    const c = this.flat ||= document.createElement('canvas'); if (c.width !== px * this.sw || c.height !== H) { c.width = px * this.sw; c.height = H; } const x = this.fx ||= c.getContext('2d'); x.globalCompositeOperation = 'copy'; { const W = px * w, Q = px * h; x.drawImage(this.canvas, 0, 0, W, Q, 0, 0, W, Q); } return { c, at };
  }
  draw(a) { this.r.render(a.scene, this.cam); return this.canvas; }   // 발바닥 가운데 = 가로 1/2, 세로 1.4/1.7
}
export const FOOT = 1.4 / 1.7, TILE = 1.7;
