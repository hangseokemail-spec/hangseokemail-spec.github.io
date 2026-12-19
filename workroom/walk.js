/* 작업실 걷기 도면 — 격자 A* (12/19 석스님 "도면을 잘 그려서 정해진 길로 … 기물 위를 통과하지 말고")
   walkmap.json(바닥 floor·막힌 기물 block, 지도 좌표 1152×864)을 cell px 칸으로 바꾸고, 8방향 A* → 시야 줄이기로 꺾인 점만 남긴다.
   브라우저(window.WALK)와 node(검사 도구 walkcheck.js) 둘 다에서 쓴다. 길 찾기는 목적지가 바뀔 때만 부른다(아이패드 성능). */
(function (root) {
  'use strict';
  function build(map, W, H) {
    const C = map.cell || 4, gw = Math.ceil((W || 1152) / C), gh = Math.ceil((H || 864) / C);
    const g = new Uint8Array(gw * gh);   // 1 = 걸을 수 있음
    const fill = (r, v) => {
      const [, x0, y0, x1, y1] = r;
      for (let y = Math.max(0, Math.floor(y0 / C)); y < Math.min(gh, Math.ceil(y1 / C)); y++)
        for (let x = Math.max(0, Math.floor(x0 / C)); x < Math.min(gw, Math.ceil(x1 / C)); x++) g[y * gw + x] = v;
    };
    for (const r of map.floor || []) fill(r, 1);
    for (const r of map.block || []) fill(r, 0);
    // 현관에서 이어진 바닥만 남김(가구 사이 작은 틈에 갇히지 않게)
    const seed = map.doors?.gate?.in;
    if (seed) {
      const keep = new Uint8Array(gw * gh), q = [];
      const s0 = Math.floor(seed[1] / C) * gw + Math.floor(seed[0] / C);
      if (g[s0]) { keep[s0] = 1; q.push(s0); }
      while (q.length) { const i = q.pop(), x = i % gw, y = i / gw | 0; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, ny = y + dy, j = ny * gw + nx; if (nx >= 0 && ny >= 0 && nx < gw && ny < gh && g[j] && !keep[j]) { keep[j] = 1; q.push(j); } } }
      g.set(keep);
    }
    return { C, gw, gh, g, map, f: new Float32Array(gw * gh), gs: new Float32Array(gw * gh), from: new Int32Array(gw * gh), seen: new Uint32Array(gw * gh), stamp: 0 };
  }
  const ok = (G, x, y) => x >= 0 && y >= 0 && x < G.gw && y < G.gh && G.g[y * G.gw + x] === 1;
  const cellOf = (G, p) => [Math.min(G.gw - 1, Math.max(0, Math.floor(p[0] / G.C))), Math.min(G.gh - 1, Math.max(0, Math.floor(p[1] / G.C)))];
  const mid = (G, x, y) => [x * G.C + G.C / 2, y * G.C + G.C / 2];
  const free = (G, p) => { const [x, y] = cellOf(G, p); return ok(G, x, y); };
  function nearest(G, p, maxR) {   // 막힌 칸(의자 위 등)이면 가장 가까운 빈 칸
    const [cx, cy] = cellOf(G, p);
    if (ok(G, cx, cy)) return [cx, cy];
    let best = null, bd = 1e9;
    for (let r = 1; r <= (maxR || 40); r++) {
      for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
        if (Math.max(Math.abs(dx), Math.abs(dy)) !== r || !ok(G, cx + dx, cy + dy)) continue;
        const d = dx * dx + dy * dy; if (d < bd) { bd = d; best = [cx + dx, cy + dy]; }
      }
      if (best) return best;
    }
    return null;
  }
  function line(G, a, b) {   // 두 칸 사이 직선이 빈 칸만 지나는가(발 폭 반 칸 여유)
    let [x0, y0] = a; const [x1, y1] = b;
    const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) * 2 || 1;
    for (let i = 0; i <= n; i++) {
      const x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n;
      if (!ok(G, Math.round(x), Math.round(y)) || !ok(G, Math.floor(x), Math.floor(y)) || !ok(G, Math.ceil(x), Math.ceil(y))) return false;
    }
    return true;
  }
  /* 칸 a → 칸 b A*. 대각선은 양옆 칸이 모두 비어야(모서리 긁지 않게). 결과 = 칸 목록 */
  function astar(G, a, b) {
    const W = G.gw, s = a[1] * W + a[0], t = b[1] * W + b[0];
    if (s === t) return [a];
    const st = ++G.stamp; const open = [s]; G.seen[s] = st; G.gs[s] = 0; G.from[s] = -1;
    const hx = b[0], hy = b[1], h = i => { const dx = Math.abs(i % W - hx), dy = Math.abs((i / W | 0) - hy); return Math.max(dx, dy) + 0.414 * Math.min(dx, dy); };
    G.f[s] = h(s);
    const closed = new Set();
    while (open.length) {
      let bi = 0; for (let i = 1; i < open.length; i++) if (G.f[open[i]] < G.f[open[bi]]) bi = i;
      const cur = open[bi]; open[bi] = open[open.length - 1]; open.pop();
      if (cur === t) break;
      closed.add(cur);
      const cx = cur % W, cy = cur / W | 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dy) continue;
        const nx = cx + dx, ny = cy + dy;
        if (!ok(G, nx, ny)) continue;
        if (dx && dy && (!ok(G, cx + dx, cy) || !ok(G, cx, cy + dy))) continue;
        const ni = ny * W + nx; if (closed.has(ni)) continue;
        const ng = G.gs[cur] + (dx && dy ? 1.414 : 1);
        if (G.seen[ni] === st && ng >= G.gs[ni]) continue;
        if (G.seen[ni] !== st) open.push(ni);
        G.seen[ni] = st; G.gs[ni] = ng; G.f[ni] = ng + h(ni); G.from[ni] = cur;
      }
    }
    if (G.seen[t] !== st) return null;
    const out = []; for (let i = t; i !== -1; i = G.from[i]) out.unshift([i % W, i / W | 0]);
    return out;
  }
  function smooth(G, cells) {   // 시야가 닿는 가장 먼 칸까지 건너뜀 → 꺾인 점만
    if (cells.length <= 2) return cells;
    const out = [cells[0]]; let i = 0;
    while (i < cells.length - 1) {
      let j = cells.length - 1;
      while (j > i + 1 && !line(G, cells[i], cells[j])) j--;
      out.push(cells[j]); i = j;
    }
    return out;
  }
  /* 점 p → 점 q 길(지도 좌표 점 목록, p 제외 q 포함). 막힌 칸 끝점(의자)은 가까운 빈 칸까지 걸어간 뒤 마지막 한 걸음 */
  function path(G, p, q) {
    const a = nearest(G, p), b = nearest(G, q);
    if (!a || !b) return [q];
    const cells = astar(G, a, b);
    if (!cells) return [q];
    const pts = smooth(G, cells).map(c => mid(G, c[0], c[1]));
    if (free(G, p) && pts.length > 1) pts.shift();   // 빈 바닥에서 출발하면 출발 칸 가운데는 건너뜀 — 의자 위(막힌 칸)에서 일어나면 가까운 빈 칸으로 먼저 한 걸음
    if (!pts.length || Math.hypot(pts[pts.length - 1][0] - q[0], pts[pts.length - 1][1] - q[1]) > 0.5) pts.push([q[0], q[1]]);
    return pts;
  }
  const API = { build, path, astar, smooth, nearest, free, cellOf, mid, line };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.WALK = API;
})(typeof window !== 'undefined' ? window : globalThis);
