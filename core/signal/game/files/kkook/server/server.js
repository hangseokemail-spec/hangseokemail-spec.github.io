// 꼬옥! 이불공방 서버: 아이디·비밀번호, 진행 저장, 랭킹, 함께 짜는 이불. 딸린 꾸러미 없음(Node 22 이상)
// PORT, DATA_DIR(기록 폴더, 웹에 드러나지 않는 곳), INSECURE=1(시험용 http), WWW(시험용으로 화면 파일도 내보낼 폴더)
'use strict';
const http = require('http'), crypto = require('crypto'), fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite');
const savePath = [path.join(__dirname, 'save.js'), path.join(__dirname, '../game/js/save.js'), path.join(__dirname, '../app/js/save.js')].find(f => fs.existsSync(f)), KS = require(savePath);
const PORT = +process.env.PORT || 18400, DATA = process.env.DATA_DIR || path.join(__dirname, 'data'), WWW = process.env.WWW || '', SECURE = process.env.INSECURE !== '1', MAX_USERS = +process.env.MAX_USERS || 100;
fs.mkdirSync(DATA, { recursive: true, mode: 0o700 }); process.umask(0o077);
const db = new DatabaseSync(path.join(DATA, 'kkook.db'));
db.exec(`PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(uid INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, nkey TEXT NOT NULL UNIQUE, salt TEXT NOT NULL, pw TEXT NOT NULL, made INTEGER NOT NULL, last INTEGER NOT NULL, seen INTEGER NOT NULL DEFAULT 0, save TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS devices(tok TEXT PRIMARY KEY, cur INTEGER, last INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS device_users(tok TEXT NOT NULL REFERENCES devices(tok) ON DELETE CASCADE, uid INTEGER NOT NULL REFERENCES users(uid) ON DELETE CASCADE, PRIMARY KEY(tok,uid));
CREATE TABLE IF NOT EXISTS plays(uid INTEGER NOT NULL REFERENCES users(uid) ON DELETE CASCADE, k TEXT NOT NULL, mode TEXT NOT NULL, score INTEGER NOT NULL, rows INTEGER NOT NULL, multi INTEGER NOT NULL, combo INTEGER NOT NULL, stage INTEGER NOT NULL, stars INTEGER NOT NULL, day INTEGER NOT NULL, week INTEGER NOT NULL, ts INTEGER NOT NULL, log TEXT, PRIMARY KEY(uid,k));
CREATE INDEX IF NOT EXISTS plays_rank ON plays(mode,week,score); CREATE INDEX IF NOT EXISTS plays_ts ON plays(ts);`);
const Q = {}, sql = s => Q[s] || (Q[s] = db.prepare(s)), DAY = 864e5;
const { ymd, monday } = KS;
const sha = s => crypto.createHash('sha256').update(s).digest('hex'), scrypt = (pw, salt) => new Promise((ok, no) => crypto.scrypt(pw, salt, 32, (e, k) => e ? no(e) : ok(k)));
class Bad extends Error { constructor(code, msg) { super(msg); this.code = code; } }

// ---------- 너무 많이 두드리는 것 막기 ----------
const hits = new Map(); function count(key, max, ms, add = true) { const now = Date.now(); let h = hits.get(key); if (!h || h.end < now) hits.set(key, h = { n: 0, end: now + ms }); if (h.n >= max) throw new Bad(429, `조금 쉬었다가 ${Math.max(1, Math.ceil((h.end - now) / 6e4))}분 뒤에 다시 해 주세요`); if (add) h.n++; }
setInterval(() => { const n = Date.now(); for (const [k, h] of hits) if (h.end < n) hits.delete(k); }, 6e4).unref();
const ipOf = q => { const a = q.socket.remoteAddress || '?'; return /^(::ffff:)?127\.0\.0\.1$|^::1$/.test(a) ? String(q.headers['x-forwarded-for'] || a).split(',').pop().trim().slice(0, 64) : a; };

// ---------- 기기와 아이디 ----------
const COOKIE = 'kkook_s', YEAR = 34560000;
function device(q) { const m = new RegExp(`(?:^|;\\s*)${COOKIE}=([A-Za-z0-9_-]{43})`).exec(q.headers.cookie || ''); if (!m) return null; const d = sql('SELECT * FROM devices WHERE tok=?').get(sha(m[1])); if (!d) return null; if (Date.now() - d.last > YEAR * 1e3) { sql('DELETE FROM devices WHERE tok=?').run(d.tok); return null; } return Object.assign({ raw: m[1] }, d); }
const setCookie = (r, raw) => r.setHeader('Set-Cookie', `${COOKIE}=${raw}; Path=/; Max-Age=${YEAR}; HttpOnly; SameSite=Lax${SECURE ? '; Secure' : ''}`);
function remember(q, r, uid) { let d = device(q); if (!d) { const raw = crypto.randomBytes(32).toString('base64url'); d = { raw, tok: sha(raw) }; sql('INSERT INTO devices(tok,cur,last) VALUES(?,?,?)').run(d.tok, uid, Date.now()); } if (sql('SELECT COUNT(*) n FROM device_users WHERE tok=? AND uid<>?').get(d.tok, uid).n >= 8) throw new Bad(400, '한 기기에는 여덟 명까지예요. 쓰지 않는 아이디를 먼저 내보내 주세요'); sql('INSERT OR IGNORE INTO device_users VALUES(?,?)').run(d.tok, uid); sql('UPDATE devices SET cur=?,last=? WHERE tok=?').run(uid, Date.now(), d.tok); setCookie(r, d.raw); return d; }
const nameOf = v => String(v == null ? '' : v).normalize('NFC').replace(/\s+/g, ' ').trim(), keyOf = n => n.toLowerCase().replace(/ /g, '');
function checkName(n) { if (n.length < 2 || n.length > 10) throw new Bad(400, '아이디는 두 글자부터 열 글자까지예요'); if (!/^[가-힣a-zA-Z0-9 ]+$/.test(n)) throw new Bad(400, '아이디에는 한글, 영어, 숫자만 쓸 수 있어요'); if (/^\d[\d ]{6,}$/.test(n)) throw new Bad(400, '전화번호 말고 별명으로 지어 주세요'); }
const checkPw = p => { if (typeof p !== 'string' || p.length < 4 || p.length > 40) throw new Bad(400, '비밀번호는 네 글자 이상이에요'); };
const brief = u => { const s = JSON.parse(u.save); return { uid: u.uid, name: u.name, hero: s.hero, at: s.at, stars: Object.values(s.stars).reduce((a, b) => a + b, 0) }; };
function me(d) { const us = d ? sql('SELECT u.* FROM device_users x JOIN users u USING(uid) WHERE x.tok=? ORDER BY u.uid').all(d.tok) : [], c = d ? sql('SELECT cur FROM devices WHERE tok=?').get(d.tok) : null, cur = us.find(u => c && u.uid === c.cur) || null; return { ok: true, kkook: 1, users: us.map(brief), cur: cur && cur.uid, save: cur && JSON.parse(cur.save) }; }
function mine(q, uid) { const d = device(q); if (!d) throw new Bad(401, '다시 들어와 주세요'); uid = +uid || d.cur; const u = sql('SELECT u.* FROM device_users x JOIN users u USING(uid) WHERE x.tok=? AND u.uid=?').get(d.tok, uid); if (!u) throw new Bad(401, '다시 들어와 주세요'); return { d, u }; }

// ---------- 랭킹과 함께 짜는 이불 ----------
const GOAL = 200;                                   // 이불 한 채에 드는 줄
const rank = (mode, week, day) => sql(`SELECT p.uid, u.name, u.save, MAX(p.score) score, MIN(p.ts) ts FROM plays p JOIN users u USING(uid) JOIN (SELECT uid, MAX(score) s FROM plays WHERE mode=?1 AND (?2=0 OR week=?2) AND (?3=0 OR day=?3) GROUP BY uid) b ON b.uid=p.uid AND b.s=p.score WHERE p.mode=?1 AND (?2=0 OR p.week=?2) AND (?3=0 OR p.day=?3) AND p.score>0 GROUP BY p.uid ORDER BY score DESC, ts`).all(mode, week, day).map((r, i) => ({ no: i + 1, uid: r.uid, name: r.name, hero: JSON.parse(r.save).hero, score: r.score, ts: r.ts }));
function quilt(week) { const by = sql('SELECT p.uid, u.name, SUM(p.rows) n FROM plays p JOIN users u USING(uid) WHERE p.week=? GROUP BY p.uid HAVING n>0 ORDER BY MIN(p.ts)').all(week).map(r => ({ ...r })), n = by.reduce((a, r) => a + r.n, 0); return { goal: GOAL, rows: n, done: Math.floor(n / GOAL), by }; }
// 내가 마지막으로 본 뒤에 나를 앞지른 사람
function news(u, week) { const out = []; for (const mode of ['race', 'endless']) { const my = sql('SELECT MAX(score) s FROM plays WHERE uid=? AND mode=? AND week=?').get(u.uid, mode, week).s; if (!my) continue; const x = sql('SELECT p.uid, u.name, MAX(p.score) score, MIN(p.ts) ts FROM plays p JOIN users u USING(uid) WHERE p.mode=? AND p.week=? AND p.uid<>? AND p.score>? GROUP BY p.uid HAVING MIN(p.ts)>? ORDER BY score LIMIT 1').get(mode, week, u.uid, my, u.seen); if (x) out.push({ mode, uid: x.uid, name: x.name, score: x.score, my }); } return out; }

// ---------- 창구 ----------
const API = {
  'GET me': q => me(device(q)),
  async 'POST join'(q, r, b) {
    const ip = ipOf(q), name = nameOf(b.id); checkName(name); checkPw(b.pw); count('join:' + ip, 12, DAY, false); if (sql('SELECT COUNT(*) n FROM users').get().n >= MAX_USERS) throw new Bad(403, '지금은 새 아이디를 더 만들 수 없어요'); const dup = () => { if (sql('SELECT 1 FROM users WHERE nkey=?').get(keyOf(name))) throw new Bad(409, '벌써 있는 아이디예요. 다른 이름으로 지어 볼까요?'); }; dup();
    count('join:' + ip, 12, DAY); const salt = crypto.randomBytes(16).toString('hex'), pw = (await scrypt(b.pw, salt)).toString('hex'), now = Date.now(); dup(); const uid = Number(sql('INSERT INTO users(name,nkey,salt,pw,made,last,seen,save) VALUES(?,?,?,?,?,?,?,?)').run(name, keyOf(name), salt, pw, now, now, now, JSON.stringify(KS.blank())).lastInsertRowid); return me(remember(q, r, uid));
  },
  async 'POST login'(q, r, b) {
    const ip = ipOf(q), nk = keyOf(nameOf(b.id)); if (!nk || typeof b.pw !== 'string' || b.pw.length > 40) throw new Bad(400, '아이디와 비밀번호를 적어 주세요'); count('lip:' + ip, 15, 9e5, false); count('lid:' + nk, 30, DAY, false);
    const u = sql('SELECT * FROM users WHERE nkey=?').get(nk), h = await scrypt(b.pw, u ? u.salt : '00'); if (!u || !crypto.timingSafeEqual(h, Buffer.from(u.pw, 'hex'))) { count('lip:' + ip, 15, 9e5); count('lid:' + nk, 30, DAY); throw new Bad(403, '아이디나 비밀번호가 달라요'); } hits.delete('lid:' + nk); return me(remember(q, r, u.uid));
  },
  'POST switch'(q, r, b) { const { d, u } = mine(q, b.uid); sql('UPDATE devices SET cur=?,last=? WHERE tok=?').run(u.uid, Date.now(), d.tok); setCookie(r, d.raw); return me(d); },
  'POST out'(q, r, b) { const { d, u } = mine(q, b.uid); sql('DELETE FROM device_users WHERE tok=? AND uid=?').run(d.tok, u.uid); sql('UPDATE devices SET cur=(SELECT MIN(uid) FROM device_users WHERE tok=?1) WHERE tok=?1').run(d.tok); return me(d); },
  'POST name'(q, r, b) { const { d, u } = mine(q, b.uid), name = nameOf(b.id); checkName(name); count('name:' + u.uid, 10, 36e5); const o = sql('SELECT uid FROM users WHERE nkey=?').get(keyOf(name)); if (o && o.uid !== u.uid) throw new Bad(409, '벌써 있는 아이디예요. 다른 이름으로 지어 볼까요?'); sql('UPDATE users SET name=?,nkey=? WHERE uid=?').run(name, keyOf(name), u.uid); return me(d); },
  async 'POST pw'(q, r, b) { const { u } = mine(q, b.uid); checkPw(b.pw); count('pw:' + u.uid, 10, 36e5); const salt = crypto.randomBytes(16).toString('hex'), pw = (await scrypt(b.pw, salt)).toString('hex'); sql('UPDATE users SET salt=?,pw=? WHERE uid=?').run(salt, pw, u.uid); return { ok: true }; },
  'POST save'(q, r, b) {
    const { d, u } = mine(q, b.uid), now = Date.now(), s = KS.merge(b.save, JSON.parse(u.save)); count('save:' + u.uid, 400, 36e5); setCookie(r, d.raw); const ps = (Array.isArray(b.plays) ? b.plays.slice(0, 60) : []).map(KS.play).filter(Boolean);
    db.exec('BEGIN IMMEDIATE'); try {
      for (const p of ps) { const ts = !p.ts || p.ts > now ? now : Math.max(p.ts, now - 30 * DAY); sql('INSERT OR IGNORE INTO plays VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)').run(u.uid, p.k, p.mode, p.score, p.rows, p.multi, p.combo, p.stage, p.stars, p.mode === 'daily' ? p.day : 0, p.old ? 0 : monday(ts), ts, p.log ? JSON.stringify(p.log) : null); }
      sql('UPDATE users SET save=?,last=? WHERE uid=?').run(JSON.stringify(s), now, u.uid); sql('UPDATE devices SET last=? WHERE tok=?').run(now, d.tok); db.exec('COMMIT');
    } catch (e) { db.exec('ROLLBACK'); throw e; } return { ok: true, uid: u.uid, save: s, took: ps.map(p => p.k) };
  },
  'GET home'(q, r, b) { const { u } = mine(q, b.uid), w = monday(Date.now()), x = news(u, w), last = monday(Date.now() - 7 * DAY), crown = {}; for (const m of ['race', 'endless']) { const t = rank(m, last, 0)[0]; if (t) crown[m] = { uid: t.uid, name: t.name }; } return { ok: true, quilt: quilt(w), news: x, crown }; },
  'POST seen'(q, r, b) { const { u } = mine(q, b.uid); sql('UPDATE users SET seen=? WHERE uid=?').run(Date.now(), u.uid); return { ok: true }; },
  'GET rank'(q, r, b) { const { u } = mine(q, b.uid), m = ['race', 'endless', 'daily'].includes(b.m) ? b.m : 'race', l = rank(m, b.w === 'all' || m === 'daily' ? 0 : monday(Date.now()), m === 'daily' ? ymd(Date.now()) : 0), my = l.find(x => x.uid === u.uid); return { ok: true, list: l.slice(0, 30), me: my || null, n: l.length }; },
  'GET ghost'(q, r, b) { mine(q, b.uid); const g = sql('SELECT p.score, p.log, u.name FROM plays p JOIN users u USING(uid) WHERE p.uid=? AND p.mode=? AND p.log IS NOT NULL AND (?=0 OR p.week=?) ORDER BY p.score DESC LIMIT 1'), w = b.w === 'all' ? 0 : monday(Date.now()), x = g.get(+b.of || 0, 'race', w, w); if (!x) throw new Bad(404, '아직 겨룰 기록이 없어요'); return { ok: true, name: x.name, score: x.score, log: JSON.parse(x.log) }; }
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
  if (WWW) { const f = path.join(WWW, path.normalize(decodeURIComponent(u.pathname)).replace(/\/$/, '/index.html')); if (f.startsWith(WWW)) return fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-cache' }); r.end(d); }); }
  r.writeHead(404); r.end();
});
// 하루 한 번 사본을 만들어 14일치를 둔다
function backup() { const dir = path.join(DATA, 'backup'), f = path.join(dir, `kkook-${ymd(Date.now())}.db`); fs.mkdirSync(dir, { recursive: true }); if (!fs.existsSync(f)) db.exec(`VACUUM INTO '${f.replace(/'/g, "''")}'`); for (const x of fs.readdirSync(dir).filter(n => /^kkook-\d+\.db$/.test(n)).sort().slice(0, -14)) fs.unlinkSync(path.join(dir, x)); }
srv.requestTimeout = 3e4; srv.listen(PORT, '127.0.0.1', () => console.log('꼬옥 서버', PORT)); const b = () => { try { backup(); } catch (e) { console.error('사본', e.message); } }; b(); setInterval(b, 36e5).unref(); process.on('SIGTERM', () => { srv.close(() => { db.close(); process.exit(0); }); setTimeout(() => process.exit(0), 3000).unref(); });
