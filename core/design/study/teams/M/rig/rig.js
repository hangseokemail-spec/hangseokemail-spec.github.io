/* 견본 캐릭터 움직이는 틀. 자료의 약속은 ../README.md '움직임 자료'와 '표정 자료'.
   브라우저: window.Rig, 노드: require('./rig.js'). 그리는 곳은 캔버스 2D. */
(function (root) {
  'use strict';
  const D = Math.PI / 180, { sin, cos, min, max, abs, hypot, PI } = Math;
  const lerp = (a, b, k) => a + (b - a) * k;
  const EASE = {
    lin: k => k, in: k => k * k, out: k => 1 - (1 - k) * (1 - k),
    io: k => k * k * (3 - 2 * k), hold: k => (k < 1 ? 0 : 1),
    over: k => { const c = 1.9, x = k - 1; return 1 + (c + 1) * x * x * x + c * x * x; }
  };

  /* ---------- 색 ---------- */
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  function mix(a, b, k) { const x = hex(a), y = hex(b); return '#' + x.map((v, i) => Math.round(lerp(v, y[i], k)).toString(16).padStart(2, '0')).join(''); }

  /* ---------- 움직임 읽기 ---------- */
  const CH = [['hip', 2], ['lean'], ['chest'], ['head'], ['armF', 2], ['armB', 2], ['footF', 3], ['footB', 3], ['sq'], ['rot']];
  function prep(m) {
    if (m._v) return m;
    m._v = m.keys.map(k => CH.flatMap(([n, c]) => (c ? k[n] : [k[n]])));
    const n = m.keys.length, T = m.keys.map(k => k.t);
    /* 튀지 않는 곡선(피치-칼슨). ease가 lin인 구간에서만 쓴다 */
    m._s = m._v.map((v, i) => v.map((x, c) => {
      let p = i - 1, q = i + 1;
      let d0, d1;
      if (p >= 0) d0 = (x - m._v[p][c]) / max(1e-6, T[i] - T[p]);
      else if (m.loop) d0 = (m._v[n - 1][c] - m._v[n - 2][c]) / max(1e-6, T[n - 1] - T[n - 2]);
      if (q < n) d1 = (m._v[q][c] - x) / max(1e-6, T[q] - T[i]);
      else if (m.loop) d1 = (m._v[1][c] - m._v[0][c]) / max(1e-6, T[1] - T[0]);
      if (d0 === undefined) return d1; if (d1 === undefined) return d0;
      return d0 * d1 <= 0 ? 0 : 2 * d0 * d1 / (d0 + d1);
    }));
    return m;
  }
  function pose(m, t) {
    prep(m);
    t = m.loop ? ((t % 1) + 1) % 1 : min(1, max(0, t));
    const K = m.keys; let i = 0;
    while (i < K.length - 2 && t >= K[i + 1].t) i++;
    const a = K[i], b = K[i + 1], h = max(1e-6, b.t - a.t), k = min(1, max(0, (t - a.t) / h));
    const va = m._v[i], vb = m._v[i + 1], out = [], lin = !a.ease || a.ease === 'lin', e = (EASE[a.ease] || EASE.lin)(k);
    for (let c = 0; c < va.length; c++) {
      const foot = c >= 9 && c <= 14, base = c < 12 ? 9 : 12, planted = foot && va[base + 1] <= .012 && vb[base + 1] <= .012;
      if (lin && !planted) {
        const k2 = k * k, k3 = k2 * k;
        out.push((2 * k3 - 3 * k2 + 1) * va[c] + (k3 - 2 * k2 + k) * h * m._s[i][c] + (3 * k2 - 2 * k3) * vb[c] + (k3 - k2) * h * m._s[i + 1][c]);
      } else out.push(lerp(va[c], vb[c], planted && lin ? k : e));
    }
    const p = { i, k, t, n: a.n, face: [a.face, b.face, k] };
    /* 손을 얼굴 어디에 대는지("mouth", "eye", "brow", "cheek"). 캐릭터마다 머리 크기가 달라 각도 대신 자리로 적는다 */
    const w0 = EASE.io(k);
    for (const s of ['F', 'B']) { const A = a['reach' + s], B = b['reach' + s]; if (A || B) p['reach' + s] = [A || B, A && B ? 1 : A ? 1 - w0 : w0]; }
    if (a.blade !== undefined && b.blade !== undefined) p.blade = lerp(a.blade, b.blade, e); let j = 0;
    for (const [n, c] of CH) { p[n] = c ? out.slice(j, j + c) : out[j]; j += c || 1; }
    if (m.roll) p.roll = min(1, max(0, (((p.rot % 360) + p.lean * .5) - 30) / 25, 0)) * min(1, max(0, (345 - p.rot) / 30));
    return p;
  }

  /* 같은 동작을 캐릭터마다 다르게. 걷기는 charm/proportions.json의 walk_vary를 쓰고, 나머지는 빠르기만 바꾼다 */
  const TEMPO = { nari: 1, bawoo: 1.22, seokyeok: 1.04, mongto: .84, kettle: 1.08, songhwa: 1.15 };
  function vary(m, ch) {
    const w = ch.walk_vary, dur = m.dur * (TEMPO[ch.id] || 1);
    if (m.id !== 'a-walk' || !w) return { ...m, dur, _v: null, _s: null };
    const s = w.travel / m.travel, hipMean = .92;
    const keys = m.keys.map(k => {
      const f = v => [v[0] * s, v[1] * w.footLift / .15, v[2] * min(1.15, s * (.5 + w.footLift * 3))];
      const arm = v => [2 + (v[0] - 2) * w.armSwing / 26, v[1]];
      return { ...k, hip: [k.hip[0], min(.965, .925 - .06 * max(0, s - 1) + (k.hip[1] - hipMean) * w.bob / .07)], lean: w.lean + (k.lean - 4), armF: arm(k.armF), armB: arm(k.armB), footF: f(k.footF), footB: f(k.footB), sq: ch.id === 'bawoo' && /눌림/.test(k.n) ? .95 : k.sq };
    });
    return { ...m, keys, dur: w.dur, travel: w.travel, _v: null, _s: null };
  }

  /* ---------- 뼈대 풀기 ---------- */
  const up = a => [sin(a * D), cos(a * D)], down = a => [sin(a * D), -cos(a * D)];
  const add = (p, v, l) => [p[0] + v[0] * l, p[1] + v[1] * l];
  const SPOT = { mouth: [.62, .62], eye: [.42, .2], brow: [.74, -.42], cheek: [.78, .5] };
  function twoBone(S, H, l1, l2, sg) { /* 어깨에서 손까지. sg 1이면 팔꿈치가 뒤로(아래로) 빠진다 */
    let dx = H[0] - S[0], dy = H[1] - S[1], d = max(.02, hypot(dx, dy)); const k = d > l1 + l2 ? d / (l1 + l2) : 1; l1 *= k; l2 *= k;
    const q = Math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))), b = Math.atan2(dy, dx) - sg * q; return [S[0] + cos(b) * l1, S[1] + sin(b) * l1];
  }
  function solve(ch, p) {
    const T = ch.torso * p.sq, a1 = p.lean, a2 = a1 + p.chest, a3 = a2 + p.head;
    const hip = p.hip.slice(), mid = add(hip, up(a1), T * .5), neck = add(mid, up(a2), T * .5);
    const side = (o, a, d) => [o[0] + cos(a * D) * d, o[1] - sin(a * D) * d];
    const sh = add(neck, up(a2), -min(.2, T * .16)), sd = ch.shoulder * .3, hd = ch.hip * .2;
    const J = { hip, mid, neck, a1, a2, a3 };
    for (const s of ['F', 'B']) {
      const sg = s === 'F' ? -1 : 1, A = p['arm' + s], S = side(sh, a2, sg * sd), t1 = A[0] - a2, t2 = t1 + A[1];
      /* 머리가 큰 캐릭터는 팔을 들면 손이 얼굴에 묻힌다. 들수록 팔을 늘여 손을 머리 위로 뺀다 */
      const rise = max(0, min(1, (A[0] + A[1] * .35 - 128) / 26)) * (A[0] > 200 ? max(0, (235 - A[0]) / 35) : 1), need = (ch.headH * .98 + ch.hand * .6 + .2) / ch.arm, st = lerp(1, max(1, min(ch.headW > ch.arm * 3 ? 4 : 2.1, need)), p['reach' + s] ? 0 : rise);
      const E = add(S, down(t1), ch.arm * .48 * st), H = add(E, down(t2), ch.arm * .52 * st); J['rise' + s] = rise;
      J['sh' + s] = S; J['el' + s] = E; J['hand' + s] = H; J['fa' + s] = t2;
      const G = side(hip, a1, sg * hd), F = p['foot' + s], an = .09;
      let A2 = [F[0] - sin(F[2] * D) * an + sg * hd * .6, F[1] + cos(F[2] * D) * an];
      /* 들린 발은 뒤꿈치가 땅에 파묻히지 않게 */
      const L1 = .47, L2 = .46; let dx = A2[0] - G[0], dy = A2[1] - G[1], d = hypot(dx, dy); const mx = (L1 + L2) * .998;
      J['miss' + s] = max(0, d - mx);
      if (d > mx) { A2 = [G[0] + dx / d * mx, G[1] + dy / d * mx]; dx = A2[0] - G[0]; dy = A2[1] - G[1]; d = mx; }
      const c = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * max(d, .05)), q = Math.acos(max(-1, min(1, c))), b = Math.atan2(dy, dx);
      J['leg' + s] = G; J['kn' + s] = [G[0] + cos(b + q) * L1, G[1] + sin(b + q) * L1]; J['an' + s] = A2; J['ft' + s] = F[2];
    }
    const hc = add(neck, up(a3), ch.headH * .46 - (ch.sink || 0));
    for (const s of ['F', 'B']) {
      const rc = p['reach' + s], S = J['sh' + s]; let H = J['hand' + s];
      if (rc) { const [x, y] = SPOT[rc[0]], X = x * ch.headW / 2 + (s === 'B' ? .06 : 0), Y = -y * ch.headH / 2, T = [hc[0] + X * cos(a3 * D) + Y * sin(a3 * D), hc[1] - X * sin(a3 * D) + Y * cos(a3 * D) - ch.hand * .5]; H = [lerp(H[0], T[0], rc[1]), lerp(H[1], T[1], rc[1])]; }
      if (!p.rot && H[1] < ch.hand * .55) H = [H[0], ch.hand * .55];
      if (H !== J['hand' + s]) { const E = twoBone(S, H, ch.arm * .48, ch.arm * .52, 1), E0 = J['el' + s], w = rc ? rc[1] : 1; J['el' + s] = [lerp(E0[0], E[0], w), lerp(E0[1], E[1], w)]; J['hand' + s] = H; J['fa' + s] = Math.atan2(H[0] - J['el' + s][0], -(H[1] - J['el' + s][1])) / D; }
    }
    if (p.rot) {
      const r = -p.rot * D, R = v => { const x = v[0] - hip[0], y = v[1] - hip[1]; return [hip[0] + x * cos(r) - y * sin(r), hip[1] + x * sin(r) + y * cos(r)]; };
      for (const k in J) if (Array.isArray(J[k]) && k !== 'hip') J[k] = R(J[k]);
      for (const k of ['a1', 'a2', 'a3']) J[k] += p.rot;
      for (const k of ['faF', 'faB', 'ftF', 'ftB']) J[k] -= p.rot;
    }
    const hh = ch.headH, sink = ch.sink || 0;
    J.head = add(J.neck, up(J.a3), hh * .5 * .92 - sink);
    /* 몸이 땅에 파묻히지 않게 들어 올린다. 구르기는 거꾸로 땅에 붙인다 */
    const lying = abs(((J.a1 % 360) + 360) % 360 - 180) < 125, hr = Math.min(ch.headH, ch.headW) * .46;
    let lo = min(J.head[1] - hr, J.neck[1] - ch.shoulder * .22); if (lying) lo = min(lo, J.hip[1] - ch.hip * .42, J.mid[1] - ch.shoulder * .3);
    if (p.rot) lo = min(lo, J.anF[1] - .09, J.anB[1] - .09, J.knF[1] - .1);
    let dy = max(0, -lo); if (p.roll) dy = lerp(dy, -lo, p.roll); if (dy) for (const k in J) if (Array.isArray(J[k])) J[k][1] += dy;
    J.lift = dy; J.lying = lying;
    return J;
  }

  /* ---------- 표정 ---------- */
  const NUM = ['browIn', 'browOut', 'browSkew', 'lidU', 'lidL', 'pupil', 'mouthW', 'mouthOpen', 'mouthCurve', 'mouthSkew', 'tilt'];
  /* 움직임 자료가 부르는 이름 가운데 표정표에 없는 것 */
  const f0 = { browIn: 0, browOut: 0, browSkew: 0, lidU: 1, lidL: 0, pupil: 1, look: [0, 0], mouthW: .75, mouthOpen: 0, mouthCurve: .12, mouthSkew: 0, teeth: 0, tongue: 0, tilt: 0, fx: [], eyeShape: '', mouthShape: '' };
  const EXTRA = {
    open: { mouthOpen: .8, mouthCurve: .2, mouthW: .8 }, effort: { browIn: -.7, browOut: .2, lidU: .55, lidL: .5, mouthW: .9, mouthOpen: .35, mouthCurve: -.25, teeth: 1 },
    'look-back': { look: [-1, 0], browIn: .3, browOut: .2 }, shock: { browIn: .9, browOut: .9, lidU: 1.4, pupil: .5, mouthOpen: .9, mouthW: .5, mouthCurve: 0 },
    worried: { browIn: .7, browOut: -.3, mouthCurve: -.4, mouthW: .6 }, dizzy: { eyeShape: 'spiral', mouthOpen: .3, mouthCurve: -.2, mouthW: .7 }, closed: { lidU: 0, mouthCurve: .3 },
    relaxed: { lidU: .75, mouthCurve: .35 }, sneaky: { browIn: -.4, browOut: .2, lidU: .7, look: [.8, 0], mouthCurve: .4, mouthSkew: .5 },
    yawn: { lidU: 0, browIn: .5, mouthOpen: 1, mouthW: .75, mouthCurve: -.05, tongue: 1, fx: ['tear'] }, calm: { lidU: .5, mouthCurve: .25 },
    chew: { lidU: .8, mouthW: .4, mouthCurve: .3, mouthShape: 'wave' }, pain: { browIn: .6, browOut: -.4, eyeShape: 'squeeze', mouthOpen: .5, mouthCurve: -.5, teeth: 1 },
    cry: { browIn: .9, browOut: -.4, lidU: 0, lidL: .3, mouthOpen: .7, mouthW: .9, mouthCurve: -.7, fx: ['cry'] }
  };
  let FACES = {};
  const setFaces = list => { FACES = {}; list.forEach(f => (FACES[f.id] = f)); for (const k in EXTRA) if (!FACES[k]) FACES[k] = { ...f0, ...EXTRA[k], id: k }; };
  function face(a, b, k) {
    const A = FACES[a] || f0, B = FACES[b] || A; if (!b || a === b || k <= 0) return A; if (k >= 1) return B;
    const o = { ...(k < .5 ? A : B) }; for (const n of NUM) o[n] = lerp(A[n], B[n], k); o.look = [lerp(A.look[0], B.look[0], k), lerp(A.look[1], B.look[1], k)]; return o;
  }

  root.RigCore = { D, lerp, EASE, mix, prep, pose, vary, solve, face, setFaces, f0, add, up, down, get FACES() { return FACES; } };
  if (typeof module !== 'undefined') module.exports = root.RigCore;
})(typeof window !== 'undefined' ? window : globalThis);
