// 실적 레이더 정답표 검사 — 자바스크립트 엔진(브라우저와 같은 쪽). 12/20 a-takeover, 석스님 "1,2번만 넣자".
// 파이썬 check.py와 같은 golden.json·같은 규칙. 글자 만들기(f0·pct)는 각 화면 radar/v3/c/<티커>.html 안의 함수를 그대로 꺼내 씀 —
// 화면이 실제로 그리는 글자와 빌드(파이썬)가 써 둔 글자가 같은지 본다.
// 기법 출처: OpenTick(https://github.com/RitOnchain/opentick, MIT, © RitOnchain) web/engine.test.mjs — 방식만 빌림, 코드 안 가져옴.
//   node core/radar/golden/check.mjs <허브 폴더>   → 표준 출력에 결과 JSON 한 줄
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const hub = path.resolve(process.argv[2] || '.');
const G = JSON.parse(fs.readFileSync(path.join(HERE, 'golden.json'), 'utf8'));
const tol = G.tol;
const r1 = v => Math.round(v * 10) / 10;

function pageParts(file) {
  const s = fs.readFileSync(file, 'utf8');
  const m = s.match(/const D=(\{.*?\});\n/s);
  if (!m) return null;
  const D = JSON.parse(m[1]);
  // 화면 스크립트의 f0·pct 정의 한 문장을 그대로 꺼냄(없으면 이 엔진은 그 회사 kt를 못 봄 → 결과에 표시)
  const f = s.match(/const f0=v=>.*?pct=v=>[^;]*;/s);
  let fmt = null;
  if (f) fmt = new Function(f[0] + ' return {f0, pct};')();
  return { D, fmt };
}

function checks(D, H, fmt) {
  const t = D.t, Q = D.Q || [], U = D.U || '억 달러', out = [];
  const add = (rule, key, ok, got, want) => out.push({ t, rule, key, ok: !!ok, got, want });
  const by = Object.fromEntries(Q.map(q => [q.fq, q]));
  for (const a of G.anchors || []) {
    if (a.t !== t) continue;
    const q = by[a.fq];
    add('anchor', a.fq, q && q.rev != null && Math.abs(q.rev - a.rev) < 0.051, q ? q.rev : null, a.rev);
  }
  for (const d of G.defs || []) {   // 매출 정의를 정한 회사(12/20 NEE·TTE)
    if (d.t !== t) continue;
    const q = by[d.fq], sn = String(D.src_note || '');
    add('rdef', d.fq, sn.includes(d.has) && q && q.yoy != null && Math.abs(q.yoy - d.yoy) < 0.051, [sn.slice(0, 30), q ? q.yoy : null], [d.has, d.yoy]);
  }
  Q.forEach((q, i) => {
    if (i >= 4 && q.yoy != null && q.rev != null && Q[i - 4].rev) {
      const a = q.rev, b = Q[i - 4].rev, w = r1((a / b - 1) * 100);
      const lim = Math.max(0.15, 100 * ((Math.abs(a) + 0.05) / Math.max(Math.abs(b) - 0.05, 1e-9) - Math.abs(a) / Math.abs(b))) + 0.1;
      const lim2 = lim + ((q.yfq || Q[i - 4].yfq) ? 1.0 : 0);   // 한쪽이 Yahoo로 채운 분기
      add('yoy', q.fq, Math.abs(q.yoy - w) <= lim2, q.yoy, w);
    }
    if (q.fcf != null && q.ocf != null && q.capex != null) {
      const w = r1(q.ocf - q.capex);
      add('fcf', q.fq, Math.abs(q.fcf - w) <= tol.fcf, q.fcf, w);
    }
  });
  const iso = v => /^\d{4}-\d\d-\d\d$/.test(String(v || ''));
  const days = (a, b) => Math.round((Date.parse(b + 'T00:00:00Z') - Date.parse(a + 'T00:00:00Z')) / 86400000);
  const ends = Q.filter(q => iso(q.end)).map(q => [q.fq, q.end]);
  for (let i = 1; i < ends.length; i++) { const g = days(ends[i - 1][1], ends[i][1]); add('seq', ends[i][0], g >= 75 && g <= 115, g, '75~115일'); }
  const cd = String(D.call_date || '');
  if (ends.length && iso(cd) && Q.slice(-1).some(q => !/^\d{4}-/.test(String(q.end || '')))) {
    const lag = days(ends[ends.length - 1][1], cd); add('seq', 'last-closed', lag <= 200, lag, '콜 날짜 200일 안');
  }
  const kt = (D.kt || [''])[0] || '';
  const last = Q.length ? Q[Q.length - 1] : null;
  if (last && last.rev != null && kt.startsWith('매출 ')) {
    if (!fmt) add('kt', last.fq, false, kt.slice(0, 40), '화면 스크립트에서 f0·pct를 못 찾음');
    else {
      const w = last.yoy != null ? `매출 ${fmt.f0(last.rev)}${U}, 1년 전보다 ${fmt.pct(last.yoy)}` : `매출 ${fmt.f0(last.rev)}${U}`;
      add('kt', last.fq, kt.startsWith(w), kt.slice(0, w.length + 4), w);
    }
  }
  if (H && U === '억 달러' && last && H.fq === last.fq) {
    const n = H.numbers || {};
    if (n.revenue != null && last.rev != null) add('handoff', 'revenue', Math.abs(n.revenue / 100 - last.rev) <= tol.rev_handoff, last.rev, r1(n.revenue / 100));
    if (n.rev_yoy != null && last.yoy != null) add('handoff', 'rev_yoy', Math.abs(n.rev_yoy - last.yoy) <= 0.051, last.yoy, n.rev_yoy);
  }
  for (const k of D.kpi || []) {
    if (k.id === 'g' && k.ser && k.ser.length >= 2) {
      const m = (k.sub || '').match(/\(([+\-−]?\d+(?:\.\d+)?)%\)/);
      const cur = k.ser[k.ser.length - 2][1], nxt = k.ser[k.ser.length - 1][1];
      if (m && cur) {
        const w = r1((nxt / cur - 1) * 100), got = parseFloat(m[1].replace('−', '-'));
        add('guide', k.ser[k.ser.length - 1][0], Math.abs(got - w) <= tol.guide_pp, got, w);
      }
    }
  }
  return out;
}

const hand = {};
try {
  for (const it of JSON.parse(fs.readFileSync(path.join(hub, 'radar', 'handoff.json'), 'utf8')).items || []) hand[it.t] = it;
} catch (e) { /* 묶음이 없으면 handoff 규칙만 빠짐 — 파이썬 쪽과 같게 */ }
const dir = path.join(hub, 'radar', 'v3', 'c');
const res = [];
for (const f of fs.readdirSync(dir).filter(x => x.endsWith('.html')).sort()) {
  const p = pageParts(path.join(dir, f));
  if (p) res.push(...checks(p.D, hand[p.D.t], p.fmt));
}
process.stdout.write(JSON.stringify(res) + '\n');
