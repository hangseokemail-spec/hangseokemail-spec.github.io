// 작업실 걷기 도면 검사(12/19 B 실행기) — 기물·벽 통과 0, 모든 자리·현관·우편실 바깥문이 서로 닿는지.
// 쓰는 법(저장소 맨 위): node core/b/results/20261220/workroom-walk/walkcheck.js [--dump 칸.json]
// wr.js의 ROOMS·PULL과 walkmap.json·walk.js를 그대로 읽어, 화면과 같은 규칙(자리 → 의자 뺀 자리 → A* → 의자 뺀 자리 → 자리)으로 길을 만든다.
// 검사: 첫 걸음(자리에서 일어남)·마지막 걸음(앉음)을 뺀 모든 구간이 걸을 수 있는 칸만 지나야 함. 끝 코드 1 = 문제 있음.
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../../../../..');
const W = require(path.join(ROOT, 'workroom/walk.js'));
const map = JSON.parse(fs.readFileSync(path.join(ROOT, 'workroom/walkmap.json'), 'utf8'));
const js = fs.readFileSync(path.join(ROOT, 'workroom/wr.js'), 'utf8');
const ROOMS = eval(js.match(/const ROOMS = (\[\n[\s\S]+?\n\]);/)[1]);
const PULL = eval('(' + js.match(/const PULL = (\{.+?\});/)[1] + ')');
const G = W.build(map, 1152, 864);
const spots = [];
for (const r of ROOMS) r.seats.forEach((s, i) => { const f = s[2] || 'S', P = f !== 'S' ? (s[6] || PULL[f] || [0, 0]) : [0, 0]; spots.push({ n: `${r.name} 자리${i}`, seat: [s[0], s[1]], app: [s[0] + P[0], s[1] + P[1]] }); });
for (const [k, d] of Object.entries(map.doors)) spots.push({ n: d.name, seat: d.out, app: d.in });
const HOP = 30;   // 자리(의자·소파)에서 이만큼 안의 막힌 칸은 앉고 일어나는 걸음으로 침(px)
const badPaths = []; let bad = 0, total = 0, unreach = 0; const segs = {};
const walkable = (x, y) => W.free(G, [x, y]);
for (const a of spots) for (const b of spots) {
  if (a === b) continue; total++;
  const pts = [a.seat, a.app, ...W.path(G, a.app, b.app), b.seat];
  if (!W.nearest(G, a.app) || !W.nearest(G, b.app)) { unreach++; continue; }
  // 길 전체를 1px마다 훑어, 앞(자리에서 일어남)·뒤(앉음)로 이어진 막힌 칸만 허용(각 HOP px 안), 가운데 막힌 칸은 통과
  const smp = [];
  for (let i = 0; i < pts.length - 1; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0))); for (let k = 0; k < n; k++) smp.push([x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n]); }
  smp.push(pts[pts.length - 1]);
  const A = pts[0], B = pts[pts.length - 1], dd = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);
  let hit = null;
  for (const q of smp) if (!walkable(...q) && dd(q, A) > HOP && dd(q, B) > HOP) { hit = q; break; }
  if (hit) { if (badPaths.length < 400) badPaths.push({ pts, hit, n: `${a.n} → ${b.n}` }); bad++; const key = hit.map(Math.round).join(','); (segs[key] = segs[key] || { n: 0, eg: `${a.n} → ${b.n}` }).n++; }
}
// 닿음: 모든 자리 접근점 칸이 현관에서 A*로 닿는가
const gate = W.nearest(G, map.doors.gate.in); const far = [];
for (const s of spots) { const c = W.nearest(G, s.app); if (!c || !W.astar(G, gate, c)) far.push(s.n); }
console.log(`길 ${total}개 · 기물·벽 통과 ${bad}개 · 현관에서 안 닿는 자리 ${far.length}곳${far.length ? ' (' + far.join(', ') + ')' : ''}`);
for (const [k, v] of Object.entries(segs).sort((a, b) => b[1].n - a[1].n).slice(0, 20)) console.log(`  막힌 칸 ${k} — 길 ${v.n}개 (예: ${v.eg})`);
const di = process.argv.indexOf('--dump');
if (di > 0) fs.writeFileSync(process.argv[di + 1], JSON.stringify({ C: G.C, gw: G.gw, gh: G.gh, g: Array.from(G.g), spots, bad: badPaths }));
process.exit(bad || far.length ? 1 : 0);
