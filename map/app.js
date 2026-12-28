/* 잠긴 자료를 받아 그림이 읽는 모양으로 바꾼다. 내용은 이 저장소에 없다. */
(() => {
const $ = s => document.querySelector(s);
function toMap(o) {
  const byId = {}, apps = o.nodes.filter(n => n.kind === 'app');
  const order = [...apps].sort((a, b) => a.stage - b.stage || (a.seq ?? a.no) - (b.seq ?? b.no));
  o.nodes.forEach(n => byId[n.id] = n); order.forEach((n, i) => n.idx = i);
  const ms = id => o.mats.map((m, i) => m[1] === id ? i : -1).filter(i => i >= 0), LIVE = ['답', '문', '회의'];
  const got = order.map(() => new Set());
  const list = order.map((n, i) => {
    const a = { n: n.short, v: n.vert, full: n.name, s: n.stage, no: n.no, id: n.id, does: n.q, one: n.one, now: n.now, calc: n.calc, weak: n.weak, judge: n.judge, changed: n.changed, pending: n.pending, url: n.url, all: n.weight.all, goal: n.weight.goal, end: n.id === 'acct' ? 1 : 0, in: [], from: [], cut: [] };
    o.edges.filter(e => e.t === n.id && !e.back).forEach(e => {
      const ok = e.st === 'ok' ? 1 : 0, f = byId[e.f];
      if (f.kind === 'mat' && (LIVE.includes(e.r) || e.r === '화면')) ms(e.f).forEach(m => { a.in.push([m, ok, e.r === '화면' ? 1 : 0, e.thin ? 1 : 0]); got[i].add(m); });
      else if (f.kind === 'app' && LIVE.includes(e.r) && f.idx < i) { const k = [...got[f.idx]]; if (k.length) a.from.push([f.idx, k, ok, e.thin ? 1 : 0]); k.forEach(m => got[i].add(m)); }
    });
    return a;
  });
  o.holes.forEach(h => {
    const n = byId[h.to], f = byId[h.f], ms = h.m && (h.m.length > 1 ? `${h.m[0] + 1}~${h.m[h.m.length - 1] + 1}` : h.m[0] + 1), sys = f && f.kind !== 'app';
    if (h.src) { h.app = `앱 ${n.no} ${n.short}`; h.s = `${h.src} → 앱 ${n.no}`; h.from = h.src; return; }
    h.app = `앱 ${n.no} ${n.short}`; h.s = `${ms ? '자료 ' + ms : sys ? f.name : '앱 ' + f.no} → 앱 ${n.no}`; h.from = ms ? '자료 ' + ms : sys ? f.name : `앱 ${f.no} ${f.short}`;
    if (h.m && !h.soft) h.m.forEach(m => list[n.idx].cut.push({ m, why: h.why, fix: h.fix }));
  });
  const mem = o.live.mem, val = { short: mem.short?.n, long: mem.long?.n, trials: mem.trials?.n, misses: mem.misses?.n };
  return { mats: o.mats.map(m => m[0]), stages: ['앱의 분석', '시장 방향', '고르기', '계좌'], apps: list, holes: o.holes, turn: o.turn, turnCut: [], rules: [], mems: o.mems.map(x => ({ ...x, v: val[x.key] })), memRule: { t: '매일 밤 11:30', who: '프로그램', rule: '되풀이되면 굳히고, 안 보이면 잊는다' }, test: o.test,
    x: { byId, edges: o.edges, life: o.life, seats: o.seats, rules: o.rules, matIds: o.mats.map(m => m[1]), dirs: o.dirs, order: o.order, history: o.history, feed: o.feed || [], evo: o.live.evo, plan: o.plan, macro: o.macro, mem, memuse: o.memuse, built: o.built, say: o.say, steps: o.steps, sig: o.sig, move: o.move, health: o.health, frame: o.frame } };
}
const show = o => { const c = o.nodes.find(n => n.id === 'acct'); if (/꺼짐/.test(c?.now?.a || '')) o.turn[2].t = '저절로 열기는 꺼짐'; o.turn[2].go = 'app:acct'; $('#gate').hidden = true; $('#app').hidden = false; window.MAP = toMap(o); window.drawMap(); };
const ask = t => { $('#app').hidden = true; $('#gate').hidden = false; $('#gmsg').textContent = t || ''; };
async function load() {
  if (window.FMAP) return show(window.FMAP);
  let r; try { r = await fetch('/api/radar/map', { cache: 'no-store' }); } catch { return ask('인터넷 연결을 확인하고 다시 열어 주세요.'); }
  if (r.status === 401) return ask();
  const j = await r.json().catch(() => null);
  if (!r.ok || !j?.map) return ask('노선도 자료를 받지 못했습니다. 잠시 뒤 다시 열어 주세요.');
  show({ ...j.map, health: j.health });
}
$('#gate').addEventListener('submit', async e => {
  e.preventDefault(); const b = $('#gate button'); b.disabled = true;
  try { const r = await fetch('/api/radar/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ pw: $('#pw').value }) }), j = await r.json().catch(() => ({})); if (r.ok) { $('#pw').value = ''; await load(); } else $('#gmsg').textContent = j.error || '비밀번호가 달라요'; }
  catch { $('#gmsg').textContent = '인터넷 연결을 확인하고 다시 눌러 주세요.'; }
  b.disabled = false;
});
load();
/* 열어 둔 화면도 1분마다 상태만 다시 읽는다. 노선도 자체가 새로 나왔으면 첫 화면을 볼 때만 새로 연다 */
let miss = 0;
async function beat() {
  if (window.FMAP || !window.MAPLIVE || $('#app').hidden || document.hidden) return;
  let j; try { const r = await fetch('/api/radar/map?only=health', { cache: 'no-store' }); if (r.status === 401) return ask(); j = r.ok ? await r.json() : null; } catch { j = null; }
  const b = j?.built || j?.map?.built;
  if (b && b !== window.MAP.x.built && !$('#sheet').open && ['', '#now'].includes(location.hash)) return location.reload();
  miss = j ? 0 : miss + 1;
  window.MAPLIVE(j ? j.health : undefined, miss > 1);
}
setInterval(beat, 6e4); document.addEventListener('visibilitychange', beat);
})();
