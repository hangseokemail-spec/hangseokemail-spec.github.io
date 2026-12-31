// 헌터 필드 점수판 API — 모든 사람의 점수를 모아 전장·급별 순위를 돌려준다.
// 실행: node server.js (환경 PORT=18300, DATA=/opt/city-monster/data). 바깥 패키지 없음.
// GET  /api/rank?field=castle|all&diff=easy|mid|hard|all&limit=20  → 이름+전장+급마다 최고 기록만
// POST /api/score {name,score,kills,field,room,diff,clear}        → {ok,rank}
// GET  /api/health
'use strict';
const http = require('http'), fs = require('fs'), path = require('path');
const PORT = +process.env.PORT || 18300, DATA = process.env.DATA || '/opt/city-monster/data', F = path.join(DATA, 'scores.json');
const FIELDS = new Set(['home', 'castle', 'forest', 'space', 'sky', 'volcano', 'cave', 'snow']), DIFFS = new Set(['easy', 'mid', 'hard']);
let db = { v: 1, scores: [] };
try { db = JSON.parse(fs.readFileSync(F, 'utf8')); if (!Array.isArray(db.scores)) db.scores = []; } catch (e) {}
let dirty = false;
function flush() { if (!dirty) return; dirty = false; try { fs.mkdirSync(DATA, { recursive: true }); const t = F + '.tmp'; fs.writeFileSync(t, JSON.stringify(db)); fs.renameSync(t, F); } catch (e) { console.error('save', e.message); } }
setInterval(flush, 3000);
for (const s of ['SIGTERM', 'SIGINT']) process.on(s, () => { flush(); process.exit(0); });
const hits = new Map();
function limited(ip) { const n = Date.now(), a = (hits.get(ip) || []).filter(t => n - t < 60000); a.push(n); hits.set(ip, a); return a.length > 12; }
setInterval(() => { const n = Date.now(); for (const [k, a] of hits) if (!a.some(t => n - t < 60000)) hits.delete(k); }, 60000);
const clean = (s, max) => String(s == null ? '' : s).replace(/[<>&"'`\\\u0000-\u001f]/g, '').trim().slice(0, max);
function send(res, code, obj) { res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }); res.end(JSON.stringify(obj)); }
function top(field, diff, limit) {
  const best = new Map();
  for (const r of db.scores) {
    if (field !== 'all' && r.field !== field) continue;
    if (diff !== 'all' && r.diff !== diff) continue;
    const k = r.name + '|' + r.field + '|' + r.diff, b = best.get(k);
    if (!b || r.score > b.score) best.set(k, r);
  }
  return [...best.values()].sort((a, b) => b.score - a.score || a.t - b.t).slice(0, limit);
}
const pub = r => ({ name: r.name, score: r.score, kills: r.kills, field: r.field, room: r.room, diff: r.diff, clear: !!r.clear, date: r.date });
http.createServer((req, res) => {
  let u; try { u = new URL(req.url, 'http://x'); } catch (e) { return send(res, 400, { ok: false }); }
  const ip = String(req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',')[0].trim();
  if (u.pathname === '/api/health') return send(res, 200, { ok: true, n: db.scores.length });
  if (u.pathname === '/api/rank' && req.method === 'GET') {
    const field = FIELDS.has(u.searchParams.get('field')) ? u.searchParams.get('field') : 'all';
    const diff = DIFFS.has(u.searchParams.get('diff')) ? u.searchParams.get('diff') : 'all';
    const limit = Math.max(1, Math.min(50, +u.searchParams.get('limit') || 20));
    return send(res, 200, { ok: true, list: top(field, diff, limit).map(pub), players: new Set(db.scores.map(r => r.name)).size });
  }
  if (u.pathname === '/api/score' && req.method === 'POST') {
    if (limited(ip)) return send(res, 429, { ok: false, why: 'too many' });
    let body = '';
    req.on('data', c => { body += c; if (body.length > 2000) req.destroy(); });
    req.on('end', () => {
      try {
        const j = JSON.parse(body);
        const r = { name: clean(j.name, 12), score: Math.floor(+j.score), kills: Math.floor(+j.kills) || 0, field: String(j.field), room: clean(j.room, 12),
          diff: String(j.diff || 'easy'), clear: !!j.clear, date: new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10), t: Date.now() };
        if (!r.name || !FIELDS.has(r.field) || !DIFFS.has(r.diff) || !(r.score > 0 && r.score < 1000000) || r.kills < 0 || r.kills > 3000) return send(res, 400, { ok: false });
        db.scores.push(r);
        if (db.scores.length > 30000) db.scores = db.scores.sort((a, b) => b.score - a.score).slice(0, 20000);
        dirty = true;
        const L = top(r.field, r.diff, 5000), i = L.findIndex(x => x.name === r.name);
        send(res, 200, { ok: true, rank: i >= 0 && L[i].score === r.score ? i + 1 : null, best: i >= 0 ? L[i].score : r.score, of: L.length });
      } catch (e) { send(res, 400, { ok: false }); }
    });
    return;
  }
  send(res, 404, { ok: false });
}).listen(PORT, '127.0.0.1', () => console.log('hunter rank api on', PORT));
