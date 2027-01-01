// 우르릉 사냥단 서버: 아이디·비밀번호, 한 판 기록, 영웅별 순위. 딸린 꾸러미 없음(Node 22 이상). 꼬옥! 이불공방 서버를 가져다 고쳤다
// PORT, DATA_DIR(기록 폴더, 웹에 드러나지 않는 곳), INSECURE=1(시험용 http), WWW(시험용으로 화면 파일도 내보낼 폴더)
'use strict';
const http = require('http'), crypto = require('crypto'), fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite');
const KS = require('./run.js');
const PORT = +process.env.PORT || 18410, DATA = process.env.DATA_DIR || path.join(__dirname, 'data'), WWW = process.env.WWW || '', SECURE = process.env.INSECURE !== '1', MAX_USERS = +process.env.MAX_USERS || 100;
fs.mkdirSync(DATA, { recursive: true, mode: 0o700 }); process.umask(0o077);
const db = new DatabaseSync(path.join(DATA, 'ururung.db'));
db.exec(`PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(uid INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, nkey TEXT NOT NULL UNIQUE, salt TEXT NOT NULL, pw TEXT NOT NULL, made INTEGER NOT NULL, last INTEGER NOT NULL, pick TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS devices(tok TEXT PRIMARY KEY, cur INTEGER, last INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS device_users(tok TEXT NOT NULL REFERENCES devices(tok) ON DELETE CASCADE, uid INTEGER NOT NULL REFERENCES users(uid) ON DELETE CASCADE, PRIMARY KEY(tok,uid));
CREATE TABLE IF NOT EXISTS plays(uid INTEGER NOT NULL REFERENCES users(uid) ON DELETE CASCADE, k TEXT NOT NULL, stage INTEGER NOT NULL, hero TEXT NOT NULL, score INTEGER NOT NULL, time REAL NOT NULL, grade TEXT NOT NULL, zones INTEGER NOT NULL, combo INTEGER NOT NULL, chains INTEGER NOT NULL, hurt INTEGER NOT NULL, perfects INTEGER NOT NULL, kills INTEGER NOT NULL, week INTEGER NOT NULL, ts INTEGER NOT NULL, PRIMARY KEY(uid,k));
CREATE INDEX IF NOT EXISTS plays_rank ON plays(stage,hero,week,score); CREATE INDEX IF NOT EXISTS plays_ts ON plays(ts);`);
// v0.7: 난이도 칸. 옛 기록은 지우지 않고 중(1)으로 둔다. 옮기기 앞에 사본을 하나 따로 남긴다(되돌리는 법은 SERVER.md)
if (!db.prepare('PRAGMA table_info(plays)').all().some(c => c.name === 'df')) { if (db.prepare('SELECT COUNT(*) n FROM plays').get().n) { const f = path.join(DATA, 'backup', 'before-v0.7.db'); fs.mkdirSync(path.dirname(f), { recursive: true }); if (!fs.existsSync(f)) db.exec(`VACUUM INTO '${f.replace(/'/g, "''")}'`); } db.exec('ALTER TABLE plays ADD COLUMN df INTEGER NOT NULL DEFAULT 1'); }
const Q = {}, sql = s => Q[s] || (Q[s] = db.prepare(s)), DAY = 864e5;
const { ymd, monday } = KS;
const sha = s => crypto.createHash('sha256').update(s).digest('hex'), scrypt = (pw, salt) => new Promise((ok, no) => crypto.scrypt(pw, salt, 32, (e, k) => e ? no(e) : ok(k)));
class Bad extends Error { constructor(code, msg) { super(msg); this.code = code; } }

// ---------- 너무 많이 두드리는 것 막기 ----------
const hits = new Map(); function count(key, max, ms, add = true) { const now = Date.now(); let h = hits.get(key); if (!h || h.end < now) hits.set(key, h = { n: 0, end: now + ms }); if (h.n >= max) throw new Bad(429, `조금 쉬었다가 ${Math.max(1, Math.ceil((h.end - now) / 6e4))}분 뒤에 다시 해 주세요`); if (add) h.n++; }
setInterval(() => { const n = Date.now(); for (const [k, h] of hits) if (h.end < n) hits.delete(k); }, 6e4).unref();
const ipOf = q => { const a = q.socket.remoteAddress || '?'; return /^(::ffff:)?127\.0\.0\.1$|^::1$/.test(a) ? String(q.headers['x-forwarded-for'] || a).split(',').pop().trim().slice(0, 64) : a; };

// ---------- 기기와 아이디 ----------
const COOKIE = 'ururung_s', YEAR = 34560000;
function device(q) { const m = new RegExp(`(?:^|;\\s*)${COOKIE}=([A-Za-z0-9_-]{43})`).exec(q.headers.cookie || ''); if (!m) return null; const d = sql('SELECT * FROM devices WHERE tok=?').get(sha(m[1])); if (!d) return null; if (Date.now() - d.last > YEAR * 1e3) { sql('DELETE FROM devices WHERE tok=?').run(d.tok); return null; } return Object.assign({ raw: m[1] }, d); }
const setCookie = (r, raw) => r.setHeader('Set-Cookie', `${COOKIE}=${raw}; Path=/; Max-Age=${YEAR}; HttpOnly; SameSite=Lax${SECURE ? '; Secure' : ''}`);
function remember(q, r, uid) { let d = device(q); if (!d) { const raw = crypto.randomBytes(32).toString('base64url'); d = { raw, tok: sha(raw) }; sql('INSERT INTO devices(tok,cur,last) VALUES(?,?,?)').run(d.tok, uid, Date.now()); } if (sql('SELECT COUNT(*) n FROM device_users WHERE tok=? AND uid<>?').get(d.tok, uid).n >= 8) throw new Bad(400, '한 기기에는 여덟 명까지예요. 쓰지 않는 아이디를 먼저 내보내 주세요'); sql('INSERT OR IGNORE INTO device_users VALUES(?,?)').run(d.tok, uid); sql('UPDATE devices SET cur=?,last=? WHERE tok=?').run(uid, Date.now(), d.tok); setCookie(r, d.raw); return d; }
const nameOf = v => String(v == null ? '' : v).normalize('NFC').replace(/\s+/g, ' ').trim(), keyOf = n => n.toLowerCase().replace(/ /g, '');
function checkName(n) { if (n.length < 2 || n.length > 10) throw new Bad(400, '아이디는 두 글자부터 열 글자까지예요'); if (!/^[가-힣a-zA-Z0-9 ]+$/.test(n)) throw new Bad(400, '아이디에는 한글, 영어, 숫자만 쓸 수 있어요'); if (/^\d[\d ]{6,}$/.test(n)) throw new Bad(400, '전화번호 말고 별명으로 지어 주세요'); }
const checkPw = p => { if (typeof p !== 'string' || p.length < 4 || p.length > 40) throw new Bad(400, '비밀번호는 네 글자 이상이에요'); };
const brief = u => ({ uid: u.uid, name: u.name });
function me(d) { const us = d ? sql('SELECT u.* FROM device_users x JOIN users u USING(uid) WHERE x.tok=? ORDER BY u.uid').all(d.tok) : [], c = d ? sql('SELECT cur FROM devices WHERE tok=?').get(d.tok) : null, cur = us.find(u => c && u.uid === c.cur) || null; return { ok: true, ururung: 1, users: us.map(brief), cur: cur && cur.uid, ...(cur ? { grow: grow(cur.uid), pick: JSON.parse(cur.pick) } : {}) }; }
const own = async (u, old) => { if (typeof old !== 'string' || old.length > 40) throw new Bad(400, '지금 비밀번호를 먼저 적어 주세요'); if (!crypto.timingSafeEqual(await scrypt(old, u.salt), Buffer.from(u.pw, 'hex'))) throw new Bad(403, '지금 비밀번호가 달라요'); };
const same = (q, u) => { const v = mine(q, u.uid).u; if (v.nkey !== u.nkey || v.salt !== u.salt || v.pw !== u.pw) throw new Bad(409, '아이디나 비밀번호가 방금 바뀌었어요. 다시 해 주세요'); };
// 레벨과 스테이지 기록은 저장해 두지 않고 한 판 기록에서 그때그때 센다. 그래서 어긋날 일이 없다
function grow(uid) { const s = KS.blank(); for (const r of sql('SELECT hero,stage,grade,zones,score,time,df FROM plays WHERE uid=? ORDER BY ts,k').all(uid)) KS.apply(s, r); return s; }
// 바꾸는 요청(POST)은 누구 것인지 꼭 적어야 한다. 보기만 할 때만 지금 고른 아이디로 대신한다
const tx = f => { db.exec('BEGIN IMMEDIATE'); try { const v = f(); db.exec('COMMIT'); return v; } catch (e) { db.exec('ROLLBACK'); throw e; } };
function mine(q, uid) { const d = device(q); if (!d) throw new Bad(401, '다시 들어와 주세요'); if (q.method !== 'POST') uid = Number(uid); if (!Number.isSafeInteger(uid) || uid < 1) { if (q.method === 'POST') throw new Bad(400, '누구 것인지 알 수 없어요. 다시 해 주세요'); uid = d.cur; } const u = sql('SELECT u.* FROM device_users x JOIN users u USING(uid) WHERE x.tok=? AND u.uid=?').get(d.tok, uid); if (!u) throw new Bad(401, '다시 들어와 주세요'); return { d, u }; }

// ---------- 순위: 영웅마다 따로, 점수 높은 차례나 빨리 깬 차례 ----------
// 하에서 깬 판은 상대가 느려 「빨리 깬 차례」에는 넣지 않는다
function rank(hero, by, week, stage) { const t = by === 'time'; return sql(`SELECT uid, name, score, time, grade, ts, df FROM (SELECT p.uid, u.name, p.score, p.time, p.grade, p.ts, p.df, ROW_NUMBER() OVER (PARTITION BY p.uid ORDER BY ${t ? 'p.time, p.score DESC' : 'p.score DESC, p.time'}, p.ts) n FROM plays p JOIN users u USING(uid) WHERE p.stage=?3 AND p.grade<>'Q' AND ${t ? 'p.df>0 AND ' : ''}p.hero=?1 AND (?2=0 OR p.week=?2)) WHERE n=1 ORDER BY ${t ? 'time, score DESC' : 'score DESC, time'}, ts`).all(hero, week, stage).map((r, i) => ({ no: i + 1, ...r })); }
// 모두 더한 점수: 영웅 셋과 스테이지마다 내 최고 점수를 더한 것
function total() { return sql("SELECT uid, u.name, SUM(b) score, COUNT(*) n FROM (SELECT uid, MAX(score) b FROM plays WHERE grade<>'Q' GROUP BY uid, hero, stage) JOIN users u USING(uid) GROUP BY uid ORDER BY score DESC, u.name").all().map((r, i) => ({ no: i + 1, ...r })); }

// ---------- 창구 ----------
const API = {
  'GET me': q => me(device(q)),
  async 'POST join'(q, r, b) {
    const ip = ipOf(q), name = nameOf(b.id); checkName(name); checkPw(b.pw); count('join:' + ip, 12, DAY, false); if (sql('SELECT COUNT(*) n FROM users').get().n >= MAX_USERS) throw new Bad(403, '지금은 새 아이디를 더 만들 수 없어요'); const dup = () => { if (sql('SELECT 1 FROM users WHERE nkey=?').get(keyOf(name))) throw new Bad(409, '벌써 있는 아이디예요. 다른 이름으로 지어 볼까요?'); }; dup();
    count('join:' + ip, 12, DAY); const salt = crypto.randomBytes(16).toString('hex'), pw = (await scrypt(b.pw, salt)).toString('hex'), now = Date.now(); return tx(() => { dup(); if (sql('SELECT COUNT(*) n FROM users').get().n >= MAX_USERS) throw new Bad(403, '지금은 새 아이디를 더 만들 수 없어요'); const t = device(q); if (t && sql('SELECT COUNT(*) n FROM device_users WHERE tok=?').get(t.tok).n >= 8) throw new Bad(400, '이 기기에는 여덟까지예요. 쓰지 않는 아이디를 먼저 내보내 주세요'); const uid = Number(sql('INSERT INTO users(name,nkey,salt,pw,made,last) VALUES(?,?,?,?,?,?)').run(name, keyOf(name), salt, pw, now, now).lastInsertRowid); return me(remember(q, r, uid)); });
  },
  async 'POST login'(q, r, b) {
    const ip = ipOf(q), nk = keyOf(nameOf(b.id)); if (!nk || typeof b.pw !== 'string' || b.pw.length > 40) throw new Bad(400, '아이디와 비밀번호를 적어 주세요'); count('lip:' + ip, 15, 9e5, false); count('lid:' + nk, 30, DAY, false);
    const u = sql('SELECT * FROM users WHERE nkey=?').get(nk), h = await scrypt(b.pw, u ? u.salt : '00'); if (!u || !crypto.timingSafeEqual(h, Buffer.from(u.pw, 'hex'))) { count('lip:' + ip, 15, 9e5); count('lid:' + nk, 30, DAY); throw new Bad(403, '아이디나 비밀번호가 달라요'); } return tx(() => { const v = sql('SELECT nkey,salt,pw FROM users WHERE uid=?').get(u.uid); if (!v || v.nkey !== nk || v.salt !== u.salt || v.pw !== u.pw) throw new Bad(403, '아이디나 비밀번호가 방금 바뀌었어요. 다시 적어 주세요'); hits.delete('lid:' + nk); return me(remember(q, r, u.uid)); });
  },
  'POST switch'(q, r, b) { const { d, u } = mine(q, b.uid); sql('UPDATE devices SET cur=?,last=? WHERE tok=?').run(u.uid, Date.now(), d.tok); setCookie(r, d.raw); return me(d); },
  'POST out'(q, r, b) { const { d, u } = mine(q, b.uid); sql('DELETE FROM device_users WHERE tok=? AND uid=?').run(d.tok, u.uid); sql('UPDATE devices SET cur=NULL WHERE tok=? AND cur=?').run(d.tok, u.uid); return me(d); },
  async 'POST name'(q, r, b) {
    const { d, u } = mine(q, b.uid), name = nameOf(b.id); checkName(name); count('name:' + u.uid, 10, 36e5); await own(u, b.old);
    return tx(() => { same(q, u); const o = sql('SELECT uid FROM users WHERE nkey=?').get(keyOf(name)); if (o && o.uid !== u.uid) throw new Bad(409, '벌써 있는 아이디예요. 다른 이름으로 지어 볼까요?'); sql('UPDATE users SET name=?,nkey=? WHERE uid=?').run(name, keyOf(name), u.uid); return me(d); });
  },
  // 아이디와 비밀번호는 지금 비밀번호(old)를 맞혀야 바꾼다. 비밀번호를 바꾸면 다른 기기에서는 나간다
  async 'POST pw'(q, r, b) {
    const { d, u } = mine(q, b.uid); checkPw(b.pw); count('pw:' + u.uid, 10, 36e5); await own(u, b.old);
    const salt = crypto.randomBytes(16).toString('hex'), pw = (await scrypt(b.pw, salt)).toString('hex');
    return tx(() => { same(q, u); sql('UPDATE users SET salt=?,pw=? WHERE uid=?').run(salt, pw, u.uid); sql('UPDATE devices SET cur=NULL WHERE cur=? AND tok<>?').run(u.uid, d.tok); sql('DELETE FROM device_users WHERE uid=? AND tok<>?').run(u.uid, d.tok); return { ok: true }; });
  },
  'POST save'(q, r, b) {
    const { d, u } = mine(q, b.uid), now = Date.now(); count('save:' + u.uid, 400, 36e5); setCookie(r, d.raw); const ps = (Array.isArray(b.plays) ? b.plays.slice(0, 60) : []).map(KS.play).filter(Boolean);
    db.exec('BEGIN IMMEDIATE'); try {
      for (const p of ps) { const ts = !p.ts || p.ts > now ? now : Math.max(p.ts, now - 30 * DAY); sql('INSERT OR IGNORE INTO plays(uid,k,stage,hero,score,time,grade,zones,combo,chains,hurt,perfects,kills,week,ts,df) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)').run(u.uid, p.k, p.stage, p.hero, p.score, p.time, p.grade, p.zones, p.combo, p.chains, p.hurt, p.perfects, p.kills, monday(ts), ts, p.df); }
      sql('UPDATE users SET last=? WHERE uid=?').run(now, u.uid); sql('UPDATE devices SET last=? WHERE tok=?').run(now, d.tok); db.exec('COMMIT');
    } catch (e) { db.exec('ROLLBACK'); throw e; } return { ok: true, uid: u.uid, took: ps.map(p => p.k), grow: grow(u.uid) };
  },
  'POST pick'(q, r, b) { const { u } = mine(q, b.uid); count('pick:' + u.uid, 300, 36e5); const pick = KS.pick(b.pick, grow(u.uid)); sql('UPDATE users SET pick=? WHERE uid=?').run(JSON.stringify(pick), u.uid); return { ok: true, pick }; },
  'GET rank'(q, r, b) { const { u } = mine(q, b.uid), h = KS.HEROES.includes(b.h) ? b.h : 'gaon', st = Math.min(KS.STAGES, Math.max(1, Math.floor(+b.s) || 1)), l = b.by === 'sum' ? total() : rank(h, b.by === 'time' ? 'time' : 'score', b.w === 'all' ? 0 : monday(Date.now()), st); return { ok: true, list: l.slice(0, 30), me: l.find(x => x.uid === u.uid) || null, n: l.length }; }
};
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2' };
const body = q => new Promise((ok, no) => { let n = 0; const a = []; q.on('data', c => { n += c.length; if (n > 3e5) { no(new Bad(413, '너무 커요')); q.destroy(); } else a.push(c); }); q.on('end', () => { try { const v = JSON.parse(Buffer.concat(a).toString() || '{}'); ok(v && typeof v === 'object' ? v : {}); } catch (e) { no(new Bad(400, '잘못된 요청이에요')); } }); q.on('error', no); });
const srv = http.createServer(async (q, r) => {
  let u; try { u = new URL(q.url, 'http://x'); } catch (e) { r.writeHead(400); return r.end(); } const m = /^\/api\/([a-z]+)$/.exec(u.pathname);
  const out = (c, o) => { r.writeHead(c, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' }); r.end(JSON.stringify(o)); };
  if (m) try {
    const f = Object.prototype.hasOwnProperty.call(API, q.method + ' ' + m[1]) && API[q.method + ' ' + m[1]]; if (!f) throw new Bad(404, '없는 창구예요'); count('ip:' + ipOf(q), 900, 6e5);
    if (q.method === 'POST') { if (!/^application\/json/.test(q.headers['content-type'] || '')) throw new Bad(415, '잘못된 요청이에요'); const o = q.headers.origin; if (o && o.replace(/^https?:\/\//, '') !== q.headers.host) throw new Bad(403, '잘못된 요청이에요'); }
    return out(200, await f(q, r, q.method === 'POST' ? await body(q) : Object.fromEntries(u.searchParams)));
  } catch (e) { if (!(e instanceof Bad)) console.error(new Date().toISOString(), m[1], e.message); return out(e instanceof Bad ? e.code : 500, { ok: false, msg: e instanceof Bad ? e.message : '잠깐 문제가 생겼어요. 다시 해 주세요' }); }
  if (u.pathname === '/health') return out(200, { ok: true });
  if (WWW) { let name; try { name = decodeURIComponent(u.pathname); } catch { r.writeHead(400); return r.end(); } const f = path.join(WWW, path.normalize(name).replace(/\/$/, '/index.html')); if (f.startsWith(WWW)) return fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-cache' }); r.end(d); }); }
  r.writeHead(404); r.end();
});
// 하루 한 번 사본을 만들어 14일치를 둔다
function backup() { const dir = path.join(DATA, 'backup'), f = path.join(dir, `ururung-${ymd(Date.now())}.db`); fs.mkdirSync(dir, { recursive: true }); if (!fs.existsSync(f)) db.exec(`VACUUM INTO '${f.replace(/'/g, "''")}'`); for (const x of fs.readdirSync(dir).filter(n => /^ururung-\d+\.db$/.test(n)).sort().slice(0, -14)) fs.unlinkSync(path.join(dir, x)); }
srv.requestTimeout = 3e4; srv.listen(PORT, '127.0.0.1', () => console.log('우르릉 서버', PORT)); const b = () => { try { backup(); } catch (e) { console.error('사본', e.message); } }; b(); setInterval(b, 36e5).unref(); process.on('SIGTERM', () => { srv.close(() => { db.close(); process.exit(0); }); setTimeout(() => process.exit(0), 3000).unref(); });
