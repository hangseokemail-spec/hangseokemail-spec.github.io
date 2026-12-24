/* 견본 캐릭터 여섯을 그린다. rig.js가 푼 뼈대를 받아 캔버스 2D에 칠한다. 단위는 다리 길이 = 1, 그릴 때는 y가 아래로 +. */
(function (root) {
  'use strict';
  const R = root.RigCore || require('./rig.js');
  const { D, lerp, mix } = R, { sin, cos, min, max, abs, PI, hypot } = Math, TAU = PI * 2;
  const V = v => [v[0], -v[1]];
  const clamp = (x, a, b) => min(b, max(a, x));

  /* ---------- 도구 ---------- */
  function limb(g, a, b, c, w, col, w2) {
    g.lineCap = g.lineJoin = 'round'; g.strokeStyle = col; g.lineWidth = w;
    const p = [lerp(a[0], b[0], .72), lerp(a[1], b[1], .72)], q = [lerp(b[0], c[0], .28), lerp(b[1], c[1], .28)];
    g.beginPath(); g.moveTo(...a); g.lineTo(...p); g.quadraticCurveTo(...b, ...q); g.lineTo(...c); g.stroke();
    if (w2) { g.lineWidth = w2; g.beginPath(); g.moveTo(lerp(b[0], c[0], .45), lerp(b[1], c[1], .45)); g.lineTo(...c); g.stroke(); }
  }
  function smooth(g, pts) {
    const n = pts.length; g.beginPath();
    for (let i = 0; i < n; i++) {
      const p0 = pts[(i + n - 1) % n], p1 = pts[i], p2 = pts[(i + 1) % n], p3 = pts[(i + 2) % n];
      if (!i) g.moveTo(...p1);
      g.bezierCurveTo(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, ...p2);
    }
    g.closePath();
  }
  const ell = (g, x, y, a, b, r = 0) => { g.beginPath(); g.ellipse(x, y, max(0, a), max(0, b), r, 0, TAU); };
  function rr(g, x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); }
  const fill = (g, c) => { g.fillStyle = c; g.fill(); };
  /* 등뼈를 따라가는 몸통 틀: rows = [높이 비율(아래 0, 목 1), 왼 폭, 오른 폭] */
  function along(J, rows) {
    const at = (t, w) => {
      const [a, b, k] = t <= .5 ? [J.hip, J.mid, t * 2] : [J.mid, J.neck, t * 2 - 1];
      const A = t <= 0 ? J.a1 : lerp(J.a1, J.a2, clamp((t - .25) * 2, 0, 1)), x = lerp(a[0], b[0], k), y = lerp(a[1], b[1], k);
      return V([x + cos(A * D) * w, y - sin(A * D) * w]);
    };
    return [...rows.map(r => at(r[0], -r[1])), ...rows.slice().reverse().map(r => at(r[0], r[2]))];
  }

  /* ---------- 얼굴 ---------- */
  const LOOK = { /* 머리 반지름에 대한 비율: 얼굴 가운데 밀림, 눈 높이, 눈 사이, 눈 폭, 눈 높이, 입 높이 */
    nari: { sx: .2, ey: .14, gap: .36, ew: .155, eh: .25, my: .56, mw: .34, style: 'big', iris: '#3f6f62' },
    bawoo: { sx: .2, ey: -.02, gap: .36, ew: .12, eh: .15, my: .44, mw: .42, style: 'big', iris: '#3a2c20', brow: .09 },
    seokyeok: { sx: .24, ey: .1, gap: .42, ew: .17, eh: .14, my: .56, mw: .3, style: 'big', iris: '#c23f58' },
    mongto: { sx: .2, ey: .12, gap: .46, ew: .085, eh: .13, my: .36, mw: .26, style: 'dot' },
    kettle: { sx: .1, ey: .22, gap: .36, ew: .1, eh: .19, my: .56, mw: .28, style: 'lamp' },
    songhwa: { sx: .22, ey: .16, gap: .4, ew: .13, eh: .13, my: .6, mw: .28, style: 'big', iris: '#5a3b2a' }
  };
  function eye(g, L, f, x, w, h, side, u, C) { /* side -1 가까운 눈, 1 먼 눈 */
    let S = f.eyeShape || ''; const lamp = L.style === 'lamp', dot = L.style === 'dot', ink = lamp ? C.accent : C.dark, lw = u * (lamp ? .055 : .05);
    let U = f.lidU, A = f.lidL;
    if (S === 'wink') { if (side < 0) S = 'arcUp'; else S = ''; }
    g.lineCap = g.lineJoin = 'round'; g.strokeStyle = ink; g.lineWidth = lw * 1.25;
    const arc = d => { g.beginPath(); g.moveTo(x - w * 1.05, d * h * .3); g.quadraticCurveTo(x, -d * h * .75, x + w * 1.05, d * h * .3); g.stroke(); };
    if (S === 'arcUp') return arc(1);
    if (S === 'arcDown' || (!S && U < .13)) return arc(-1);
    if (S === 'x' || S === 'cross') { for (const s of [1, -1]) { g.beginPath(); g.moveTo(x - w * .8, -s * h * .6); g.lineTo(x + w * .8, s * h * .6); g.stroke(); } return; }
    if (S === 'squeeze') { const s = -side; g.beginPath(); g.moveTo(x - s * w * .9, -h * .6); g.lineTo(x + s * w * .7, 0); g.lineTo(x - s * w * .9, h * .6); g.stroke(); return; }
    if (S === 'star' || S === 'heart') {
      if (!lamp) { ell(g, x, 0, w * 1.12, h * 1.12); fill(g, S === 'star' ? C.dark : '#fff'); }
      g.beginPath(); const r = w * 1.02;
      if (S === 'star') for (let i = 0; i < 10; i++) { const q = i % 2 ? r * .45 : r, a = -PI / 2 + i * PI / 5; g.lineTo(x + cos(a) * q, sin(a) * q); }
      else { g.moveTo(x, r * .8); g.bezierCurveTo(x - r * 1.6, -r * .3, x - r * .7, -r * 1.2, x, -r * .35); g.bezierCurveTo(x + r * .7, -r * 1.2, x + r * 1.6, -r * .3, x, r * .8); }
      g.closePath(); return fill(g, S === 'star' ? '#ffd84a' : '#ec3b62');
    }
    if (S === 'spiral') { g.beginPath(); for (let i = 0; i < 40; i++) { const a = i * .42, q = i / 40 * w * 1.1; g.lineTo(x + cos(a) * q, sin(a) * q); } g.lineWidth = lw * .8; g.stroke(); return; }
    if (S === 'blank') { ell(g, x, 0, w * 1.05, h * 1.05); fill(g, lamp ? C.accent : '#fff'); g.lineWidth = lw * .8; g.stroke(); return; }
    const H = h * (U > 1 ? 1 + (U - 1) * .55 : 1), W = w * (U > 1 ? 1 + (U - 1) * .25 : 1), Uc = min(1, U);
    const slant = clamp((f.browIn - f.browOut) * .55, -.6, .6) * H * -side; /* 안쪽이 내려가면 화난 눈 */
    const top = lerp(H * .55, -H * 1.02, Uc), bot = H - A * H * .85;
    if (lamp || dot) {
      g.save(); g.beginPath();
      g.moveTo(x - W * 1.4, top + slant); g.lineTo(x + W * 1.4, top - slant); g.lineTo(x + W * 1.4, bot); g.quadraticCurveTo(x, bot - A * H * .5, x - W * 1.4, bot); g.clip();
      const k = dot ? lerp(.72, 1.12, clamp(f.pupil - .4, 0, 1)) : 1, px = x + f.look[0] * W * .45, py = f.look[1] * -H * .25;
      ell(g, px, py, W * k, H * k); fill(g, ink);
      if (dot) { ell(g, px + W * .28, py - H * .38, W * .34, W * .34); fill(g, '#fff'); }
      g.restore(); return;
    }
    g.save(); ell(g, x, 0, W, H); g.clip(); fill(g, '#fffdf8');
    const pr = min(W, H) * lerp(.62, 1.05, clamp((f.pupil - .4) / 1, 0, 1)), px = x + f.look[0] * W * .5 + W * .1, py = -f.look[1] * H * .4 + H * .06;
    ell(g, px, py, pr, pr * 1.12); fill(g, L.iris); ell(g, px, py, pr * .6, pr * .68); fill(g, C.dark);
    ell(g, px + pr * .36, py - pr * .42, pr * .32, pr * .32); fill(g, '#fff'); ell(g, px - pr * .36, py + pr * .46, pr * .16, pr * .16); fill(g, '#ffffffcc');
    g.fillStyle = C.lid; g.beginPath(); g.moveTo(x - W * 1.3, -H * 2); g.lineTo(x + W * 1.3, -H * 2); g.lineTo(x + W * 1.3, top - slant); g.quadraticCurveTo(x, top - H * .16, x - W * 1.3, top + slant); g.fill();
    if (A > .04) { g.beginPath(); g.moveTo(x - W * 1.3, H * 2); g.lineTo(x + W * 1.3, H * 2); g.lineTo(x + W * 1.3, bot); g.quadraticCurveTo(x, bot - A * H * .45, x - W * 1.3, bot); g.fill(); }
    g.restore();
    /* 속눈썹 선: 위 눈꺼풀을 따라간다 */
    g.save(); ell(g, x, 0, W * 1.12, H * 1.12); g.clip(); g.lineWidth = lw * 1.15; g.beginPath();
    if (Uc > .97) g.ellipse(x, 0, W, H, 0, PI * 1.08, PI * 1.92); else { g.moveTo(x - W * 1.1, top + slant); g.quadraticCurveTo(x, top - H * .16, x + W * 1.1, top - slant); }
    g.stroke(); g.restore();
  }
  function mouth(g, L, f, x, y, w, u, C, time) {
    const lamp = L.style === 'lamp', ink = lamp ? C.accent : mix(C.dark, '#7a2a2a', .25), S = f.mouthShape || '', lw = u * .042;
    const o = f.mouthOpen, c = f.mouthCurve, sk = f.mouthSkew * w * .28; g.save(); g.translate(x, y); g.lineCap = g.lineJoin = 'round'; g.strokeStyle = ink; g.lineWidth = lw;
    if (S === 'wave' || S === 'puke') {
      g.beginPath(); for (let i = 0; i <= 16; i++) g.lineTo(lerp(-w, w, i / 16), sin(i / 16 * PI * 4 + time * 5) * u * .035); g.stroke();
      if (S === 'puke') { ell(g, 0, u * .1, w * .5, u * .12); fill(g, '#8db04b'); } g.restore(); return;
    }
    if (S === 'puff') { ell(g, 0, 0, u * .05, u * .045); g.stroke(); g.restore(); return; }
    if (S === 'cat') { g.beginPath(); g.moveTo(-w, -u * .05); g.quadraticCurveTo(-w * .5, u * .12, 0, 0); g.quadraticCurveTo(w * .5, u * .12, w, -u * .09); g.stroke(); g.restore(); return; }
    const cy = -c * w * .42;
    if (o < .07) {
      g.beginPath(); g.moveTo(-w, cy + sk); g.quadraticCurveTo(0, -cy * 1.15, w, cy - sk); g.stroke();
      if (S === 'bubble') { const r = u * (.1 + .06 * sin(time * 2.2)); ell(g, w * .9, -r * .6, r, r); g.fillStyle = '#bfe4ff99'; g.fill(); g.lineWidth = lw * .5; g.strokeStyle = '#7fb8e0'; g.stroke(); }
      if (/tongue/.test(S)) { ell(g, w * (S === 'tongueSide' ? .75 : .2), u * .03 + (S === 'tongueOut' ? u * .07 : 0), u * .07, u * (S === 'tongueOut' ? .12 : .06)); fill(g, '#ee7a86'); }
      g.restore(); return;
    }
    const h = o * u * .42, tp = c >= 0 ? -cy * .35 : cy * -1.5 - h * .55, bt = c >= 0 ? h * 1.28 : h * .75 + min(0, cy);
    const path = () => { g.beginPath(); g.moveTo(-w, cy + sk); g.quadraticCurveTo(0, tp - (c >= 0 ? 0 : abs(cy)), w, cy - sk); g.bezierCurveTo(w * .95, bt * .9, w * .5, bt, 0, bt); g.bezierCurveTo(-w * .5, bt, -w * .95, bt * .9, -w, cy + sk); g.closePath(); };
    path(); fill(g, lamp ? C.accent : '#6d2230');
    if (!lamp) {
      g.save(); path(); g.clip();
      if (f.tongue > .5 || o > .55) { ell(g, w * .08, bt * 1.02, w * .62, h * .5); fill(g, '#ee7a86'); }
      if (f.teeth > .5) { g.fillStyle = '#fffdf8'; if (c >= -.05) { g.beginPath(); g.moveTo(-w, cy + sk - u); g.lineTo(w, cy - sk - u); g.lineTo(w, cy - sk + h * .2); g.quadraticCurveTo(0, tp + h * .42, -w, cy + sk + h * .2); g.fill(); } else { g.fillRect(-w, -h * 2, w * 2, h * 1.75); g.fillRect(-w, bt - h * .3, w * 2, h); } }
      g.restore();
    }
    path(); g.lineWidth = lw * .8; g.stroke();
    if (S === 'tongueOut') { ell(g, w * .1, bt * .9, u * .1, u * .15); fill(g, '#ee7a86'); }
    if (S === 'tongueSide') { ell(g, w * .85, u * .02, u * .07, u * .06); fill(g, '#ee7a86'); }
    g.restore();
  }
  function faceDraw(g, ch, f, C, time) {
    const L = LOOK[ch.id], hw = ch.headW / 2, hh = ch.headH / 2, u = min(hw, hh) * (ch.id === 'mongto' ? .72 : 1), cx = hw * L.sx, ey = hh * L.ey, lamp = L.style === 'lamp';
    const gap = hw * L.gap, ew = hw * L.ew * (ch.id === 'mongto' ? 1 : 1), eh = hh * L.eh;
    if (f.fx.includes('blush') && !lamp) for (const s of [-1, 1]) { ell(g, cx + s * gap * 1.45 - (s > 0 ? gap * .15 : 0), ey + eh * 1.35, u * (s > 0 ? .13 : .17), u * .085); fill(g, C.blush); }
    if (f.fx.includes('gloom') && !lamp) { const q = g.createLinearGradient(0, -hh * .6, 0, ey + eh * 1.3); q.addColorStop(0, '#34457a99'); q.addColorStop(1, '#34457a00'); g.save(); ell(g, 0, 0, hw * .97, hh * .97); g.clip(); g.fillStyle = q; g.fillRect(-hw, -hh, hw * 2, hh * 2); g.restore(); }
    for (const s of [-1, 1]) {
      g.save(); g.translate(0, ey); const k = s > 0 ? .9 : 1; eye(g, L, f, cx + s * gap - (s > 0 ? gap * .12 : 0), ew * k, eh, s, u, C); g.restore();
      if (f.fx.some(x => x === 'tear' || x === 'cry')) {
        const x = cx + s * gap * 1.05, y = ey + eh * .8;
        if (f.fx.includes('cry')) { const n = sin(time * 9 + s) * u * .015; g.fillStyle = '#6cc3f2cc'; g.beginPath(); g.moveTo(x - u * .06, y - u * .05); g.lineTo(x + u * .06, y - u * .05); g.quadraticCurveTo(x + u * .13 + n, y + u * .4, x + u * .1, y + u * .75); g.lineTo(x - u * .1, y + u * .75); g.quadraticCurveTo(x - u * .13 + n, y + u * .4, x - u * .06, y - u * .05); g.fill(); }
        else { const q = f.eyeShape ? .1 : (time * .55) % 1, r = u * .075; g.save(); g.globalAlpha = q > .85 ? (1 - q) / .15 : 1; drop(g, x + s * ew * .75, y + q * u * .5, r); g.restore(); }
      }
    }
    /* 눈썹: 안쪽과 바깥쪽 높이를 따로. 앞머리 위에 그려야 감정이 가려지지 않는다 */
    const brows = () => { if (ch.id !== 'mongto' || abs(f.browIn) + abs(f.browOut) > .35) {
      g.strokeStyle = lamp ? C.accent : C.brow; g.lineCap = 'round'; g.lineWidth = u * (L.brow || .06) * (lamp ? .8 : 1);
      for (const s of [-1, 1]) {
        const k = s > 0 ? .9 : 1, x = cx + s * gap - (s > 0 ? gap * .12 : 0), bw = max(ew * 1.15, u * .13) * k, by = ey - eh * (1.05 + max(0, f.lidU - 1) * .5) - u * .13;
        const am = u * .17, lift = f.browSkew * s * -.5 * am, bi = by - f.browIn * am - lift, bo = by - f.browOut * am - lift, xi = x - s * bw, xo = x + s * bw;
        g.beginPath(); g.moveTo(xi, bi); g.quadraticCurveTo(x, (bi + bo) / 2 - u * .055, xo, bo + u * .03); g.stroke();
      }
    } };
    if (ch.id === 'mongto') { ell(g, cx + hw * .02, ey + eh * .95, u * .075, u * .05); fill(g, C.dark); }
    else if (!lamp) { g.strokeStyle = C.line; g.lineWidth = u * .035; g.beginPath(); g.moveTo(cx + u * .07, ey + eh * .55 + u * .04); g.quadraticCurveTo(cx + u * .14, ey + eh * .6 + u * .13, cx + u * .04, ey + eh * .6 + u * .13); g.stroke(); }
    mouth(g, L, f, cx + hw * .03, hh * L.my, hw * L.mw * f.mouthW * .8, u, C, time);
    return brows;
  }
  function drop(g, x, y, r) { g.beginPath(); g.moveTo(x, y - r * 1.7); g.bezierCurveTo(x + r * .4, y - r, x + r, y - r * .4, x + r, y + r * .1); g.arc(x, y + r * .1, r, 0, PI); g.bezierCurveTo(x - r, y - r * .4, x - r * .4, y - r, x, y - r * 1.7); fill(g, '#6cc3f2'); }
  /* 머리 둘레의 만화 기호. 머리 자리에서 그린다 */
  function marks(g, f, hw, hh, time, ink) {
    const u = min(hw, hh); g.lineCap = g.lineJoin = 'round';
    for (const k of f.fx) {
      if (k === 'sweat') { const q = (time * .7) % 1; g.save(); g.globalAlpha = 1 - q * q; drop(g, -hw * .82, -hh * .55 + q * u * .5, u * .13); g.restore(); }
      if (k === 'anger') { g.strokeStyle = '#e2362f'; g.lineWidth = u * .07; const s = u * .17 * (1 + .1 * sin(time * 12)); g.save(); g.translate(-hw * .62, -hh * .86); for (let i = 0; i < 4; i++) { g.rotate(PI / 2); g.beginPath(); g.moveTo(s * .3, s * 1.1); g.quadraticCurveTo(s * .3, s * .3, s * 1.1, s * .3); g.stroke(); } g.restore(); }
      if (k === 'spark') for (let i = 0; i < 3; i++) { const q = (time * .8 + i / 3) % 1, r = u * .17 * sin(q * PI), a = [-2.5, -.7, -1.5][i]; star4(g, cos(a) * hw * 1.18, sin(a) * hh * 1.2, r, '#ffd23f'); }
      if (k === 'zzz') for (let i = 0; i < 3; i++) { const q = (time * .35 + i / 3) % 1; g.save(); g.globalAlpha = sin(q * PI); g.strokeStyle = ink; g.lineWidth = u * .05; const s = u * (.1 + q * .12), x = hw * (.7 + q * .5), y = -hh * (.7 + q * .8); g.beginPath(); g.moveTo(x, y); g.lineTo(x + s, y); g.lineTo(x, y + s); g.lineTo(x + s, y + s); g.stroke(); g.restore(); }
      if (k === 'question') { g.strokeStyle = ink; g.lineWidth = u * .085; g.save(); g.translate(hw * .9, -hh * 1.15); g.rotate(.18 + .1 * sin(time * 3)); g.beginPath(); g.arc(0, -u * .12, u * .13, PI, PI * 2.4); g.quadraticCurveTo(0, u * .02, 0, u * .12); g.stroke(); ell(g, 0, u * .27, u * .05, u * .05); fill(g, ink); g.restore(); }
      if (k === 'shock') { g.strokeStyle = ink; g.lineWidth = u * .06; for (const a of [-2.35, -1.95, -1.2, -.8]) { g.beginPath(); g.moveTo(cos(a) * hw * 1.15, sin(a) * hh * 1.2); g.lineTo(cos(a) * hw * 1.42, sin(a) * hh * 1.5); g.stroke(); } }
      if (k === 'heart') for (let i = 0; i < 2; i++) { const q = (time * .5 + i / 2) % 1; g.save(); g.globalAlpha = sin(q * PI); heart(g, hw * (i ? .95 : -.9), -hh * (.8 + q * .6), u * .15); g.restore(); }
      if (k === 'gloom') { g.strokeStyle = '#4b5a86'; g.lineWidth = u * .035; for (let i = 0; i < 5; i++) { const x = lerp(-hw * .75, hw * .1, i / 4); g.beginPath(); g.moveTo(x, -hh * 1.42); g.lineTo(x, -hh * (1.12 - (i % 2) * .1)); g.stroke(); } }
    }
  }
  const star4 = (g, x, y, r, c) => { g.beginPath(); for (let i = 0; i < 8; i++) { const q = i % 2 ? r * .36 : r, a = i * PI / 4; g.lineTo(x + cos(a) * q, y + sin(a) * q); } g.closePath(); fill(g, c); };
  const heart = (g, x, y, r) => { g.beginPath(); g.moveTo(x, y + r); g.bezierCurveTo(x - r * 1.7, y - r * .3, x - r * .7, y - r * 1.3, x, y - r * .4); g.bezierCurveTo(x + r * .7, y - r * 1.3, x + r * 1.7, y - r * .3, x, y + r); fill(g, '#ec3b62'); };

  /* ---------- 머리 여섯 ---------- */
  const HEAD = {
    nari(g, w, h, C, sw) {
      const H = C.hair, H2 = mix(H, '#000000', .25);
      g.save(); g.rotate(sw * .5); smooth(g, [[-w * .5, -h * .7], [w * .35, -h * .75], [w * .5, h * .2], [w * .12, h * .92], [-w * .72, h * 1.02], [-w * 1.14, h * .55], [-w * 1.1, -h * .2]]); fill(g, H2); g.restore();
      ell(g, 0, 0, w, h); fill(g, C.skin);
      return () => {
        /* 앞머리: 덩이 셋과 뻗친 한 가닥 */
        g.beginPath(); g.moveTo(-w * 1.05, h * .3); g.bezierCurveTo(-w * 1.22, -h * .75, -w * .55, -h * 1.22, w * .05, -h * 1.16); g.bezierCurveTo(w * .75, -h * 1.12, w * 1.1, -h * .6, w * 1.0, -h * .02);
        g.quadraticCurveTo(w * .82, -h * .42, w * .6, -h * .52); g.quadraticCurveTo(w * .55, -h * .3, w * .4, -h * .2); g.quadraticCurveTo(w * .3, -h * .44, w * .12, -h * .56); g.quadraticCurveTo(-w * .02, -h * .3, -w * .28, -h * .18); g.quadraticCurveTo(-w * .32, -h * .38, -w * .42, -h * .46); g.quadraticCurveTo(-w * .55, -h * .05, -w * .66, h * .42); g.quadraticCurveTo(-w * .92, h * .55, -w * 1.05, h * .3); fill(g, H);
        g.save(); g.translate(-w * .05, -h * 1.08); g.rotate(-.25 + sw * 1.6); g.beginPath(); g.moveTo(-w * .16, h * .08); g.quadraticCurveTo(-w * .14, -h * .3, w * .22, -h * .42); g.quadraticCurveTo(w * .06, -h * .16, w * .16, h * .08); fill(g, H); g.restore();
        g.strokeStyle = mix(H, '#ffffff', .22); g.lineWidth = h * .06; g.lineCap = 'round'; g.beginPath(); g.arc(-w * .05, -h * .1, w * .86, -2.35, -1.75); g.stroke();
        ell(g, -w * .74, h * .3, w * .13, h * .17); fill(g, C.skin); g.strokeStyle = C.line; g.lineWidth = h * .035; g.beginPath(); g.arc(-w * .74, h * .3, w * .06, -1.4, 1.2); g.stroke();
      };
    },
    bawoo(g, w, h, C) {
      rr(g, -w, -h, w * 2, h * 2, [h * .75, h * .75, h * .6, h * .6]); fill(g, C.skin);
      ell(g, -w * .98, h * .05, w * .16, h * .2); fill(g, mix(C.skin, C.dark, .12));
      return () => {
        g.beginPath(); g.moveTo(-w * 1.05, -h * .05); g.bezierCurveTo(-w * 1.15, -h * 1.1, -w * .5, -h * 1.32, w * .1, -h * 1.28); g.bezierCurveTo(w * .8, -h * 1.25, w * 1.05, -h * .85, w * .98, -h * .5); g.quadraticCurveTo(w * .4, -h * .85, -w * .3, -h * .62); g.quadraticCurveTo(-w * .75, -h * .5, -w * .78, h * .02); g.closePath(); fill(g, C.dark);
        /* 수염은 턱 둘레만. 입은 비워 둔다 */
        g.beginPath(); g.moveTo(-w * .98, h * .12); g.quadraticCurveTo(-w * .62, h * .3, -w * .42, h * .74); g.quadraticCurveTo(w * .2, h * .98, w * .78, h * .72); g.quadraticCurveTo(w * .96, h * .5, w * 1.02, h * .3); g.quadraticCurveTo(w * 1.12, h * 1.3, w * .2, h * 1.42); g.quadraticCurveTo(-w * 1.0, h * 1.4, -w * .98, h * .12); fill(g, C.dark);
      };
    },
    seokyeok(g, w, h, C, sw) {
      g.save(); g.rotate(sw * .7); smooth(g, [[-w * .3, -h], [w * .1, -h * .2], [-w * .5, h * .7], [-w * 1.5, h * 1.35], [-w * 1.7, h * .5], [-w * 1.15, -h * .5]]); fill(g, mix(C.sub, C.dark, .3)); g.restore();
      g.beginPath(); g.moveTo(-w * .92, -h * .3); g.bezierCurveTo(-w * .9, -h * 1.1, w * .9, -h * 1.1, w * .95, -h * .1); g.bezierCurveTo(w * .95, h * .5, w * .55, h * 1.0, w * .3, h * 1.04); g.bezierCurveTo(-w * .2, h * .95, -w * .85, h * .5, -w * .92, -h * .3); fill(g, C.skin);
      return () => {
        g.beginPath(); g.moveTo(-w * 1.02, h * .35); g.bezierCurveTo(-w * 1.35, -h * .8, -w * .6, -h * 1.35, w * .1, -h * 1.25); g.bezierCurveTo(w * .85, -h * 1.2, w * 1.15, -h * .6, w * 1.02, h * .02); g.lineTo(w * .72, -h * .42); g.lineTo(w * .5, h * .02); g.lineTo(w * .2, -h * .55); g.quadraticCurveTo(-w * .4, -h * .4, -w * .62, h * .3); g.closePath(); fill(g, C.sub);
      };
    },
    mongto(g, w, h, C, sw) {
      const ear = (x, fold, col) => { g.save(); g.translate(x, -h * .72); g.rotate((x < 0 ? -.42 : .38) + sw * .9); if (fold) { smooth(g, [[-w * .2, h * .1], [-w * .24, -h * .3], [-w * .5, -h * .3], [-w * .6, h * .02], [-w * .32, -h * .1], [w * .16, h * .12]]); } else smooth(g, [[-w * .2, h * .12], [-w * .16, -h * .38], [w * .03, -h * .66], [w * .2, -h * .3], [w * .2, h * .12]]); fill(g, col); if (!fold) { smooth(g, [[-w * .08, h * .02], [-w * .06, -h * .28], [w * .03, -h * .46], [w * .1, -h * .24], [w * .1, h * .02]]); fill(g, C.skin); } g.restore(); };
      ear(w * .5, false, C.sub); ear(-w * .52, true, C.sub);
      smooth(g, [[0, -h], [w * .72, -h * .72], [w * 1.0, h * .05], [w * .82, h * .72], [0, h * .98], [-w * .9, h * .78], [-w * 1.0, h * .05], [-w * .72, -h * .72]]); fill(g, C.main);
      g.save(); smooth(g, [[0, -h], [w * .72, -h * .72], [w * 1.0, h * .05], [w * .82, h * .72], [0, h * .98], [-w * .9, h * .78], [-w * 1.0, h * .05], [-w * .72, -h * .72]]); g.clip();
      ell(g, -w * .28, -h * .95, w * .5, h * .55, .2); fill(g, C.sub);
      ell(g, w * .22, h * .46, w * .46, h * .3); fill(g, mix(C.main, '#ffffff', .55)); g.restore();
      ell(g, -w * .52, h * .52, w * .28, h * .24); fill(g, mix(C.main, C.skin, .22));
      return null;
    },
    kettle(g, w, h, C, sw, t) {
      const lid = max(0, sw * 1.1);
      g.save(); g.translate(-w * .2, -h * .35); g.rotate(-abs(lid) * .5); g.translate(w * .2, h * .35 - abs(sw) * h * .5);
      ell(g, 0, -h * 1.16, w * .13, h * .2); fill(g, C.sub); rr(g, -w * .05, -h * 1.05, w * .1, h * .2, 0); fill(g, C.dark);
      g.beginPath(); g.moveTo(-w * .98, -h * .2); g.bezierCurveTo(-w * .95, -h * 1.12, w * .95, -h * 1.12, w * .98, -h * .2); g.closePath(); fill(g, C.main);
      g.strokeStyle = '#ffffffaa'; g.lineWidth = h * .09; g.lineCap = 'round'; g.beginPath(); g.moveTo(-w * .7, -h * .5); g.quadraticCurveTo(-w * .5, -h * .82, -w * .2, -h * .88); g.stroke(); g.restore();
      rr(g, -w, -h * .24, w * 2, h * 1.2, h * .34); fill(g, C.dark); rr(g, -w * 1.04, -h * .3, w * 2.08, h * .16, h * .08); fill(g, mix(C.main, C.dark, .35));
      return null;
    },
    songhwa(g, w, h, C, sw) {
      smooth(g, [[-w * .6, -h * .8], [w * .2, -h * .8], [-w * .2, h * .3], [-w * .75, h * .75], [-w * 1.25, h * .5], [-w * 1.2, -h * .2]]); fill(g, '#cfc4cc');
      ell(g, -w * 1.18, h * .3, w * .36, h * .34); fill(g, '#cfc4cc');
      ell(g, 0, 0, w, h * 1.02); fill(g, C.skin);
      return () => {
        g.beginPath(); g.moveTo(-w * 1.02, h * .1); g.bezierCurveTo(-w * 1.1, -h * 1.05, w * .9, -h * 1.2, w * .98, -h * .05); g.quadraticCurveTo(w * .5, -h * .55, w * .1, -h * .62); g.quadraticCurveTo(-w * .5, -h * .4, -w * .72, h * .2); g.closePath(); fill(g, '#e4dbe1');
        /* 한 조각 뜯긴 삿갓. 챙이 눈을 가리지 않게 뒤로 조금 젖힌다 */
        g.save(); g.translate(-w * .12, -h * .86); g.rotate(-.13 + sw * .25); const B = .775 * 1.0, top = .36;
        g.beginPath(); g.moveTo(0, -top); g.quadraticCurveTo(B * .55, -top * .3, B, .06); g.quadraticCurveTo(B * .82, .1, B * .66, .105); g.lineTo(B * .6, .02); g.lineTo(B * .47, .06); g.lineTo(B * .4, .118); g.quadraticCurveTo(0, .15, -B, .06); g.quadraticCurveTo(-B * .55, -top * .3, 0, -top); fill(g, C.sub);
        g.strokeStyle = mix(C.sub, C.dark, .28); g.lineWidth = .018; for (const k of [-.7, -.38, -.08, .22]) { g.beginPath(); g.moveTo(0, -top + .02); g.lineTo(B * k, .09); g.stroke(); }
        g.beginPath(); g.moveTo(-B, .06); g.quadraticCurveTo(0, .16, B * .4, .118); g.lineWidth = .03; g.strokeStyle = mix(C.sub, C.dark, .4); g.stroke(); g.restore();
      };
    }
  };

  /* ---------- 몸 여섯 ---------- */
  function foot(g, a, deg, ch, col, side) {
    const L = ch.foot, th = min(.17, L * .3), so = .09; g.save(); g.translate(...a); g.rotate(-deg * D);
    if (ch.id === 'mongto') { smooth(g, [[-L * .34, so], [-L * .4, -.1], [-.02, -.2], [L * .42, -.12], [L * .56, so]]); fill(g, col); g.restore(); return; }
    if (ch.id === 'kettle') { rr(g, -L * .42, -.1, L * .95, .19, [.1, .14, .02, .02]); fill(g, col); g.restore(); return; }
    const hi = ch.id === 'seokyeok' ? .3 : ch.id === 'bawoo' ? .2 : .1;
    g.beginPath(); g.moveTo(-L * .34, so); g.lineTo(-L * .36, -hi); g.lineTo(L * .12, -hi); g.quadraticCurveTo(L * .16, so - th * 1.15, L * .42, so - th * .85); g.quadraticCurveTo(L * .68, so - th * .6, L * .66, so); g.closePath(); g.lineJoin = 'round'; g.lineWidth = .04; g.strokeStyle = col; g.stroke(); fill(g, col);
    g.fillStyle = mix(col, '#000000', .35); g.fillRect(-L * .36, so - .03, L * 1.02, .05); g.restore();
  }
  function hand(g, p, ang, ch, col, C, near) {
    const r = ch.hand * .5; g.save(); g.translate(...p); g.rotate(-ang * D);
    if (ch.id === 'kettle' && near) { /* 커다란 집게 */
      const s = .92; rr(g, -.17, -.12, .34, .3, .06); fill(g, C.dark);
      for (const q of [-1, 1]) { g.beginPath(); g.moveTo(q * .06, .1); g.bezierCurveTo(q * .62 * s, .12, q * .62 * s, .66 * s, q * .1, .9 * s); g.bezierCurveTo(q * .3, .6 * s, q * .22, .4 * s, q * .02, .34); g.closePath(); fill(g, q < 0 ? C.sub : mix(C.sub, C.dark, .16)); }
      g.restore(); return;
    }
    ell(g, 0, r * .5, r, r * 1.12); fill(g, col);
    if (ch.id !== 'mongto' && ch.id !== 'kettle') { g.strokeStyle = col; g.lineCap = 'round'; g.lineWidth = r * .62; g.beginPath(); g.moveTo(r * .4, r * .1); g.lineTo(r * 1.02, r * .62); g.stroke(); }
    if (ch.id === 'seokyeok') { g.strokeStyle = '#fff'; g.lineWidth = r * .4; g.beginPath(); g.moveTo(-r * .8, r * .5); g.lineTo(r * .8, r * .7); g.stroke(); }
    g.restore();
  }
  const WL = { nari: .2, bawoo: .36, seokyeok: .15, mongto: .5, kettle: .11, songhwa: .18 }, WA = { nari: .17, bawoo: .42, seokyeok: .125, mongto: .4, kettle: .11, songhwa: .19 };
  function colors(ch, tint) {
    const p = ch.palette, C = { ...p, hair: p.dark };
    if (tint) for (const k in C) C[k] = mix(C[k], tint[0], tint[1]);
    C.lid = ch.id === 'mongto' ? C.main : C.skin; C.brow = ch.id === 'songhwa' ? '#a99aa5' : ch.id === 'seokyeok' ? mix(C.sub, C.dark, .45) : C.dark; C.line = mix(C.skin, C.dark, .42); C.blush = '#f0705f70';
    return C;
  }
  function body(g, ch, J, L, f, time, o) { /* L: 조금 전 뼈대(옷자락과 꼬리가 늦게 따라오게) */
    const C = colors(ch), id = ch.id, far = c => mix(c, C.dark, .24), P = {}; for (const k in J) if (Array.isArray(J[k])) P[k] = V(J[k]);
    const vx = clamp((J.neck[0] - L.neck[0]) / .1 + (o.speed || 0), -6, 6), vy = clamp((J.neck[1] - L.neck[1]) / .1, -6, 6), sw = clamp(vx * .07 + (J.a2 - L.a2) * -.012, -.6, .6), lift = clamp(-vy * .09, -.45, .5);
    const leg = { nari: C.sub, bawoo: C.sub, seokyeok: C.dark, mongto: C.main, kettle: C.main, songhwa: C.dark }[id], shoe = { nari: C.accent, bawoo: C.dark, seokyeok: C.dark, mongto: C.sub, kettle: C.dark, songhwa: C.sub }[id];
    const sleeve = { nari: C.main, bawoo: C.main, seokyeok: C.main, mongto: C.main, kettle: C.main, songhwa: C.main }[id], palm = { mongto: C.sub, kettle: C.main }[id] || C.skin;
    const spine = (t, x, y) => { g.save(); const a = t < .5 ? J.a1 : J.a2, q = t < .5 ? [lerp(P.hip[0], P.mid[0], t * 2), lerp(P.hip[1], P.mid[1], t * 2)] : [lerp(P.mid[0], P.neck[0], t * 2 - 1), lerp(P.mid[1], P.neck[1], t * 2 - 1)]; g.translate(...q); g.rotate(a * D); g.translate(x || 0, y || 0); };
    /* 뒤에 있는 것 */
    if (id === 'mongto') { /* 물음표 꼬리: 늦게 따라온다. 놀라면 펴진다 */
      const st = clamp(f.lidU - 1.05, 0, .35) / .35; spine(.12, -.55, 0); g.rotate(-sw * 1.3 - lift * .5); g.lineCap = 'round'; g.strokeStyle = C.sub; g.lineWidth = .72; g.beginPath(); g.moveTo(0, 0);
      g.bezierCurveTo(-1.35, .25, lerp(-1.7, -1.1, st), -1.2, lerp(-1.15, -1.25, st), -1.95); g.stroke(); g.lineWidth = .62; g.beginPath(); g.moveTo(lerp(-1.15, -1.25, st), -1.95); g.bezierCurveTo(lerp(-.85, -1.35, st), -2.6, lerp(-1.75, -1.4, st), -2.95, lerp(-1.95, -1.42, st), lerp(-2.35, -3.1, st)); g.stroke();
      g.strokeStyle = C.main; g.lineWidth = .56; g.beginPath(); g.moveTo(lerp(-1.7, -1.4, st), lerp(-2.74, -2.75, st)); g.quadraticCurveTo(lerp(-1.95, -1.42, st), lerp(-2.72, -2.9, st), lerp(-1.95, -1.42, st), lerp(-2.35, -3.12, st)); g.stroke(); g.restore();
    }
    if (id === 'nari') { spine(.5, -.2, 0); g.rotate(-.62 + sw * .25); rr(g, -.11, -.98, .22, 1.55, .08); fill(g, C.sub); rr(g, -.13, -1.02, .26, .17, .06); fill(g, C.accent); rr(g, -.13, .44, .26, .17, .06); fill(g, C.accent); g.restore(); }
    if (id === 'seokyeok') { g.save(); g.translate(...P.hip); g.rotate(J.a1 * D * .4 + sw * 1.1); smooth(g, [[-.16, -.2], [.16, -.2], [.1, .25], [-.16 - lift * .3, .74 - lift * .3], [-.44 - lift * .4, .68 - lift * .4], [-.26, .2]]); fill(g, far(C.main)); g.restore(); }
    /* 먼 팔, 다리 */
    const armB = () => { limb(g, P.shB, P.elB, P.handB, WA[id], far(sleeve)); if (id === 'nari') cuff(g, P.elB, P.handB, WA[id] * 1.15, far(C.main)); hand(g, P.handB, J.faB, id === 'kettle' ? { ...ch, id: 'x' } : ch, far(palm), C, false); };
    const armF = () => {
      if (id !== 'kettle') { g.save(); g.globalAlpha = .3; limb(g, P.shF, P.elF, P.handF, WA[id] * 1.22, mix(sleeve, C.dark, .75)); g.restore(); }
      limb(g, P.shF, P.elF, P.handF, WA[id], sleeve);
      if (id === 'kettle') { for (const q of ['shF', 'elF']) { ell(g, ...P[q], .12, .12); fill(g, C.dark); } } if (id === 'nari') cuff(g, P.elF, P.handF, WA[id] * 1.2, C.main);
      if (id === 'songhwa') { g.lineWidth = .3; g.strokeStyle = C.main; g.lineCap = 'butt'; g.beginPath(); g.moveTo(lerp(P.elF[0], P.handF[0], .2), lerp(P.elF[1], P.handF[1], .2)); g.lineTo(lerp(P.elF[0], P.handF[0], .88), lerp(P.elF[1], P.handF[1], .88)); g.stroke(); }
      hand(g, P.handF, J.faF, ch, palm, C, true);
    };
    if (!o.farArmFront) armB();
    if (o.behind) o.behind();
    const legs = s => { const n = s === 'F', c = n ? leg : far(leg), w = WL[id]; limb(g, P['leg' + s], P['kn' + s], P['an' + s], w * 1.12, c, 0); if (id === 'nari') { const a = P['kn' + s], b = P['an' + s], k = n ? .8 : .5; g.strokeStyle = n ? '#fff6e6' : far('#fff6e6'); g.lineCap = 'butt'; g.lineWidth = w * (n ? 1.22 : 1.12); g.beginPath(); g.moveTo(lerp(a[0], b[0], k), lerp(a[1], b[1], k)); g.lineTo(...b); g.stroke(); } if (id === 'kettle') { ell(g, ...P['kn' + s], .1, .1); fill(g, n ? C.dark : far(C.dark)); } foot(g, P['an' + s], J['ft' + s], ch, n ? shoe : far(shoe)); };
    if (id !== 'songhwa') legs('B'); else for (const s of ['B', 'F']) { limb(g, P['leg' + s], P['kn' + s], P['an' + s], .17, s === 'F' ? C.dark : far(C.dark)); foot(g, P['an' + s], J['ft' + s], ch, s === 'F' ? C.sub : far(C.sub)); }
    if (id === 'seokyeok' || id === 'kettle' || id === 'mongto') legs('F'); else if (id !== 'songhwa') legs('F');
    /* 몸통 */
    g.lineJoin = 'round';
    if (id === 'nari') {
      smooth(g, along(J, [[-.3, .38 + sw * .2, .34 - sw * .1], [.1, .31, .28], [.6, .26, .25], [.97, .17, .17]])); fill(g, C.main);
      const b = along(J, [[-.32, .4 + sw * .2, .36 - sw * .1], [-.2, .37 + sw * .2, .33 - sw * .1]]); smooth(g, b); fill(g, mix(C.main, C.dark, .2));
      g.strokeStyle = C.sub; g.lineWidth = .07; g.lineCap = 'butt'; const q = along(J, [[.92, .16, .1], [.12, .26, .27]]); g.beginPath(); g.moveTo(...q[0]); g.lineTo(...q[2]); g.stroke();
      spine(1, .03, -.02); smooth(g, [[-.24, .04], [0, .16], [.22, .04], [.16, -.1], [-.18, -.1]]); fill(g, C.accent); g.restore();
    }
    if (id === 'bawoo') {
      smooth(g, along(J, [[-.1, .52, .5], [.3, .72, .74], [.72, .92, .86], [.96, .78, .7], [1.02, .3, .3]])); fill(g, C.main);
      g.save(); smooth(g, along(J, [[-.1, .52, .5], [.3, .72, .74], [.72, .92, .86], [.96, .78, .7], [1.02, .3, .3]])); g.clip(); smooth(g, along(J, [[-.2, .1, .6], [.35, .05, .6], [.66, -.1, .5]])); fill(g, C.sub); g.fillStyle = C.sub; const bt = along(J, [[-.12, .8, .8], [.06, .9, .9]]); g.beginPath(); bt.forEach(p => g.lineTo(...p)); fill(g, C.dark); g.restore();
      for (const [t, x] of [[.2, .2], [.36, .27], [.52, .2]]) { const p = along(J, [[t, 0, x]])[1]; ell(g, ...p, .05, .05); fill(g, C.accent); }
    }
    if (id === 'seokyeok') {
      smooth(g, along(J, [[-.5, .2 + sw * .15, .06], [0, .14, .12], [.55, .16, .15], [.9, .22, .19], [1.0, .1, .1]])); fill(g, C.main);
      g.strokeStyle = C.accent; g.lineWidth = .045; g.lineCap = 'round'; const q = along(J, [[.1, .14, .13]]); g.beginPath(); g.moveTo(...q[0]); g.lineTo(...q[1]); g.stroke();
      g.strokeStyle = C.sub; g.lineWidth = .022; const z = along(J, [[-.42, 0, .02], [.85, 0, .09]]); g.beginPath(); g.moveTo(...z[3]); g.lineTo(...z[2]); g.stroke();
    }
    if (id === 'mongto') { smooth(g, along(J, [[-.32, .55, .6], [.0, .95, .98], [.5, .88, .92], [1, .5, .5]])); fill(g, C.main); smooth(g, along(J, [[-.24, -.05, .62], [.1, -.02, .86], [.6, 0, .74]])); fill(g, mix(C.main, '#ffffff', .55)); }
    if (id === 'kettle') {
      const a = along(J, [[-.12, .58, .52], [.1, .66, .58], [.9, .66, .58], [1.0, .5, .44]]); g.beginPath(); a.forEach(p => g.lineTo(...p)); g.closePath(); g.strokeStyle = C.sub; g.lineWidth = .12; g.stroke(); fill(g, C.sub);
      spine(.5, 0, 0); rr(g, -.36, -.3, .78, .62, .07); fill(g, mix(C.sub, C.dark, .22)); for (let i = 0; i < 6; i++) { ell(g, -.24 + (i % 3) * .27, i < 3 ? -.18 : .2, .05, .05); fill(g, i === 4 ? '#ffd23f' : C.main); } g.restore();
    }
    if (id === 'songhwa') {
      const lo = min(P.anF[1], P.anB[1], P.hip[1] + .95), len = max(.35, min(.9, max(P.anF[1], P.anB[1]) - P.hip[1] - .02)), k = clamp((P.anF[0] + P.anB[0]) / 2 - P.hip[0], -.7, .7), sp = max(.52, abs(P.anF[0] - P.anB[0]) * .5 + .3);
      g.save(); g.translate(...P.hip); if (o.rot) g.rotate(o.rot * D); smooth(g, [[-.2, -.42], [.2, -.42], [.36, .1], [k + sp - sw * .3, len - max(0, lift) * .3], [k, len + .06], [k - sp - sw * .5, len - max(0, lift) * .3], [-.36, .1]]); fill(g, C.main);
      g.strokeStyle = mix(C.main, C.dark, .32); g.lineWidth = .025; for (const q of [-.55, -.1, .4]) { g.beginPath(); g.moveTo(q * .3, 0); g.quadraticCurveTo(q * .5 + k * .4, len * .5, k + q * sp * .9 - sw * .35, len * .94); g.stroke(); } g.restore();
      smooth(g, along(J, [[.4, .25, .23], [.75, .28, .26], [.98, .16, .16]])); fill(g, C.sub); g.strokeStyle = C.main; g.lineWidth = .06; const z = along(J, [[.42, .05, .1], [1, .12, .1]]); g.beginPath(); g.moveTo(...z[1]); g.lineTo(...z[3]); g.lineTo(...z[2]); g.stroke();
    }
    /* 머리 */
    const drawHead = () => {
      g.save(); g.translate(...P.head); g.rotate((J.a3 + f.tilt) * D); const id2 = id, w = ch.headW / 2, h = ch.headH / 2, after = HEAD[id](g, w, h, C, clamp(-sw, -.35, .35), time); const br = faceDraw(g, ch, f, C, time); if (id2 === 'songhwa') br(); if (after) after(); if (id2 !== 'songhwa') br(); marks(g, f, w * (id === 'songhwa' ? 1.5 : 1), h * (id === 'songhwa' ? 1.8 : 1.12), time, o.ink || '#22252b'); g.restore();
    };
    const armBack = o.mouthOK ? 0 : J.riseF > .2; if (armBack) armF();
    drawHead();
    if (id === 'bawoo') { g.save(); g.translate(P.shF[0] - .02, P.shF[1] - .3); g.rotate(J.a2 * D * .8); ell(g, .02, -.16, .15, .2); fill(g, '#fdf6e0'); ell(g, .02, -.1, .02, .02); g.beginPath(); g.moveTo(-.4, -.12); g.quadraticCurveTo(-.36, .2, 0, .2); g.quadraticCurveTo(.36, .2, .4, -.12); g.quadraticCurveTo(0, .02, -.4, -.12); fill(g, '#8a6238'); g.strokeStyle = '#c49a5f'; g.lineWidth = .03; g.lineCap = 'round'; for (const [a, b, c2, d] of [[-.46, -.14, -.1, .06], [-.2, .12, .3, -.02], [.05, .1, .46, -.16], [-.36, .04, 0, .13]]) { g.beginPath(); g.moveTo(a, b); g.lineTo(c2, d); g.stroke(); } g.restore(); }
    if (id === 'seokyeok') { spine(1, -.02, .04); g.beginPath(); g.moveTo(-.2, .1); g.lineTo(-.3, -.27); g.quadraticCurveTo(-.17, -.1, -.02, .0); g.lineTo(.12, .1); g.closePath(); fill(g, mix(C.main, C.sub, .18)); g.restore(); }
    if (id === 'mongto') { spine(1, .1, .02); rr(g, -.62, -.06, 1.3, .26, .13); fill(g, C.accent); g.rotate(-sw * .8); smooth(g, [[-.42, .06], [-.2, .1], [-.3, .56], [-.62, .5]]); fill(g, mix(C.accent, C.dark, .15)); g.restore(); }
    if (o.farArmFront) armB();
    if (o.mid) o.mid();
    if (!armBack) armF();
    if (o.front) o.front();
  }
  function cuff(g, a, b, w, c) { g.strokeStyle = c; g.lineCap = 'butt'; g.lineWidth = w * 1.12; g.beginPath(); g.moveTo(lerp(a[0], b[0], .62), lerp(a[1], b[1], .62)); g.lineTo(lerp(a[0], b[0], .93), lerp(a[1], b[1], .93)); g.stroke(); }

  /* ---------- 물건 ---------- */
  const PR = { volleyball: .18, ball: .17, basketball: .19, baseball: .07 };
  function ball(g, kind, x, y, rot, k) {
    const r = PR[kind] * k; g.save(); g.translate(x, y); g.rotate(rot); ell(g, 0, 0, r, r); fill(g, kind === 'basketball' ? '#e07a2f' : '#fbfaf5'); g.save(); ell(g, 0, 0, r, r); g.clip(); g.strokeStyle = g.fillStyle = kind === 'basketball' ? '#5b2a12' : kind === 'baseball' ? '#d2402f' : '#2a2d34'; g.lineWidth = r * .1;
    if (kind === 'ball') { for (let i = 0; i < 6; i++) { const a = i * PI / 2.5, q = i ? r * .98 : 0; g.beginPath(); for (let j = 0; j < 5; j++) g.lineTo(cos(a) * q + cos(j * TAU / 5) * r * .36, sin(a) * q + sin(j * TAU / 5) * r * .36); g.fill(); } }
    else if (kind === 'volleyball') { g.fillStyle = '#2f6fb5'; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, r, .2, 1.3); g.fill(); g.fillStyle = '#f2b63d'; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, r, 2.3, 3.4); g.fill(); g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, r, 4.4, 5.5); g.fill(); for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(cos(i * 2.09) * r * .9, sin(i * 2.09) * r * .9, r, 0, TAU); g.stroke(); } }
    else { g.beginPath(); g.moveTo(-r, 0); g.lineTo(r, 0); if (kind === 'basketball') { g.moveTo(0, -r); g.lineTo(0, r); } g.stroke(); for (const s of [-1, 1]) { g.beginPath(); g.arc(s * r * 1.35, 0, r * .95, 0, TAU); g.stroke(); } }
    g.restore(); g.strokeStyle = '#22252b55'; g.lineWidth = r * .08; ell(g, 0, 0, r, r); g.stroke(); g.restore();
  }
  /* 긴 물건의 각도: 앞팔에 대해 손목이 꺾인 만큼. 키에 "wrist"가 있으면 그 값 */
  const WRIST = { sword: 62, bat: 70, racket: 30, staff: 92 }, LEN = { sword: 1.05, bat: .95, racket: .72, staff: 1.7 };
  function wrist(m, p) { const K = m.keys, a = K[p.i], b = K[p.i + 1] || a, d = WRIST[m.prop]; return lerp(a.wrist ?? d, b.wrist ?? d, R.EASE[a.ease || 'lin'](p.k)); }
  /* 키에 blade(땅을 보면 0, 앞 90, 위 180)가 있으면 그 각도로, 없으면 앞팔에서 손목만큼 */
  const blade = (m, p, J) => (p.blade !== undefined ? p.blade : J.faF + wrist(m, p));
  function tool(g, kind, h, ang, k) {
    g.save(); g.translate(...h); g.rotate(-ang * D); g.scale(k, k); g.lineCap = 'round';
    if (kind === 'sword') { g.beginPath(); g.moveTo(-.05, .1); g.lineTo(-.055, .92); g.lineTo(0, 1.08); g.lineTo(.055, .92); g.lineTo(.05, .1); fill(g, '#e8eef2'); g.beginPath(); g.moveTo(0, .1); g.lineTo(0, 1.05); g.lineTo(.055, .92); g.lineTo(.05, .1); fill(g, '#b4c3cd'); rr(g, -.15, .06, .3, .07, .035); fill(g, '#d8a03d'); rr(g, -.032, -.16, .064, .24, .03); fill(g, '#5b3b2c'); }
    if (kind === 'bat') { g.beginPath(); g.moveTo(-.03, -.12); g.lineTo(-.035, .25); g.quadraticCurveTo(-.085, .6, -.075, .88); g.quadraticCurveTo(0, 1.0, .075, .88); g.quadraticCurveTo(.085, .6, .035, .25); g.lineTo(.03, -.12); fill(g, '#d9a566'); rr(g, -.034, -.12, .068, .3, .02); fill(g, '#2f3a4a'); }
    if (kind === 'racket') { rr(g, -.03, -.08, .06, .42, .02); fill(g, '#2f3a4a'); ell(g, 0, .55, .17, .23); g.fillStyle = '#ffffff55'; g.fill(); g.strokeStyle = '#d2402f'; g.lineWidth = .045; g.stroke(); g.lineWidth = .01; g.strokeStyle = '#ffffffbb'; for (let i = -2; i < 3; i++) { g.beginPath(); g.moveTo(i * .06, .37); g.lineTo(i * .06, .73); g.moveTo(-.15, .55 + i * .07); g.lineTo(.15, .55 + i * .07); g.stroke(); } }
    if (kind === 'staff') { g.strokeStyle = '#7a5236'; g.lineWidth = .065; g.beginPath(); g.moveTo(0, -.75); g.lineTo(0, .78); g.stroke(); ell(g, 0, .9, .14, .14); fill(g, '#7ce0d3'); ell(g, -.04, .86, .045, .045); fill(g, '#fff'); }
    g.restore();
  }
  function propAt(m, J, t) {
    const pp = m.propPath, H = q => (q.xy ? q.xy : q.at === 'head' ? R.add(J.head, R.up(J.a3), .4) : q.at === 'footF' ? [J.anF[0] + .25, J.anF[1] + .08] : R.add(J[q.at] || J.handF, R.down(J[q.at === 'handB' ? 'faB' : 'faF']), .14));
    if (!pp) return null; let i = 0; while (i < pp.length - 2 && t >= pp[i + 1].t) i++; const a = pp[i], b = pp[i + 1]; if (!b || t <= a.t) return H(a); const k = clamp((t - a.t) / max(1e-6, b.t - a.t), 0, 1), A = H(a), B = H(b), e = (R.EASE[a.ease] || R.EASE.lin)(k), arc = a.arc || 0; return [lerp(A[0], B[0], e), lerp(A[1], B[1], e) + arc * 4 * k * (1 - k)];
  }

  /* ---------- 한 장면 ---------- */
  function state(m, ch, t) { const p = R.pose(m, t); return { p, J: R.solve(ch, p) }; }
  /* 발과 손의 목표는 어느 캐릭터나 다리 길이 단위라 같다 */
  function scene(g, m0, ch, sec, o = {}) {
    const m = o.raw ? m0 : (m0._c && m0._c[ch.id]) || ((m0._c = m0._c || {})[ch.id] = R.vary(m0, ch)), t = sec / m.dur, T = m.loop ? ((t % 1) + 1) % 1 : clamp(t, 0, 1);
    const { p, J } = state(m, ch, T), L = state(m, ch, m.loop ? T - .1 / m.dur : max(0, T - .1 / m.dur)).J, speed = m.loop ? (m.travel || 0) / m.dur : 0, time = o.time ?? sec, ink = o.ink || '#22252b';
    let f = o.face ? o.face : R.face(p.face[0], p.face[1], clamp(p.k * 1.8 - .4, 0, 1));
    if (!o.face && m.loop && f.lidU > .5 && !f.eyeShape && (time % 3.4) < .13) f = { ...f, lidU: .05 };
    const near = m.fx.map(x => ({ ...x, d: (m.loop ? ((T - x.t) % 1 + 1) % 1 : T - x.t) * m.dur })).filter(x => x.d >= 0 && x.d < .5);
    const pos = at => (at === 'head' ? J.head : at === 'handB' ? J.handB : at === 'handF' && LEN[m.prop] ? R.add(J.handF, R.down(blade(m, p, J)), LEN[m.prop] * .8 * clamp(ch.totalH / 2.7, .9, 1.7)) : at === 'footF' ? [J.anF[0], max(0, J.anF[1] - .09)] : at === 'footB' ? [J.anB[0], max(0, J.anB[1] - .09)] : J.handF);
    /* 그림자: 높이 뜰수록 작고 옅게 */
    if (!o.noShadow) { const low = max(0, min(J.anF[1], J.anB[1], J.hip[1]) - .1), k = 1 / (1 + low * 1.1), x = lerp((J.anF[0] + J.anB[0]) / 2, J.hip[0], .5), w = max(.42, abs(J.anF[0] - J.anB[0]) * .55 + .34, ch.hip * .55 + .2); g.save(); g.globalAlpha *= .22 * k; ell(g, x, .03, w * k, .075 * k); fill(g, ink); g.restore(); }
    furniture(g, m, ch, J, ink, T);
    for (const x of near) if (x.kind === 'dust') { const q = x.d / .5, c = pos(x.at); g.save(); g.globalAlpha = (1 - q) * .75; g.fillStyle = o.dust || '#ffffff'; for (const s of [-1, 1, -.4]) { ell(g, c[0] + s * (.15 + q * .5) - speed * x.d, -.06 - q * .16 * (1.4 - abs(s)), .09 * (1 + q), .08 * (1 + q)); g.fill(); } g.restore(); }
    /* 휘두른 자국 */
    if (near.some(x => x.kind === 'slash' && x.d < .22)) {
      const foot = near.find(x => x.kind === 'slash').at === 'footF', N = 9, A = [], B = [];
      for (let i = 0; i < N; i++) { const s = state(m, ch, max(0, T - i * .013 / m.dur)), a = foot ? s.J.knF : s.J.handF, ang = blade(m, s.p, s.J), ln = (LEN[m.prop] || 0) * clamp(ch.totalH / 2.7, .9, 1.7), b = foot ? R.add(s.J.anF, [1, 0], ch.foot * .5) : R.add(a, R.down(ang), ln); A.push(V([lerp(a[0], b[0], .35), lerp(a[1], b[1], .35)])); B.push(V(b)); }
      const x = near.find(q => q.kind === 'slash').d; g.save(); g.globalAlpha = clamp(1 - x / .22, 0, 1) * .8; g.beginPath(); B.forEach(q => g.lineTo(...q)); for (let i = N - 1; i >= 0; i--) g.lineTo(lerp(A[i][0], B[i][0], i / N), lerp(A[i][1], B[i][1], i / N)); g.closePath(); fill(g, o.dust || '#ffffff'); g.restore();
    }
    const ps = clamp(ch.totalH / 2.7, .9, 1.7); /* 물건도 캐릭터 크기에 맞춘다 */
    const kind = m.prop, two = kind === 'bat', q = propAt(m, J, T), opt = { speed, ink, rot: p.rot, mouthOK: m.keys.some(k => k.reachF), farArmFront: J.riseB < .3 && (['box', 'barbell', 'bow'].includes(kind) || two || ['a-push', 'a-pull', 'a-climb-ladder', 'a-clap', 'a-cry'].includes(m.id)) };
    if (kind && LEN[kind]) opt.mid = () => tool(g, kind, V(J.handF), blade(m, p, J), ps);
    if (kind === 'bow') opt.behind = () => {}, opt.front = () => bow(g, J, p, m, T, ch);
    if (kind === 'box' && q) opt.mid = () => { g.save(); const hx = (J.handF[0] + J.handB[0]) / 2, c = q ? [q[0], q[1]] : [hx, J.handF[1]]; g.translate(c[0] + .18, min(-.31, -c[1] - .06)); g.rotate(clamp(J.a2, -10, 25) * .25 * D); rr(g, -.33, -.32, .66, .6, .05); fill(g, '#c08a4e'); g.fillStyle = '#e5b876'; g.fillRect(-.07, -.32, .14, .6); g.strokeStyle = '#7c5429'; g.lineWidth = .03; rr(g, -.33, -.32, .66, .6, .05); g.stroke(); g.restore(); };
    if (kind === 'barbell') { const c = [(J.handF[0] + J.handB[0]) / 2, (J.handF[1] + J.handB[1]) / 2]; opt.mid = () => { ell(g, c[0], -c[1], .28 * ps, .28 * ps); fill(g, '#c23b3b'); ell(g, c[0], -c[1], .2 * ps, .2 * ps); fill(g, '#8f2a2e'); ell(g, c[0], -c[1], .07 * ps, .07 * ps); fill(g, '#dfe4e8'); }; }
    const small = { cup() { g.rotate(-(p.reachF ? p.reachF[1] : 0) * clamp(20 - J.a3 * 3.2, 0, 75) * D); g.beginPath(); g.moveTo(-.09, -.13); g.lineTo(.09, -.13); g.lineTo(.07, .11); g.lineTo(-.07, .11); fill(g, '#fff'); g.fillStyle = '#5bb4d8'; g.fillRect(-.085, -.07, .17, .05); g.strokeStyle = '#22252b44'; g.lineWidth = .015; g.stroke(); }, bread() { ell(g, .02, 0, .16, .11, -.3); fill(g, '#d99a52'); g.strokeStyle = '#f4cf96'; g.lineWidth = .025; for (const s of [-.07, 0, .07]) { g.beginPath(); g.moveTo(s, -.06); g.lineTo(s + .04, .04); g.stroke(); } }, book() { g.rotate(-.2); rr(g, -.13, -.17, .26, .34, .02); fill(g, '#d2402f'); g.fillStyle = '#fff'; g.fillRect(-.07, -.1, .14, .05); }, phone() { rr(g, -.07, -.13, .14, .26, .03); fill(g, '#22252b'); } };
    if (small[kind] && q) opt.mid = () => { g.save(); g.translate(q[0] + max(0, ch.hand - .22) * 1.2, min(-.17 * ps, -q[1])); g.scale(ps, ps); small[kind](); g.restore(); };
    if (kind === 'rope') opt.behind = () => rope(g, J, T, ink, -1), opt.front = () => rope(g, J, T, ink, 1);
    if (PR[kind] && q) { const spin = (q[0] - J.hip[0]) * 3 + (m.loop ? time * 6 : T * m.dur * 5); opt[/hand/.test(ownerAt(m, T)) ? 'mid' : 'front'] = () => { if (q[1] < 3) { g.save(); g.globalAlpha = .16; ell(g, q[0], .03, PR[kind] * .9, .035); fill(g, ink); g.restore(); } ball(g, kind, q[0], -q[1] - PR[kind] * (ps - 1), spin, ps); }; }
    /* 땅 아래는 그리지 않는다 */ g.save(); g.beginPath(); g.rect(-9, -14, 24, 14.06); g.clip(); body(g, ch, J, L, f, time, opt); g.restore();
    for (const x of near) fxDraw(g, x, V(pos(x.at)), J, ch, ink);
    return { p, J, T, m, f };
  }
  const ownerAt = (m, t) => { const pp = m.propPath || []; let i = 0; while (i < pp.length - 1 && t >= pp[i + 1].t) i++; return (pp[i] && pp[i].at) || ''; };
  function rope(g, J, T, ink, side) { /* 한 번 뛸 때 한 바퀴. T .26에 머리 위, .74에 발밑 */
    if ((T > .26 && T < .74 ? 1 : -1) !== side) return;
    const a = V(J.handF), b = V(J.handB), w = (T - .26) * TAU, cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2, x = cx + sin(w) * 1.15, y = cos(w) > 0 ? cy - cos(w) * (cy + J.head[1] + .95) : cy - cos(w) * (-cy - .02), nx = cos(w) * .3, ny = sin(w) * .3;
    g.strokeStyle = '#e4572e'; g.lineWidth = .045; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(...a); g.bezierCurveTo(lerp(a[0], x, .75) - nx, lerp(a[1], y, .75) - ny, x - nx, y - ny, x, y); g.bezierCurveTo(x + nx, y + ny, lerp(b[0], x, .75) + nx, lerp(b[1], y, .75) + ny, ...b); g.stroke();
  }
  function bow(g, J, p, m, T, ch) {
    const h = J.handB, a = J.faB, pull = m.pull || [.2, .62], rel = m.release || pull[1], drawn = T >= pull[0] && T < rel, H = J.handF; g.save(); g.translate(h[0], -h[1]); g.rotate(-(a - 90) * D); g.strokeStyle = '#8a5a34'; g.lineWidth = .06; g.lineCap = 'round'; const k = drawn ? .16 : 0; g.beginPath(); g.moveTo(-.2 - k, -.62 + k * .3); g.quadraticCurveTo(.12, -.42, .06, 0); g.quadraticCurveTo(.12, .42, -.2 - k, .62 - k * .3); g.stroke(); g.restore();
    const c = cos((a - 90) * D), s = sin((a - 90) * D), W = (x, y) => [h[0] + x * c + y * s, -h[1] - x * s + y * c], U = W(-.2 - k, -.62 + k * .3), Q = W(-.2 - k, .62 - k * .3), n = drawn ? V(H) : W(-.2, 0); g.strokeStyle = '#f7f7f2'; g.lineWidth = .02; g.beginPath(); g.moveTo(...U); g.lineTo(...n); g.lineTo(...Q); g.stroke();
    const arrow = (x, y, ang) => { g.save(); g.translate(x, y); g.rotate(ang); g.strokeStyle = '#d9b27a'; g.lineWidth = .03; g.beginPath(); g.moveTo(0, 0); g.lineTo(.95, 0); g.stroke(); g.beginPath(); g.moveTo(1.08, 0); g.lineTo(.92, -.05); g.lineTo(.92, .05); fill(g, '#dfe6ea'); g.beginPath(); g.moveTo(0, 0); g.lineTo(-.08, -.07); g.lineTo(.12, 0); g.lineTo(-.08, .07); fill(g, '#e85d75'); g.restore(); };
    if (drawn) arrow(...n, Math.atan2(-h[1] - n[1], h[0] - n[0])); else if (T >= rel) { const d = (T - rel) * m.dur * 14; if (d < 5) arrow(h[0] - .4 + d, -h[1], 0); }
  }
  function furniture(g, m, ch, J, ink, T) {
    if (/^a-(sit|doze|stand-up)$/.test(m.id)) { const x = -.52, y = .37; g.fillStyle = '#7a5a45'; for (const q of [-.28, .24]) g.fillRect(x + q, -y, .07, y); rr(g, x - .36, -y - .05, .76, .1, .04); fill(g, '#a87c5c'); rr(g, x - .4, -y - .95, .09, .98, .04); fill(g, '#a87c5c'); }
    if (m.id === 'a-climb-ladder') { g.save(); g.beginPath(); g.rect(-3, -6, 6, 6.05); g.clip(); const s = .36 * T * 2; g.fillStyle = '#b98b5e'; g.fillRect(.36, -6, .09, 6.05); for (let i = -1; i < 18; i++) { const y = i * .36 - s % .36; rr(g, .24, -y - .03, .28, .06, .03); fill(g, '#d9b27a'); } g.restore(); }
    if (m.id === 'a-push') { const x = max(J.handF[0], J.handB[0]) + .06; rr(g, x, -1.25, 1.15, 1.25, .06); fill(g, '#8d97a3'); g.strokeStyle = '#6a7480'; g.lineWidth = .05; g.beginPath(); g.moveTo(x + .1, -1.14); g.lineTo(x + 1.05, -.1); g.moveTo(x + 1.05, -1.14); g.lineTo(x + .1, -.1); g.stroke(); }
    if (m.id === 'a-pull') { g.strokeStyle = '#d9b27a'; g.lineWidth = .05; g.lineCap = 'round'; g.beginPath(); g.moveTo(...V(J.handB)); g.lineTo(...V(J.handF)); g.lineTo(3.4, -.62); g.stroke(); }
    if (m.id === 'a-trip-fall') { ell(g, m.stone ?? .52, -.03, .13, .1); fill(g, '#8d97a3'); }
  }
  function fxDraw(g, x, c, J, ch, ink) {
    const q = x.d / .5, a = 1 - q; g.save(); g.lineCap = 'round';
    if (x.kind === 'hit' && x.d < .22) { const k = x.d / .22, r = .5 * R.EASE.out(k) + .12; g.translate(...c); g.globalAlpha = 1 - k * k; g.beginPath(); for (let i = 0; i < 16; i++) { const s = i % 2 ? r * .42 : r * (i % 4 ? .8 : 1), w = i * PI / 8 + .2; g.lineTo(cos(w) * s, sin(w) * s); } fill(g, '#ffd23f'); g.beginPath(); for (let i = 0; i < 16; i++) { const s = (i % 2 ? r * .42 : r) * .5, w = i * PI / 8 + .2; g.lineTo(cos(w) * s, sin(w) * s); } fill(g, '#fff'); }
    if (x.kind === 'spark' || x.kind === 'star') for (let i = 0; i < 5; i++) { const w = i * TAU / 5 - .6, d = .25 + q * .7; g.globalAlpha = a; star4(g, c[0] + cos(w) * d, c[1] + sin(w) * d, .13 * a + .03, i % 2 ? '#fff' : '#ffd23f'); }
    if (x.kind === 'sweat') for (const s of [-1, 0, 1]) { g.globalAlpha = a; drop(g, c[0] - ch.headW * .4 + s * .12 - q * .3, c[1] - ch.headH * .45 - q * .25 + abs(s) * .08, .05); }
    if (x.kind === 'splash') for (const s of [-1, 1]) { g.globalAlpha = a; drop(g, c[0] + s * (ch.headW * .4 + q * .4), c[1] - .1 + q * q * .8 - q * .3, .06); }
    if (x.kind === 'note') { g.globalAlpha = a; g.translate(c[0] + .1 + q * .2, c[1] - .25 - q * .5); g.strokeStyle = g.fillStyle = ink; g.lineWidth = .03; ell(g, 0, 0, .06, .045, -.3); g.fill(); g.beginPath(); g.moveTo(.055, 0); g.lineTo(.055, -.22); g.quadraticCurveTo(.14, -.18, .13, -.08); g.stroke(); }
    if (x.kind === 'heart') { g.globalAlpha = a; heart(g, c[0], c[1] - .3 - q * .5, .12); }
    g.restore();
  }
  /* 머리만 크게: 표정 보기 */
  function bust(g, ch, f, time, o = {}) { const p = { ...R.f0 }, C = colors(ch), id2 = ch.id, w = ch.headW / 2, h = ch.headH / 2; g.save(); g.rotate(f.tilt * D); const after = HEAD[ch.id](g, w, h, C, o.sway || 0, time); const br = faceDraw(g, ch, f, C, time); if (id2 === 'songhwa') br(); if (after) after(); if (id2 !== 'songhwa') br(); marks(g, f, w * (ch.id === 'songhwa' ? 1.5 : 1), h * (ch.id === 'songhwa' ? 1.8 : 1.12), time, o.ink || '#22252b'); g.restore(); }

  root.RigDraw = { scene, bust, state, colors };
  if (typeof module !== 'undefined') module.exports = root.RigDraw;
})(typeof window !== 'undefined' ? window : globalThis);
