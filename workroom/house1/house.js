/* 작업실 집 house-1 엔진 — 아스트라 공간 확정 명세(core/agents/tasks/out/20261219-gpt-작업실-공간도면확정)를 그대로 코드로.
   좌표: 북서 원점, 동 +x, 남 +y, 위 +z(바닥 단위). 화면 = 평행 투영 X=x, Y=432+0.85(y−432)−√(1−0.85²)z.
   걷기: 4단위 칸, 발 둘레 5×5칸이 비어야 함, 현관 안쪽에서 이어진 칸만(문은 열 수 있다고 보고) — verify.mjs와 같은 규칙.
   문: 닫힘 → 여는 중 0.28초 → 열림 → 닫는 중 0.28초, 안쪽 사람·예약·문턱 사람이 있으면 열림, 0이 0.25초 이어지면 닫음.
   빛: 창마다 바닥 웅덩이(가구·의자에 가린 곳 뺌), 실내등은 일몰~다음 일출 사이 사람 있는 방만(거실은 비어도 은은).
   브라우저(window.HOUSE1)와 node(검사 check.mjs) 둘 다. 그리기는 index.html 쪽. */
(function (root) {
'use strict';
const TILT = 0.85, ZK = Math.sqrt(1 - TILT * TILT), R = Math.PI / 180;
const NRM = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] };
const SLIDE = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] };
const inR = (r, x, y) => x >= r[0] && x < r[2] && y >= r[1] && y < r[3];

function create(m, opt) {
  opt = opt || {};
  const C = m.cell, GW = m.size[0] / C, GH = m.size[1] / C, N = GW * GH, rr = m.clearance / C, O = m.projection.originY;
  const proj = (x, y, z) => [x, O + TILT * (y - O) - ZK * (z || 0)];
  const unproj = (X, Y) => [X, O + (Y - O) / TILT];
  const key = (x, y) => Math.floor(y / C) * GW + Math.floor(x / C);
  const fill = (a, b, v) => { for (let j = Math.floor(b[1] / C); j < Math.ceil(b[3] / C); j++) a.fill(v, j * GW + Math.floor(b[0] / C), j * GW + Math.ceil(b[2] / C)); };
  const H = {}; for (const [id, v] of Object.entries(m.blockOwnerHeight)) H[id] = v[1];
  const blocks = m.block.map(([id, x0, y0, x1, y1]) => ({ id, rect: [x0, y0, x1, y1], h: H[id] || 16, room: (m.blockOwnerHeight[id] || [])[0], chair: /\d$/.test(id) }));

  // ---- 걷기 칸(명세 3절 1·2) ----
  function grid(skip) {
    const raw = new Uint8Array(N), g = new Uint8Array(N);
    for (const [, ...b] of m.floor) fill(raw, b, 1);
    for (const b of blocks) if (b.id !== skip) fill(raw, b.rect, 0);
    for (const r of (opt && opt.garden) || []) fill(raw, r, 0);   // 정원 칸(화단·나무 밑동) = 막힘 — 꽃밭을 밟거나 나무를 지나가지 않게
    for (let y = rr; y < GH - rr; y++) for (let x = rr; x < GW - rr; x++) {
      const i = y * GW + x; if (!raw[i]) continue;
      let ok = 1;
      for (let j = -rr; j <= rr && ok; j++) for (let k = -rr; k <= rr; k++) if (!raw[i + j * GW + k]) { ok = 0; break; }
      g[i] = ok;
    }
    return { raw, g };
  }
  const { raw, g: free } = grid();
  const keep = new Uint8Array(N);
  { const s = key(...m.doors.gate.inside), q = [s]; keep[s] = 1; for (let n = 0; n < q.length; n++) for (const d of [-1, 1, -GW, GW]) { const i = q[n] + d; if (free[i] && !keep[i]) { keep[i] = 1; q.push(i); } } }
  const rectOf = id => { const f = m.floor.find(f => f[0] === id); return f ? f.slice(1) : null; };
  const cellsIn = (mask, r, v) => { for (let j = Math.floor(r[1] / C); j < Math.ceil(r[3] / C); j++) for (let i = Math.floor(r[0] / C); i < Math.ceil(r[2] / C); i++) mask[j * GW + i] = v; };
  // 일반인: 북쪽 마당길·북문 금지(명세 3절 4) / 배달원: 북쪽 마당길·북문·우편함 안만
  const person = keep.slice(); cellsIn(person, rectOf('northPath'), 0); cellsIn(person, m.doors.post.rect, 0);
  const courier = new Uint8Array(N); { const a = new Uint8Array(N); for (const id of ['northPath', 'post']) cellsIn(a, rectOf(id), 1); cellsIn(a, m.doors.post.rect, 1); for (let i = 0; i < N; i++) courier[i] = a[i] & free[i]; }
  const MASK = { person, courier };
  const doorAt = new Int16Array(N).fill(-1), DK = Object.keys(m.doors);
  DK.forEach((k, n) => cellsIn(doorAt, m.doors[k].rect, n));

  // ---- 구역(재실 집계, 명세: 문턱 중앙선을 넘는 순간 바뀜) ----
  const ZONES = m.floor.filter(f => !f[0].startsWith('door_'));
  function zoneAt(x, y) {
    for (const k of DK) { const d = m.doors[k], r = d.rect; if (inR(r, x, y)) {
      const vert = d.wall === 'E' || d.wall === 'W', mid = vert ? (r[0] + r[2]) / 2 : (r[1] + r[3]) / 2, v = vert ? x : y, iv = vert ? d.inside[0] : d.inside[1];
      return (v < mid) === (iv < mid) ? d.owner : d.zone;
    } }
    if (inR(m.foyer, x, y)) return 'foyer';
    for (const [id, ...r] of ZONES) if (inR(r, x, y)) return id;
    return 'out';
  }

  // ---- 길 찾기(명세 3절 3·4): 8방향 A*, 대각선은 양옆이 다 비었을 때만, 문 칸은 여는 비용, 줄일 때 스치는 칸 모두 검사 ----
  const gs = new Float64Array(N), from = new Int32Array(N), seen = new Uint32Array(N), shut = new Uint32Array(N); let stamp = 0;
  const S2 = Math.SQRT2, DOORCOST = 6;
  function nearest(mask, p, maxR) {
    const cx = Math.floor(p[0] / C), cy = Math.floor(p[1] / C);
    if (mask[cy * GW + cx]) return cy * GW + cx;
    for (let r = 1; r <= (maxR || 12); r++) { let best = -1, bd = 1e9;
      for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) { if (Math.max(Math.abs(dx), Math.abs(dy)) !== r) continue; const x = cx + dx, y = cy + dy; if (x < 0 || y < 0 || x >= GW || y >= GH || !mask[y * GW + x]) continue; const d = dx * dx + dy * dy; if (d < bd) { bd = d; best = y * GW + x; } }
      if (best >= 0) return best; }
    return -1;
  }
  function astar(mask, a, b) {
    const s = nearest(mask, a), t = nearest(mask, b); if (s < 0 || t < 0) return null;
    stamp++; const heap = [], tx = t % GW, ty = t / GW | 0;
    const hf = i => { const dx = Math.abs(i % GW - tx), dy = Math.abs((i / GW | 0) - ty); return Math.max(dx, dy) + (S2 - 1) * Math.min(dx, dy); };
    const push = (i, f) => { heap.push([f, i]); let n = heap.length - 1; while (n) { const p = (n - 1) >> 1; if (heap[p][0] <= heap[n][0]) break; [heap[p], heap[n]] = [heap[n], heap[p]]; n = p; } };
    const pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; let n = 0; for (;;) { const l = 2 * n + 1, r = l + 1; let k = n; if (l < heap.length && heap[l][0] < heap[k][0]) k = l; if (r < heap.length && heap[r][0] < heap[k][0]) k = r; if (k === n) break; [heap[k], heap[n]] = [heap[n], heap[k]]; n = k; } } return top; };
    seen[s] = stamp; gs[s] = 0; from[s] = -1; push(s, hf(s));
    while (heap.length) {
      const [, i] = pop(); if (shut[i] === stamp) continue; shut[i] = stamp;
      if (i === t) { const out = []; for (let n = t; n >= 0; n = from[n]) out.push(n); return out.reverse(); }
      const x = i % GW, y = i / GW | 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dy) continue; const nx = x + dx, ny = y + dy; if (nx < 0 || ny < 0 || nx >= GW || ny >= GH) continue;
        const j = ny * GW + nx; if (!mask[j]) continue;
        if (dx && dy && !(mask[y * GW + nx] && mask[ny * GW + x])) continue;
        const c = gs[i] + (dx && dy ? S2 : 1) + (doorAt[j] >= 0 && doorAt[i] < 0 ? DOORCOST : 0);
        if (seen[j] === stamp && c >= gs[j]) continue;
        seen[j] = stamp; gs[j] = c; from[j] = i; push(j, c + hf(j));
      }
    }
    return null;
  }
  function lineOK(mask, p, q) {   // 선분이 스치는 칸을 모두 검사(반 칸 간격으로 + 모서리 양옆)
    const dx = q[0] - p[0], dy = q[1] - p[1], n = Math.ceil(Math.hypot(dx, dy) / (C / 4)) || 1;
    let prev = -1;
    for (let i = 0; i <= n; i++) { const x = p[0] + dx * i / n, y = p[1] + dy * i / n, k = key(x, y); if (k === prev) continue;
      if (!mask[k]) return false;
      if (prev >= 0 && prev % GW !== k % GW && (prev / GW | 0) !== (k / GW | 0)) { if (!mask[(prev / GW | 0) * GW + k % GW] || !mask[(k / GW | 0) * GW + prev % GW]) return false; }
      prev = k; }
    return true;
  }
  const mid = i => [(i % GW) * C + C / 2, (i / GW | 0) * C + C / 2];
  function smooth(mask, pts) {
    if (pts.length < 3) return pts;
    const out = [pts[0]]; let a = 0;
    while (a < pts.length - 1) { let b = pts.length - 1; while (b > a + 1 && !lineOK(mask, pts[a], pts[b])) b--; out.push(pts[b]); a = b; }
    return out;
  }
  // 길 = 점 목록 [{x,y,door?:k,side:'near'|'far'}]. 문 앞·뒤 점은 지우지 않는다.
  function path(a, b, role) {
    const mask = MASK[role || 'person'], cells = astar(mask, a, b);
    if (!cells) return null;
    const legs = [], seq = []; let cur = null;
    let before = cells[0];
    for (const c of cells) { const d = doorAt[c]; if (d >= 0 && d !== cur) { const q = mid(before), dd = m.doors[DK[d]]; seq.push([d, doorAt[before] === d ? (Math.hypot(dd.inside[0] - a[0], dd.inside[1] - a[1]) < Math.hypot(dd.outside[0] - a[0], dd.outside[1] - a[1])) : zoneAt(q[0], q[1]) === dd.owner]); } if (d < 0) before = c; cur = d >= 0 ? d : null; }
    let p = a;
    const out = [];
    for (const [n, fromIn] of seq) {   // 문에 들어서기 직전 칸의 구역으로 안·밖을 정함(거리로 정하면 복도 끝에서 거꾸로 잡힘)
      const d = m.doors[DK[n]], near = fromIn ? d.inside : d.outside, far = fromIn ? d.outside : d.inside;
      legs.push([p, near]); out.push(null); legs.push(null); p = far;
      out.push({ door: DK[n], near, far });
    }
    legs.push([p, b]);
    const res = [];
    for (let i = 0; i < legs.length; i++) {
      const L = legs[i];
      if (!L) { const D = out[i]; if (res.length && res[res.length - 1].x === D.near[0] && res[res.length - 1].y === D.near[1]) res.pop(); res.push({ x: D.near[0], y: D.near[1], door: D.door, side: 'near' }, { x: D.far[0], y: D.far[1], door: D.door, side: 'far' }); continue; }
      const c2 = astar(mask, L[0], L[1]); if (!c2) return null;
      const pts = [L[0], ...c2.slice(1, -1).map(mid), L[1]];
      for (const q of smooth(mask, pts).slice(1)) if (!(res.length && res[res.length - 1].x === q[0] && res[res.length - 1].y === q[1])) res.push({ x: q[0], y: q[1] });
    }
    return res;
  }

  // ---- 문(명세 1절 문 규칙) ----
  const doors = {};
  for (const k of DK) doors[k] = { k, d: m.doors[k], open: 0, zeroT: 0, holder: null, queue: [], state: 'closed' };
  const OPEN_T = 0.28, CLOSE_WAIT = 0.25;
  function doorTick(dt, occ, onDoor) {
    for (const k of DK) {
      const D = doors[k], d = D.d;
      const inside = occ[d.owner] || 0, post = k === 'post' || k === 'D3' ? (occ.post || 0) : 0;
      const want = inside > 0 || post > 0 || D.queue.length > 0 || D.holder || (onDoor[k] || 0) > 0;
      if (want) { D.zeroT = 0; D.open = Math.min(1, D.open + dt / OPEN_T); }
      else { D.zeroT += dt; if (D.zeroT >= CLOSE_WAIT) D.open = Math.max(0, D.open - dt / OPEN_T); }
      D.state = D.open >= 1 ? 'open' : D.open <= 0 ? 'closed' : want ? 'opening' : 'closing';
    }
  }
  // 문 앞에 닿은 사람: 예약 → 다 열리고 내 차례면 true(퇴실 먼저, 그다음 도착순)
  function doorAsk(agent, k, exiting) {
    const D = doors[k];
    if (!D.queue.some(q => q.a === agent)) D.queue.push({ a: agent, exit: !!exiting, t: D.seq = (D.seq || 0) + 1 });
    if (D.holder && D.holder !== agent) return false;
    if (D.open < 1) return false;
    const first = D.queue.slice().sort((p, q) => (q.exit - p.exit) || (p.t - q.t))[0];
    if (first.a !== agent) return false;
    D.holder = agent; return true;
  }
  // 줄 서기: 예약만 하고 몇 번째인지(0 = 다음 차례). 통과 허락은 문 앞점에서 doorAsk로
  function doorRank(agent, k, exiting) {
    const D = doors[k]; let q = D.queue.find(q => q.a === agent);
    if (!q) D.queue.push(q = { a: agent, exit: !!exiting, t: D.seq = (D.seq || 0) + 1 });
    return D.queue.filter(o => o !== q && (o.exit - q.exit || q.t - o.t) > 0).length;
  }
  // 가장 가까운 걷는 칸(문턱이면 그 문 안쪽 점)
  function near(p) { const i = nearest(MASK.person, p, 40); if (i < 0) return null; return doorAt[i] >= 0 ? m.doors[DK[doorAt[i]]].inside.slice() : mid(i); }
  function doorDone(agent, k) { const D = doors[k]; if (D.holder === agent) D.holder = null; D.queue = D.queue.filter(q => q.a !== agent); }
  function doorDrop(agent) { for (const k of DK) { const D = doors[k]; if (D.holder !== agent) D.queue = D.queue.filter(q => q.a !== agent); } }   // 목적지 바뀜: 안 쓴 예약만 풂

  // ---- 해·달·조명 ----
  const W0 = root.WONJU || (typeof require === 'function' ? require('./sky.js') : null);
  // 그림 위쪽이 향하는 실제 방위(opt.top: 0 북, 180 남) — 해·달 방위각을 그림 기준으로 돌려 씀(창빛·그림자가 함께 맞음)
  const turn = opt.top || 0, W = !turn ? W0 : { ...W0, sky(ms) { const s = W0.sky(ms), t = b => ({ ...b, az: (b.az - turn + 360) % 360 }); return { sun: t(s.sun), moon: t(s.moon) }; } };
  const kstDay = ms => new Date(ms + 9 * 3600e3).toISOString().slice(0, 10);
  function night(ms) {   // 일몰 ~ 다음 일출 직전(출몰 계산 시각)
    const day = kstDay(ms), ev = W.eventsCached(day), sec = (ms - Date.parse(day + 'T00:00:00+09:00')) / 1000;
    const rise = ev[0], set = ev[1];
    return rise == null || set == null ? W.sky(ms).sun.el < -0.833 : sec < rise || sec >= set;
  }
  const fade = h => { const t = Math.min(1, Math.max(0, h / 5)); return t * t * (3 - 2 * t); };
  const WX = { clear: 1, cloud: 0.5, rain: 0.25, snow: 0.25 };
  const ROOMR = m.rooms;
  // 창빛 웅덩이: 칸마다 세기. 결과 {cells:[[x,y,a,room]], color, src}
  function pools(ms, wx, balOpen, gain) {
    const { sun, moon } = W.sky(ms), isN = night(ms), k = (WX[wx || 'clear'] ?? 1) * (gain ?? 1), out = [], tops = [], beams = [];
    const src = sun.el > 0 ? { b: sun, kind: 'sun' } : isN && moon.el > 0 ? { b: moon, kind: 'moon' } : null;
    if (!src) return { cells: out, tops, beams, kind: null, sun, moon, night: isN };
    const A = src.b.az * R, h = src.b.el * R, s = [Math.sin(A), -Math.cos(A)], u = [-s[0], -s[1]], th = Math.tan(h);
    const best = new Map();
    for (const w of m.windows) {
      const n = NRM[w.side], q = n[0] * s[0] + n[1] * s[1]; if (q <= 0) continue;
      let tr = 0.85; if (w.id === 'W11') tr = 0.85 * (1 - balOpen) + 0.85 * 0.85 * balOpen; if (w.id === 'W12') tr = 0.85 * (1 - balOpen) + balOpen;
      const I = src.kind === 'sun' ? 0.62 * tr * Math.sqrt(q) * Math.pow(Math.sin(h), 0.35) * fade(src.b.el) * k
        : 0.20 * tr * q * Math.pow(moon.f, 1.5) * Math.pow(Math.sin(h), 0.7) * fade(src.b.el) * k;
      if (I <= 0.005) continue;
      const [a, b] = w.ends, [z0, z1] = w.z, L0 = z0 / th, L1 = z1 / th;
      const poly = [[a[0] + u[0] * L0, a[1] + u[1] * L0], [b[0] + u[0] * L0, b[1] + u[1] * L0], [b[0] + u[0] * L1, b[1] + u[1] * L1], [a[0] + u[0] * L1, a[1] + u[1] * L1]];
      const rm = ROOMR[w.room].rect, far = p => Math.min(u[0] > 0 ? (rm[2] - p[0]) / u[0] : u[0] < 0 ? (rm[0] - p[0]) / u[0] : 1e9, u[1] > 0 ? (rm[3] - p[1]) / u[1] : u[1] < 0 ? (rm[1] - p[1]) / u[1] : 1e9);
      // 창에서 방 안으로 비껴 드는 햇살 기둥: 창 네 귀퉁이와, 그 광선이 바닥이나 맞은편 벽에 닿는 네 점 [x, y, z]
      const ray = (p, z) => { const L = Math.min(z / th, Math.max(0, far(p))); return [p[0] + u[0] * L, p[1] + u[1] * L, Math.max(0, z - L * th)]; };
      beams.push({ room: w.room, I, from: [[...a, z1], [...b, z1], [...b, z0], [...a, z0]], to: [ray(a, z1), ray(b, z1), ray(b, z0), ray(a, z0)] });
      // 햇빛이 닿는 가구 윗면
      for (const f of BR[w.room]) if (f.h < z1 && !f.chair) for (let y = f.rect[1] + C / 2; y < f.rect[3]; y += C) for (let x = f.rect[0] + C / 2; x < f.rect[2]; x += C) {
        const t = w.side === 'N' || w.side === 'S' ? (a[1] - y) / s[1] : (a[0] - x) / s[0], z = f.h + t * th, c = w.side === 'N' || w.side === 'S' ? x + s[0] * t : y + s[1] * t, e = w.side === 'N' || w.side === 'S' ? 0 : 1;
        if (t > 0 && z >= z0 && z <= z1 && c >= Math.min(a[e], b[e]) && c <= Math.max(a[e], b[e])) tops.push([x, y, I, f.h]); }
      const bx = [Math.max(rm[0], Math.min(...poly.map(p => p[0]))), Math.max(rm[1], Math.min(...poly.map(p => p[1]))), Math.min(rm[2], Math.max(...poly.map(p => p[0]))), Math.min(rm[3], Math.max(...poly.map(p => p[1])))];
      for (let y = Math.floor(bx[1] / C) * C; y < bx[3]; y += C) for (let x = Math.floor(bx[0] / C) * C; x < bx[2]; x += C) {
        const px = x + C / 2, py = y + C / 2; if (!inR(rm, px, py) || !inPoly(poly, px, py)) continue;
        if (blocked(px, py, s, th, w)) continue;
        const kk = py * 4096 + px, v = best.get(kk); if (!v || v[2] < I) best.set(kk, [px, py, I, w.room]);
      }
    }
    for (const v of best.values()) out.push(v);
    return { cells: out, tops, beams, kind: src.kind, sun, moon, night: isN, s, th };
  }
  const BR = {}, BRH = {}; for (const id of Object.keys(ROOMR)) { BR[id] = blocks.filter(b => b.room === id); BRH[id] = Math.max(0, ...BR[id].map(b => b.h)); }
  function blocked(px, py, s, th, w) {   // 바닥점에서 광원 쪽으로 거슬러 가며 더 높은 가구가 먼저 있으면 그늘
    const dist = w.side === 'N' ? (py - w.ends[0][1]) / -s[1] : w.side === 'S' ? (w.ends[0][1] - py) / s[1] : w.side === 'E' ? (w.ends[0][0] - px) / s[0] : (px - w.ends[0][0]) / -s[0];
    for (let r = 2; r < dist; r += 2) { const x = px + s[0] * r, y = py + s[1] * r, z = r * th;
      if (z > BRH[w.room]) return false;
      for (const b of BR[w.room]) if (b.h > z && inR(b.rect, x, y)) return true; }
    return false;
  }
  function inPoly(P, x, y) { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [xi, yi] = P[i], [xj, yj] = P[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; }
  // 실내등 목표 밝기(명세 5절 밤 조명)
  function lampTarget(ms, occ) { const n = night(ms), o = {}; for (const id of Object.keys(ROOMR)) o[id] = !n ? 0 : id === 'lounge' ? ((occ.lounge || 0) > 0 ? 0.45 : 0.18) : ((occ[id] || 0) > 0 ? 0.55 : 0); return o; }
  // 그림자(바닥 좌표): 높이 H인 점은 P + u·H/tan h
  function shadowVec(b) { if (b.el <= 0) return null; const A = b.az * R, th = Math.tan(b.el * R); return [-Math.sin(A) / th, Math.cos(A) / th]; }

  return { m, C, GW, GH, raw, proj, unproj, key, free, keep, MASK, blocks, zoneAt, path, astar, lineOK, doors, doorTick, doorAsk, doorRank, near, doorDone, doorDrop, DK, night, pools, lampTarget, shadowVec, kstDay, SLIDE, ZK, TILT, inR,
    counts: { free: free.reduce((s, v) => s + v, 0), connected: keep.reduce((s, v) => s + v, 0) } };
}
const api = { create };
if (typeof module === 'object' && module.exports) module.exports = api; else root.HOUSE1 = api;
})(typeof window !== 'undefined' ? window : globalThis);
