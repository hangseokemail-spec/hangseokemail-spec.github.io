/* 나리. 다리 길이 1, 머리 3등신(키 2.7, 머리카락 끝 2.76). nari({yaw, face, pose, only}) → SVG 조각 */
(function (root) {
  const T = root.Turn, { D, n, lerp, clamp, line, smooth, path, stroke, circ, ell, clip, turner, limb, bend, hull } = T, { sin, cos, sqrt, abs, max, min, PI } = Math;
  const C = { skin: '#F6CBA6', skinS: '#E3A681', hair: '#3E2C26', hairS: '#2A1C19', hairL: '#6A4C40', coat: '#F4B73F', coatS: '#D8932A', coatL: '#FFD070', teal: '#2F6368', tealS: '#214A50', tealL: '#47868A', red: '#E8573A', redS: '#BC3C27', redL: '#FF7D5C', sock: '#FFF3DF', sockS: '#DDCBB0', iris: '#2F7F7A', irisL: '#6CC4B0', pupil: '#18252A', lash: '#2B1C1A', white: '#FFFFFF', whiteS: '#DDE6E8', cheek: '#F28D78', mouth: '#7A2230', tongue: '#EE7D7A', teeth: '#FFFFFF', ink: '#34507E', line: '#8E5238' };
  const HC = [0, 2.235, 0];                                   /* 머리 가운데 */
  const faceR = y => { const v = (y - HC[1]) / (y > HC[1] ? .47 : .455); return .485 * Math.pow(max(0, 1 - Math.pow(abs(v), 2.35)), 1 / 2.15); };
  const hairR = y => { if (y > 2.2) { const v = (y - 2.2) / .555; return .565 * Math.pow(max(0, 1 - Math.pow(v, 2.2)), 1 / 2.1); } return .565 + .035 * sin(clamp((2.2 - y) / .42, 0, 1) * PI * .75); };
  /* 머리카락 아래 끝: 방위각마다 높이. 0이 얼굴 앞, 90이 왼쪽 귀(보는 쪽 오른쪽) */
  const LOW = [[-180, 1.80], [-158, 1.85], [-150, 1.775], [-131, 1.85], [-122, 1.79], [-106, 1.93], [-99, 2.16], [-88, 2.26], [-78, 2.2], [-67, 2.03], [-59, 2.36], [-45, 2.49], [-31, 2.325], [-22, 2.49], [-3, 2.345], [8, 2.51], [24, 2.355], [35, 2.50], [48, 2.35], [58, 2.40], [67, 2.05], [78, 2.2], [88, 2.26], [99, 2.16], [106, 1.93], [122, 1.785], [133, 1.85], [150, 1.775], [160, 1.85], [180, 1.80]];
  const low = az => { az = ((az + 540) % 360) - 180; let i = 0; while (i < LOW.length - 2 && az > LOW[i + 1][0]) i++; const [a, u] = LOW[i], [b, v] = LOW[i + 1], t = (az - a) / (b - a); return v < u ? lerp(u, v, Math.pow(t, 1.55)) : lerp(v, u, Math.pow(1 - t, 1.55)); };
  const bodyR = y => { const K = [[1.80, .13], [1.73, .19], [1.66, .275], [1.55, .315], [1.3, .335], [1.05, .39], [.82, .475], [.70, .53]]; if (y >= K[0][0]) return K[0][1]; for (let i = 0; i < K.length - 1; i++) if (y >= K[i + 1][0]) { const t = (K[i][0] - y) / (K[i][0] - K[i + 1][0]), s = t * t * (3 - 2 * t); return lerp(K[i][1], K[i + 1][1], lerp(t, s, .4)); } return .53; };
  const FACE = { browIn: 0, browOut: 0, browSkew: 0, lidU: 1, lidL: 0, pupil: 1, look: [0, 0], mouthW: 1, mouthOpen: 0, mouthCurve: .15, mouthSkew: 0, teeth: 0, tongue: 0, cheek: .55, shine: 0, fx: [] };

  function nari(o = {}) {
    const yaw = o.yaw || 0, f = { ...FACE, ...(o.face || {}) }, p = o.pose || {}, R = turner(yaw), cy = cos(yaw * D), sy = sin(yaw * D), front = cy > -.2, parts = [], put = (z, s) => parts.push([z, s]);
    const lean = p.lean || 0, up = p.up || 0, headTilt = o.tilt || p.tilt || 0;
    /* 머리 겉면의 점. x,y는 정면에서 본 얼굴 자리 */
    const on = (x, y, r = .56, lift = 0) => { const k = y < HC[1] ? faceR(max(1.80, y)) / .485 : 1, z = (sqrt(max(0, r * r - x * x)) - (r - .485)) * lerp(1, k, .9) + lift; return R([x, y, z]); };
    const az = (a, y, rr) => R([sin(a * D) * rr, y, cos(a * D) * rr]);

    /* ───── 다리와 신발 ───── */
    const leg = s => {
      const L = p['leg' + s] || {}, sg = s === 'L' ? 1 : -1, H = [sg * .155, .86, 0], A = L.foot ? [L.foot[0], L.foot[1] + .15, L.foot[2]] : [sg * .165, .15, 0], K = L.knee || [(H[0] + A[0]) / 2 + sg * .01, (H[1] + A[1]) / 2, (H[2] + A[2]) / 2 + .03], P = bend(H, K, A, 14).map(R);
      const pt = L.pitch || 0, turn = L.turn ?? sg * 12, d = [sin(turn * D) * cos(pt * D), sin(pt * D), cos(turn * D) * cos(pt * D)];
      const heel = R([A[0] - d[0] * .035, A[1] - .03, A[2] - d[2] * .035]), toe = R([A[0] + d[0] * .2, A[1] - .055 + d[1] * .2, A[2] + d[2] * .2]);
      const rr = P.map((_, i) => lerp(.135, .098, i / 14)), [a, b] = limb(P, rr), legD = smooth(a) + smooth(b).replace('M', 'L') + 'Z';
      let g = path(legD, C.teal); g += clip(legD, path(line([...P.map((q, i) => [q[0] + rr[i] * .25, q[1]]), ...P.slice().reverse().map(q => [q[0] + .3, q[1]])], true), C.tealS, 'opacity=".55"'));
      /* 양말: 왼쪽은 늘 흘러내려 주름이 진다 */
      const slump = s === 'L', i0 = slump ? 10.9 : 8.7, at = i => { const j = Math.floor(i), t = i - j, u = P[j], v = P[min(14, j + 1)]; return [lerp(u[0], v[0], t), lerp(u[1], v[1], t)]; }, S = [], SR = []; for (let i = i0; i <= 14.01; i += .2) { S.push(at(i)); SR.push((slump ? .137 : .112) + (slump ? .011 * sin((i - i0) * 5.2) : 0)); }
      const [c, e] = limb(S, SR), sockD = smooth(c) + smooth(e).replace('M', 'L') + 'Z'; g += path(sockD, C.sock); g += clip(sockD, path(line([...S.map(q => [q[0] + .04, q[1]]), ...S.slice().reverse().map(q => [q[0] + .3, q[1]])], true), C.sockS));
      /* 다리와 직각으로 두르는 줄 */
      const across = (i, w, sag, k0 = -1, k1 = 1) => { const q = at(i), a = at(max(0, i - .6)), c2 = at(min(14, i + .6)), l = Math.hypot(c2[0] - a[0], c2[1] - a[1]) || 1, ux = (c2[0] - a[0]) / l, uy = (c2[1] - a[1]) / l; return smooth([k0, (k0 + k1) / 2, k1].map(k => [q[0] - uy * w * k + ux * sag * (1 - k * k), q[1] + ux * w * k + uy * sag * (1 - k * k)])); };
      g += slump ? stroke(across(i0 + .75, .125, .03), C.sockS, .015) + stroke(across(i0 + 1.6, .125, .03), C.sockS, .015) + stroke(across(i0 + .12, .125, .02), C.red, .02) : stroke(across(i0 + .8, .105, .022), C.red, .022);
      const sh = at(12.9), shoe = hull(heel[0], heel[1], .118, toe[0], toe[1], .108).map(q => pt ? q : [q[0], max(q[1], heel[1] - .098)]), shoeD = line(shoe, true), cuff = limb([[sh[0], sh[1] + .025], [heel[0], heel[1] + .03]], [.128, .122]), cuffD = line([...cuff[0], ...cuff[1]], true), all = shoeD + cuffD;
      g += path(cuffD, C.red) + path(shoeD, C.red);
      const lo = heel[1] - .098;
      if (!pt) g += clip(shoeD, `<rect x="-3" y="${n(-(lo + .055))}" width="6" height=".2" fill="${C.redS}"/>`) ; else { const sx = toe[0] - heel[0], sy2 = toe[1] - heel[1], l = Math.hypot(sx, sy2) || 1, nx = sy2 / l, ny = -sx / l, k = ny < 0 ? 1 : -1; g += clip(shoeD, path(line([[heel[0] + nx * k * .075 - sx, heel[1] + ny * k * .075 - sy2], [toe[0] + nx * k * .065 + sx, toe[1] + ny * k * .065 + sy2], [toe[0] + nx * k * .3 + sx, toe[1] + ny * k * .3 + sy2], [heel[0] + nx * k * .3 - sx, heel[1] + ny * k * .3 - sy2]], true), C.redS)); }
      g += stroke(smooth([cuff[0][0], [(cuff[0][0][0] + cuff[1][1][0]) / 2 + (heel[0] - sh[0]) * .15, (cuff[0][0][1] + cuff[1][1][1]) / 2 + (heel[1] - sh[1]) * .2], cuff[1][1]]), C.redL, .026);
      if (cy > .3) { const l = [lerp(heel[0], toe[0], .45), lerp(heel[1], toe[1], .45) + .085]; g += stroke(line([[l[0] - .045 * cy, l[1]], [l[0] + .045 * cy, l[1] - .004]]), C.sock, .018) + stroke(line([[l[0] - .04 * cy + (toe[0] - heel[0]) * .14, l[1] - .036], [l[0] + .04 * cy + (toe[0] - heel[0]) * .14, l[1] - .04]]), C.sock, .018); }
      if (cy < -.3) g += stroke(line([[heel[0], heel[1] + .1], [heel[0], heel[1] - .02]]), C.redS, .016);
      return [R([sg * .16, 0, (A[2] + H[2]) / 2])[2] - .6, g];
    };
    if (!o.bust) { parts.push(leg('L'), leg('R')); }

    /* ───── 외투 ───── */
    const flat = sqrt(cy * cy + .72 * .72 * sy * sy), Bx = y => bodyR(y) * flat, Y = []; for (let y = 1.80; y >= .699; y -= .05) Y.push(y);
    const wind = p.wind || 0, sway = y => (wind + lean) * 0 + wind * Math.pow(max(0, (1.5 - y)), 1.6);
    const hemF = [], hemB = []; for (let i = 0; i <= 24; i++) { const a = i / 24 * PI, x = cos(a) * Bx(.7), z = sin(a); hemF.push([x + sway(.7), .7 - z * .058 + .012 * sin(i * .95 + yaw * .05)]); hemB.push([x + sway(.7), .7 + z * .045]); }
    const bodyP = [...Y.map(y => [-Bx(y) + sway(y), y]), ...hemF.slice().reverse(), ...Y.slice().reverse().map(y => [Bx(y) + sway(y), y])], bodyD = line(bodyP, true);
    let b = '';
    if (!o.bust) b += path(line([...hemF, ...hemB.slice().reverse()], true), C.coatS) + path(line(hemB.concat(hemF.slice().reverse()), true), '#A96A1C');
    b += path(bodyD, C.coat);
    let bi = path(line([...Y.map(y => [Bx(y) * .48 + sway(y), y]), [1, .5], [1, 1.9]], true), C.coatS, 'opacity=".75"');
    bi += path(line([...Y.map(y => [-Bx(y) * .97 + sway(y), y]), ...Y.slice().reverse().map(y => [-Bx(y) * .86 + sway(y), y])], true), C.coatL, 'opacity=".85"');
    const surf = (a, y, k = 1) => { const q = R([sin(a * D) * bodyR(y) * k, y, cos(a * D) * bodyR(y) * .72 * k]); return [q[0] + sway(y), q[1], q[2]]; };
    const vis = P => P.filter(q => q[2] > -.005);
    for (const a of [-62, -20, 28, 70, 118, 160, 205, 250]) { const P = vis([.98, .9, .8, .70].map(y => surf(a + (y - .7) * 14, y))); if (P.length > 2) bi += stroke(smooth(P), C.coatS, .02); }
    { const P = []; for (let a = -180; a <= 180; a += 8) { const q = surf(a, .765, 1.0); if (q[2] >= 0) P.push([q[0], q[1] - q[2] * .11]); } P.sort((u, v) => u[0] - v[0]); if (P.length > 2) bi += stroke(smooth(P), C.coatL, .018, 'stroke-dasharray=".045 .035"'); }
    /* 앞주머니와 단추 */
    { const q = [[-13, 1.03], [-52, 1.01], [-50, .84], [-15, .86]].map(v => surf(v[0], v[1])); if (surf(-32, .93)[2] > .1) bi += path(line(q, true), C.coatS, 'opacity=".55"') + stroke(line([q[0], q[1]]), C.coatL, .028); }
    for (const y of [1.46, 1.24]) { const q = surf(13, y), w = clamp(surf(20, y)[0] - surf(6, y)[0], 0, 1); if (q[2] > .06) bi += ell(q[0], y, .04 * clamp(w / .085, .35, 1), .04, C.sock) + ell(q[0], y - .004, .017 * clamp(w / .085, .35, 1), .017, C.sockS); }
    b += clip(bodyD, bi);
    /* 지도통 끈: 왼쪽 어깨에서 오른쪽 골반으로 감긴다 */
    { const F = [], B = []; for (let i = 0; i <= 20; i++) { const t = i / 20; F.push(surf(lerp(38, -146, t), lerp(1.715, .78, Math.pow(t, .95)), 1.0)); } const vF = vis(F); if (vF.length > 2) b += clip(bodyD, stroke(smooth(vF), C.tealS, .092) + stroke(smooth(vF.map(q => [q[0], q[1] + .008])), C.teal, .072)); const k = F[5]; if (k[2] > .05 && cy > .2) b += clip(bodyD, `<rect x="${n(k[0] - .05)}" y="${n(-k[1] - .055)}" width=".1" height=".11" rx=".02" fill="none" stroke="#F1D9A0" stroke-width=".022" transform="rotate(${n(42)} ${n(k[0])} ${n(-k[1])})"/>`); }
    if (p.lean) b = `<g transform="rotate(${p.lean} 0 -.85)">${b}</g>`;
    put(0, b);

    /* ───── 등에 멘 지도통 ───── */
    { const a = R([.68, 2.25, -.40]), z = R([-.46, .66, -.40]), dx = a[0] - z[0], dy = a[1] - z[1], l = Math.hypot(dx, dy), ux = dx / l, uy = dy / l, r = .122, dep = (R([.68, 2.25, 0])[2] - R([-.46, .66, 0])[2]);
      const body = line([[z[0] - uy * r, z[1] + ux * r], [a[0] - uy * r, a[1] + ux * r], [a[0] + uy * r, a[1] - ux * r], [z[0] + uy * r, z[1] - ux * r]], true);
      const rot = -Math.atan2(dy, dx) / D, end = clamp(abs(dep) / 1.6, .06, 1) * r;
      const cap = (c, s, w) => { const q = [c[0] - ux * w * s, c[1] - uy * w * s], u = [c[0], c[1]]; return path(line([[q[0] - uy * r * 1.13, q[1] + ux * r * 1.13], [u[0] - uy * r * 1.13, u[1] + ux * r * 1.13], [u[0] + uy * r * 1.13, u[1] - ux * r * 1.13], [q[0] + uy * r * 1.13, q[1] - ux * r * 1.13]], true), C.red) + path(line([[q[0], q[1]], [u[0], u[1]], [u[0] + uy * r * 1.13, u[1] - ux * r * 1.13], [q[0] + uy * r * 1.13, q[1] - ux * r * 1.13]], true), C.redS, 'opacity=".6"') + ell(u[0], u[1], max(.035, end * 1.1), r * 1.13, s > 0 ? C.redL : C.redS, -rot) + (s < 0 ? '' : ell(u[0], u[1], max(.012, end * .5), r * .5, C.red, -rot)); };
      let g = path(body, C.teal) + clip(body, stroke(line([[z[0] + uy * r * .62, z[1] - ux * r * .62], [a[0] + uy * r * .62, a[1] - ux * r * .62]]), C.tealS, r * .8) + stroke(line([[z[0] - uy * r * .55, z[1] + ux * r * .55], [a[0] - uy * r * .55, a[1] + ux * r * .55]]), C.tealL, .03));
      for (const t of [.3, .68]) { const m = [lerp(z[0], a[0], t), lerp(z[1], a[1], t)]; g += stroke(line([[m[0] - uy * r, m[1] + ux * r], [m[0] + uy * r, m[1] - ux * r]]), '#F1D9A0', .035); }
      g += cap(z, -1, .1) + cap(a, 1, .13);
      if (p.lean) g = `<g transform="rotate(${p.lean} 0 -.85)">${g}</g>`;
      if (!o.noTube) put(cy < -.05 ? 1.6 : R([0, 0, -.34])[2] - .25, g); }

    /* ───── 팔 ───── */
    const arm = s => {
      const sg = s === 'L' ? 1 : -1, A = p['arm' + s] || {}, S = [sg * .245, 1.615, 0], out = (A.out ?? 17) * D, fw = (A.fwd ?? 4) * D, E = A.elbow || [S[0] + sg * sin(out) * .36, S[1] - cos(out) * cos(fw) * .36, S[2] + cos(out) * sin(fw) * .36], H = A.hand || [E[0] + sg * sin(out * .55) * .33, E[1] - cos(out * .55) * .33, E[2] + .05];
      const P = bend(S, E, H, 14).map(R), r = P.map((_, i) => lerp(.118, .105, i / 14)), [a, c] = limb(P, r), d = smooth(a) + smooth(c).replace('M', 'L') + 'Z', h = P[14], v = [h[0] - P[12][0], h[1] - P[12][1]], vl = Math.hypot(...v) || 1, ux = v[0] / vl, uy = v[1] / vl;
      let g = '';
      const hx = h[0] + ux * .085, hy = h[1] + uy * .085, kind = A.shape || 'rest', rot = Math.atan2(uy, ux) / D, side = (A.thumb ?? (abs(sy) > .5 ? 1 : -sg * (cy >= 0 ? 1 : -1)));
      g += hand(kind, hx, hy, rot, side);
      g += circ(P[0][0], P[0][1], .118, C.coat) + path(d, C.coat);
      const mid = P.map((q, i) => [lerp(a[i][0], c[14 - i][0], c[14 - i][0] > a[i][0] ? .62 : .38), lerp(a[i][1], c[14 - i][1], .62)]), right = c[7][0] > a[7][0] ? c.slice() : a.slice().reverse();
      g += clip(d, path(line([...mid, ...right], true), C.coatS, 'opacity=".6"') + stroke(smooth([[P[7][0] - .05, P[7][1] + .03], [P[7][0] + .02, P[7][1]], [P[7][0] + .07, P[7][1] + .025]]), C.coatS, .016));
      const cu = limb([P[12], P[14]].map(q => [q[0], q[1]]), [.118, .122]), cuD = line([...cu[0], ...cu[1]], true); g += path(cuD, C.coatL) + clip(cuD, stroke(line([cu[0][1], cu[1][0]]), C.coatS, .03));
      if (s === 'R' && !A.noInk) for (const [t, w, q] of [[11.1, -.045, .021], [10.2, .03, .015], [11.5, .04, .012]]) { const i = Math.floor(t), m = [lerp(P[i][0], P[i + 1][0], t - i), lerp(P[i][1], P[i + 1][1], t - i)]; g += circ(m[0] - uy * w, m[1] + ux * w, q, C.ink); }
      if (cy > -.1 || true) g = `<g>${stroke(d, C.coatS, .02)}${g}</g>`;
      if (p.lean) g = `<g transform="rotate(${p.lean} 0 -.85)">${g}</g>`;
      return [A.z ?? (R([sg * .3, 0, 0])[2] + (P[14][2] > .25 ? .3 : 0) + (abs(sy) < .2 ? .12 * (cy > 0 ? 1 : 1) : 0)), g];
    };
    parts.push(arm('L'), arm('R'));

    if (o.map) { const q = [[-.40, 1.38], [.40, 1.38], [.42, .92], [-.38, .90]].map(v => R([v[0], v[1], .42])), d = line(q, true), m = (u, v) => { const a = [lerp(q[0][0], q[1][0], u), lerp(q[0][1], q[1][1], u)], b2 = [lerp(q[3][0], q[2][0], u), lerp(q[3][1], q[2][1], u)]; return [lerp(a[0], b2[0], v), lerp(a[1], b2[1], v)]; };
      let i = path(line([m(.33, 0), m(.66, 0), m(.66, 1), m(.33, 1)], true), '#EFD9A8') + stroke(smooth([m(.08, .8), m(.2, .45), m(.36, .62), m(.5, .3), m(.68, .5)]), C.teal, .022, 'stroke-dasharray=".045 .04"') + path(smooth([m(.62, .12), m(.8, .06), m(.94, .2), m(.88, .42), m(.7, .36)], true), '#A9CDBD'); const x = m(.76, .62); i += stroke(line([[x[0] - .035, x[1] - .035], [x[0] + .035, x[1] + .035]]), C.red, .026) + stroke(line([[x[0] - .035, x[1] + .035], [x[0] + .035, x[1] - .035]]), C.red, .026); for (const [a, b2] of [[.14, .22], [.24, .16]]) { const t = m(a, b2); i += path(line([[t[0] - .045, t[1] - .04], [t[0], t[1] + .04], [t[0] + .045, t[1] - .04]], true), C.coatS); }
      put(2.5, path(d, '#FBEBC3') + clip(d, i)); }

    /* ───── 머리 ───── */
    const hd = head(); let g = hd;
    const t = []; if (p.lean) t.push(`rotate(${p.lean} 0 -.85)`); if (headTilt) t.push(`rotate(${headTilt} 0 -1.8)`);
    put(1.0, t.length ? `<g transform="${t.join(' ')}">${g}</g>` : g);

    function head() {
      let g = '';
      /* 뒤쪽 머리 */
      const yy = []; for (let i = 0; i <= 26; i++) yy.push(2.2 + .555 * cos(i / 26 * PI / 2)); for (let y = 2.17; y >= 1.86; y -= .03) yy.push(y);
      const bottom = far => { const P = []; for (let i = 0; i <= 90; i++) { const u = -90 + i * 2, a = far ? yaw * -1 + 180 - u : -yaw + u; const y = low(a); P.push([sin(u * D) * hairR(y), y]); } return P; };
      const farB = bottom(true), backD = line([[-hairR(2.3), 2.3], ...yy.map(y => [-hairR(y), y]).filter(q => q[1] > 2.3).reverse(), ...yy.map(y => [hairR(y), y]).filter(q => q[1] > 2.3), [hairR(2.3), 2.3], ...farB.slice().reverse()], true);
      const strand = (P, w) => { const Q = bend(...P.map(R), 14), rr = Q.map((_, i) => w * Math.pow(1 - i / 14, .75) + .004), [a, b] = limb(Q, rr); return path(smooth(a) + smooth(b).replace('M', 'L') + 'Z', C.hair); };
      g += strand([[.05, 2.68, -.02], [-.12, 2.93, .0], [.15, 2.99, .16]], .068) + strand([[-.05, 2.68, -.05], [-.17, 2.80, -.06], [-.20, 2.87, .06]], .04);
      if (front || abs(sy) > .2) g += path(backD, C.hairS);
      /* 목과 목도리 */
      const nk = R([0, 0, .0]); if (cy > -.75) g += path(line([[-.105, 1.9], [.105, 1.9], [.12, 1.68], [-.12, 1.68]], true), C.skinS);
      { const w = .225 * sqrt(cy * cy + .8 * sy * sy) + .0, d = smooth([[-w, 1.775], [0, 1.80], [w, 1.775], [w * .98, 1.70], [w * .5, 1.655], [0, 1.64], [-w * .5, 1.655], [-w * .98, 1.70]], true); let s = path(d, C.red) + clip(d, path(line([[w * .35, 1.9], [1, 1.9], [1, 1.5], [w * .5, 1.5]], true), C.redS) + stroke(smooth([[-w, 1.735], [0, 1.70], [w, 1.735]]), C.redL, .02)); const k = R([-.045, 1.655, .21]); if (cy > -.05) s += path(smooth([[k[0], k[1] + .03], [k[0] - .115 * max(.45, cy), k[1] - .09], [k[0] - .045, k[1] - .15], [k[0] + .015, k[1] - .02]], true), C.red) + path(smooth([[k[0], k[1] + .02], [k[0] + .075, k[1] - .1], [k[0] + .015, k[1] - .13], [k[0] - .02, k[1] - .01]], true), C.redS) + ell(k[0], k[1], .042, .036, C.redL); g += s; }
      /* 얼굴 */
      if (cy > -.75) {
        const P = []; for (let y = 2.70; y >= 1.782; y -= .02) P.push([-faceR(y), y]); for (let y = 1.784; y <= 2.70; y += .02) P.push([faceR(y), y]);
        const chin = R([0, 1.80, .06]), faceD = line(P.map(q => { const k = clamp((2.0 - q[1]) / .22, 0, 1); return [q[0] * (1 - .16 * k * k) + sy * .055 * k, q[1]]; }), true);
        const nose = R([0, 2.035, .492]); if (sy > .55) g += path(smooth([[nose[0] - .12, 2.15], [nose[0] - .03, 2.10], [nose[0] + .012, 2.062], [nose[0] + .012, 2.03], [nose[0] - .025, 2.0], [nose[0] - .12, 1.96]], true), C.skin);
        /* 귀 */
        for (const sg of [-1, 1]) { const e = R([sg * .485, 2.1, -.03]); if (e[2] > -.12) { const w = lerp(.055, .078, clamp(e[2] / .45, 0, 1)); (sg * cy > 0 || 1) && (g += `<g data-ear="1">` + ell(e[0], 2.1, w, .098, C.skin, e[0] > 0 ? -8 : 8) + `</g>`); } }
        g += path(faceD, C.skin);
        let i = ''; const fringe = bottom(false); i += path(line([[-1, 3], ...fringe.map(q => [q[0] + .018, q[1] - .052]), [1, 3]], true), C.skinS, 'opacity=".75"');
        i += path(line([[.62, 2.9], ...[2.5, 2.3, 2.1, 1.95, 1.86, 1.78].map(y => [faceR(max(1.79, y)) * .8 + sy * .02, y]), [.7, 1.7]], true), C.skinS, 'opacity=".28"');
        if (cy > -.3) i += features(); g += clip(faceD, i);
        if (sy > .55) g += '';
        for (const sg of [-1, 1]) { const e = R([sg * .485, 2.1, -.03]); if (e[2] > .12) { const w = lerp(.05, .078, clamp(e[2] / .45, 0, 1)); g += ell(e[0], 2.1, w, .098, C.skin, -6) + stroke(smooth([[e[0] + w * .5, 2.14], [e[0] - w * .15, 2.155], [e[0] - w * .4, 2.1], [e[0] + w * .1, 2.06]]), C.skinS, .02); } }
      }
      /* 앞쪽 머리 */
      const fr = bottom(false), crown = [...yy.filter(y => y > fr[0][1]).reverse().map(y => [-hairR(y), y]), ...yy.filter(y => y > fr[90][1]).map(y => [hairR(y), y])], hD = line([...crown, ...fr.slice().reverse()], true);
      g += path(hD, C.hair);
      let i = path(line([[hairR(2.7) * .55, 2.8], ...[2.6, 2.45, 2.3, 2.1, 1.9, 1.75].map(y => [hairR(y) * .72, y]), [1, 1.7], [1, 2.8]], true), C.hairS, 'opacity=".7"');
      /* 가닥: 끝마다 뿌리에서 흘러내린다 */
      for (const [a, y, y2] of [[-45, 2.49, 2.60], [-22, 2.49, 2.62], [8, 2.51, 2.63], [35, 2.50, 2.60], [-131, 1.86, 2.08], [-158, 1.86, 2.12], [133, 1.86, 2.08], [160, 1.86, 2.12], [180, 1.9, 2.2], [-106, 1.95, 2.2], [106, 1.95, 2.2]]) { const P = [0, .33, .66, 1].map(t => { const yq = lerp(y, y2, t); return az(a + t * (a > 0 ? -5 : 5), yq, hairR(yq)); }); if (P[0][2] > .06) i += stroke(smooth(P), C.hairS, .017); }
      { const U = [], V = [], X = u => sin(u * D) * hairR(2.55); for (let u = -66; u <= 6; u += 4) { const t = (u + 66) / 72, w = .036 * Math.pow(sin(t * PI), .7), m = 2.52 + .085 * sin((u + 66) / 132 * PI); U.push([X(u), m + w]); V.push([X(u), m - w * .55]); } i += path(smooth(U) + smooth(V.reverse()).replace('M', 'L') + 'Z', C.hairL); for (const [u, l] of [[-44, .05], [-24, .06], [-8, .045]]) i += path(line([[X(u) - .014, 2.50], [X(u) + .012, 2.50 + l * 2.2], [X(u) + .026, 2.50]].map(q => [q[0], q[1]]), true), C.hair); }
      g += clip(hD, i);
      return g + over();
    }
    /* 눈썹과 만화 기호는 앞머리 위 */
    function over() {
      let g = ''; if (cy < -.2) return g;
      for (const sg of [-1, 1]) { const x0 = sg * .125, x1 = sg * .30, e = f.browSkew * (sg < 0 ? 1 : -1) * .5, yi = 2.345 + (f.browIn + e * .6) * .075, yo = 2.342 + (f.browOut + e) * .075, m = 2.372 + ((f.browIn + f.browOut) / 2 + e) * .078, A = [[x0, yi], [lerp(x0, x1, .5), m], [x1, yo]].map(q => on(q[0], q[1])); if (on(sg * .2, 2.38)[2] < .06) continue; const Q = bend(A[0], A[1], A[2], 10), rr = Q.map((_, i) => lerp(.024, .009, i / 10)), [a, b] = limb(Q, rr), bd = smooth(a) + smooth(b).replace('M', 'L') + 'Z'; g += (f.browIn > .9 ? stroke(bd, C.skin, .03) : '') + path(bd, C.hairS); }
      for (const k of f.fx) {
        if (k === 'sweat') { const q = on(.38, 2.5, .6); g += path(`M${n(q[0])} ${n(-q[1] - .11)}C${n(q[0] + .025)} ${n(-q[1] - .04)} ${n(q[0] + .06)} ${n(-q[1])} ${n(q[0] + .055)} ${n(-q[1] + .035)}A.055 .055 0 0 1 ${n(q[0] - .055)} ${n(-q[1] + .035)}C${n(q[0] - .06)} ${n(-q[1])} ${n(q[0] - .025)} ${n(-q[1] - .04)} ${n(q[0])} ${n(-q[1] - .11)}Z`, '#74C6E8') + stroke(line([[q[0] - .025, q[1] - .015], [q[0] - .02, q[1] - .04]]), '#fff', .017); }
        if (k === 'anger') { const q = [.40, 2.62]; for (let i = 0; i < 4; i++) g += `<g transform="translate(${q[0]} ${-q[1]}) rotate(${i * 90 + 12})">${stroke('M.022 -.085Q.026 -.026 .085 -.022', C.red, .028)}</g>`; }
        if (k === 'spark') for (const [x, y, r] of [[-.66, 2.62, .085], [.68, 2.45, .065], [.60, 2.72, .045]]) g += path(`M${x} ${-y - r}Q${x + r * .16} ${-y - r * .16} ${x + r} ${-y}Q${x + r * .16} ${-y + r * .16} ${x} ${-y + r}Q${x - r * .16} ${-y + r * .16} ${x - r} ${-y}Q${x - r * .16} ${-y - r * .16} ${x} ${-y - r}Z`, C.coatL);
        if (k === 'shock') for (const [a, r1, r2] of [[-52, .70, .84], [-36, .72, .90], [36, .72, .90], [52, .70, .84]]) g += stroke(line([[sin(a * D) * r1, 2.2 + cos(a * D) * r1], [sin(a * D) * r2, 2.2 + cos(a * D) * r2]]), C.red, .03);
      }
      return g;
    }
    function features() {
      let g = '';
      /* 볼 */
      if (f.flush) for (const sg of [-1, 1]) { const q = on(sg * .30, 2.0); if (q[2] > .05) { const w = abs(on(sg * .30 + .08, 2)[0] - on(sg * .30 - .08, 2)[0]) / 2; g += ell(q[0], 1.995, max(.03, w), .052, C.cheek, 0, `opacity="${n(f.cheek)}"`); if (f.cheek > .8) for (const d of [-.45, 0, .45]) g += stroke(line([[q[0] + d * w - .012, 1.975], [q[0] + d * w + .012, 2.015]]), '#D9604F', .012); } }
      /* 코 */
      { const q = on(0, 2.035, .54, .01); if (sy < .55) g += stroke(smooth([[q[0] - .024 + sy * .03, 2.043], [q[0] + .004 + sy * .03, 2.026], [q[0] + .03 + sy * .02, 2.044]]), C.line, .016, 'opacity=".8"'); }
      /* 눈 */
      for (const sg of [-1, 1]) {
        const cx = sg * .205, cyE = 2.165, rx = .088, ry = .118, q = on(cx, cyE); if (q[2] < .05) continue;
        const pr = (x, y) => { const v = on(cx + x, cyE + y); return [v[0], v[1]]; }, U = clamp(f.lidU, 0, 1.25), low2 = f.lidL;
        const top = x => { const e = sqrt(max(0, 1 - (x / rx) * (x / rx))); return lerp(-.35, 1, min(1, U)) * ry * e * (U > 1 ? 1 + (U - 1) * .7 : 1); }, sl = (f.slant || 0) * sg;
        if (U < .12) { /* 감은 눈 */ const c = f.closed === 'up' ? 1 : -1, P = []; for (let i = -8; i <= 8; i++) { const x = i / 8 * .098; P.push(pr(x, -.02 + c * .055 * (1 - (i / 8) ** 2) - c * .02)); } const rr = P.map((_, i) => .011 + .012 * sin(i / 16 * PI)), [a, b] = limb(P, rr); g += path(smooth(a) + smooth(b).replace('M', 'L') + 'Z', C.lash); if (c < 0) g += stroke(line([pr(sg * .092, -.005), pr(sg * .125, .012)]), C.lash, .02); if (f.tear) g += drop(sg, pr); continue; }
        const up = [], dn = []; for (let i = -14; i <= 14; i++) { const x = i / 14 * rx; up.push([x, top(x) + sl * x * .55]); dn.push([x, -ry * .97 * sqrt(max(0, 1 - (x / rx) ** 2)) * (1 - low2 * .62)]); } for (let i = 0; i < up.length; i++) if (up[i][1] < dn[i][1] + .004) up[i][1] = dn[i][1] + .004;
        const eyeD = line([...up.map(v => pr(...v)), ...dn.slice().reverse().map(v => pr(...v))], true); g += path(eyeD, C.white);
        const lx = f.look[0] * .028, ly = f.look[1] * .03, el = (x, y, a, b, k = 24) => line(Array.from({ length: k }, (_, i) => pr(x + cos(i / k * 2 * PI) * a, y + sin(i / k * 2 * PI) * b)), true), pk = f.pupil;
        let i = path(line([...up.map(v => pr(v[0], v[1] + .02)), ...up.slice().reverse().map(v => pr(v[0], v[1] - .028))], true), C.whiteS);
        i += path(el(lx, ly - .004, .069 * lerp(1, pk, .7), .096 * lerp(1, pk, .7)), C.iris) + path(el(lx, ly - .045, .05 * pk, .042 * pk), C.irisL, 'opacity=".85"') + path(el(lx, ly + .006, .04 * pk, .058 * pk), C.pupil);
        if (!f.shine) i += path(el(lx - .018, ly + .036, .018, .017), C.irisL); else i += path(el(lx - .026, ly + .042, .024, .029), '#fff') + path(el(lx + .026, ly - .046, .012, .014), '#fff', 'opacity=".9"');
        g += clip(eyeD, i);
        /* 속눈썹 줄: 바깥으로 갈수록 굵다 */
        const LP = up.slice(2, 27).map(v => pr(v[0] * 1.06, v[1] + .006)), rr = LP.map((_, k) => { const t = k / 24, o2 = sg > 0 ? t : 1 - t; return lerp(.009, .021, o2) * (.35 + .65 * sin(clamp(t, .04, .96) * PI)); }), [a, b] = limb(LP, rr); g += path(smooth(a) + smooth(b).replace('M', 'L') + 'Z', C.lash);
        if (U > .35) g += path(smooth([pr(sg * .066, .066 * min(1, U) + sl * sg * .037), pr(sg * .118, .07 * min(1, U) + sl * sg * .055), pr(sg * .09, .012 * U + sl * sg * .047)], true), C.lash);
        if (low2 > .15) g += stroke(smooth(dn.filter((_, k) => k > 3 && k < 25).map(v => pr(v[0], v[1] - .004))), C.line, .012);
        if (f.tear) g += drop(sg, pr);
      }
      function drop(sg, pr) { const a = pr(sg * .055, -.09), big = f.tear > 1; let s = ''; if (big) s += path(line([pr(sg * .02, -.08), pr(sg * .085, -.07), pr(sg * .10, -.36), pr(sg * .02, -.36)], true), '#8FD4F0', 'opacity=".95"') + stroke(line([pr(sg * .045, -.1), pr(sg * .05, -.34)]), '#fff', .013, 'opacity=".8"'); else s += path(`M${n(a[0])} ${n(-a[1] - .02)}C${n(a[0] + .02)} ${n(-a[1] + .03)} ${n(a[0] + .042)} ${n(-a[1] + .05)} ${n(a[0] + .04)} ${n(-a[1] + .078)}A.04 .04 0 0 1 ${n(a[0] - .04)} ${n(-a[1] + .078)}C${n(a[0] - .042)} ${n(-a[1] + .05)} ${n(a[0] - .02)} ${n(-a[1] + .03)} ${n(a[0])} ${n(-a[1] - .02)}Z`, '#8FD4F0') + circ(a[0] - .013, a[1] - .078, .011, '#fff'); return s; }
      /* 입 */
      { const w = .105 * f.mouthW, y0 = 1.915 + (f.mouthY || 0), cu = f.mouthCurve, op = f.mouthOpen, sk = f.mouthSkew, pr = (x, y) => { const v = on(x, 1.93, .53, .012 - .13 * sy * sy); return [v[0], y, v[2]]; };
        const tp = [], bt = []; for (let i = -12; i <= 12; i++) { const t = i / 12, x = t * w + sk * .02; const wv = f.wavy ? sin(t * PI * 3) * .014 : 0; tp.push([x, y0 + cu * .055 * (t * t) - cu * .018 + sk * t * .03 + wv]); bt.push([x, y0 + cu * .055 * t * t - cu * .018 + sk * t * .03 - op * .155 * Math.pow(max(0, 1 - Math.pow(abs(t), f.mouthSq || 2.2)), .62)]); }
        const A = tp.map(v => pr(...v)), B = bt.map(v => pr(...v)); if (sy > .85) { const e = faceR(1.925) * .93 + sy * .03; return g + stroke(smooth([[e + .03, y0 + .004], [e - .04, y0 - .012 * (cu >= 0 ? 1 : -1)], [e - .10, y0 + .014 * cu]]), C.lash, .017); } if (A[12][2] < .02) return g;
        if (op < .06) { const rr = A.map((_, i) => .0085 + .004 * sin(i / 24 * PI)), [a, b] = limb(A, rr); g += path(smooth(a) + smooth(b).replace('M', 'L') + 'Z', C.lash); if (cu > .5) for (const k of [0, 24]) { g += stroke(line([[A[k][0] - .008, A[k][1] + .014], [A[k][0] + .008, A[k][1] - .012]]), C.lash, .012); } }
        else { const d = line([...A, ...B.slice().reverse()], true); let i = path(d, C.mouth); const lowY = min(...bt.map(v => v[1])); if (f.tongue) { const q = pr(sk * .02, lowY + .012); const ww = abs(pr(w * .62, y0)[0] - pr(-w * .62, y0)[0]) / 2; i += ell(q[0], lowY + .006, ww, op * .062 + .012, C.tongue); } if (f.teeth) { i += path(line([...A.map(v => [v[0], v[1] + .02]), ...tp.slice().reverse().map(v => { const q = pr(v[0], v[1] - .028 * min(1, op * 1.6)); return q; })], true), C.teeth); if (f.teeth > 1) i += path(line([...B.map(v => [v[0], v[1] - .02]), ...bt.slice().reverse().map(v => pr(v[0], v[1] + .026))], true), C.teeth) + stroke(smooth(tp.map((v, k) => pr(v[0], (v[1] + bt[k][1]) / 2))), C.mouth, .012); } g += `<g>${clip(d, i)}${stroke(d, C.lash, .014)}</g>`; } }
      return g;
    }
    parts.sort((a, b) => a[0] - b[0]);
    const all = parts.map(q => q[1]).join(''); return o.lift ? `<g transform="translate(0 ${-o.lift})">${all}</g>` : all;
  }
  /* 손. 손목에서 뻗는 쪽이 +x. side는 엄지가 붙는 쪽(위 +1, 아래 -1) */
  function hand(kind, x, y, rot, side, big) {
    const S = C.skin, L = C.skinS; let g = '';
    const fin = (a, l, w, ox = 0, oy = 0) => `<g transform="translate(${ox} ${-oy}) rotate(${-a})"><rect x="0" y="${-w / 2}" width="${l}" height="${w}" rx="${w / 2}" fill="${S}" stroke="${L}" stroke-width=".008"/></g>`;
    if (kind === 'rest') g = ell(.0, 0, .085, .078, S) + ell(.0, .062, .046, .03, S, 25) + stroke(smooth([[.028, -.05], [.05, -.02], [.052, .015]]), L, .012);
    if (kind === 'open') g = fin(-38, .11, .042, .03, -.03) + fin(-13, .135, .044, .045, -.018) + fin(10, .14, .044, .045, .012) + fin(33, .12, .042, .03, .036) + fin(88, .105, .044, -.03, .035) + ell(0, 0, .082, .078, S);
    if (kind === 'point') g = fin(0, .17, .046, .02, .03) + fin(75, .07, .044, -.02, .03) + ell(0, 0, .08, .074, S) + stroke(smooth([[.045, .0], [.072, -.012], [.06, -.045]]), L, .012) + stroke(line([[.028, -.012], [.055, -.016]]), L, .01);
    if (kind === 'fist') g = ell(.01, 0, .09, .082, S) + ell(.03, .045, .055, .03, S, -22) + stroke(smooth([[-.005, .032], [.045, .022], [.078, .034]]), L, .012) + [-.012, -.038].map(v => stroke(line([[.05, v], [.088, v]]), L, .01)).join('');
    if (kind === 'grip') g = ell(.0, 0, .088, .08, S) + [.04, .012, -.016, -.044].map(v => `<rect x="-.01" y="${-v - .016}" width=".1" height=".03" rx=".015" fill="${S}" stroke="${L}" stroke-width=".008"/>`).join('') + ell(-.02, .07, .045, .028, S, 20);
    return `<g transform="translate(${n(x)} ${n(-y)}) rotate(${n(-rot)}) scale(${big || 1} ${(big || 1) * side})">${g}</g>`;
  }
  root.Nari = { draw: nari, hand, C, FACE, H: 2.7 };
})(typeof window !== 'undefined' ? window : globalThis);
