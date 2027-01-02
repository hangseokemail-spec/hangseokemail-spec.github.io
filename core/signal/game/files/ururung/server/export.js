// 기록을 표(CSV)로 적는다. 비밀번호와 기기 정보는 넣지 않는다. 쓰는 법: node export.js <data 폴더> <내보낼 폴더>
// 마지막으로 적은 뒤 바뀐 것이 없으면 아무 파일도 건드리지 않는다
'use strict';
const fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite'), { STAGES, monday, blank, apply, level } = require('./run.js');
const [data, out] = process.argv.slice(2); if (!data || !out) { console.error('node export.js <data> <out>'); process.exit(2); }
const db = new DatabaseSync(path.join(data, 'ururung.db'), { readOnly: true }), all = (s, ...a) => db.prepare(s).all(...a);
const t = ms => ms ? new Date(ms + 9 * 36e5).toISOString().slice(0, 16).replace('T', ' ') : '', d = n => n ? String(n).replace(/(\d{4})(\d\d)(\d\d)/, '$1-$2-$3') : '';
const HERO = { gaon: '가온', woong: '웅이', cho: '초롱' }, DF = ['하', '중', '상'], mm = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, '0')}`;
const csv = rows => '\ufeff' + rows.map(r => r.map(v => { v = String(v ?? ''); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(',')).join('\r\n') + '\r\n';
const users = all('SELECT uid,name,made,last FROM users ORDER BY uid'), plays = all("SELECT p.*,u.name FROM plays p JOIN users u USING(uid) WHERE p.grade<>'Q' ORDER BY p.ts DESC, p.k"), raw = all('SELECT uid,hero,stage,grade,zones,score,time,df FROM plays ORDER BY ts,k'), now = Date.now(), wk = monday(now);
const top = (uid, h, w, st) => plays.filter(p => p.uid === uid && p.hero === h && (!w || p.week === w) && p.stage === st).sort((a, b) => b.score - a.score)[0];
const G = new Map(users.map(u => [u.uid, blank()])); for (const r of raw) apply(G.get(r.uid), r);
const stage = p => p.stage + '번', best = (uid) => Object.values(G.get(uid).clr).flatMap(c => Object.values(c)).reduce((a, c) => a + c.score, 0);
const files = {
  '아이디별 기록.csv': [['아이디', ...Object.values(HERO).flatMap(n => [n + ' 레벨', n + ' 깬 스테이지']), '모두 더한 점수', '지금까지 깬 판', '만든 날', '마지막으로 논 때']].concat(users.map(u => [u.name, ...Object.keys(HERO).flatMap(h => { const g = G.get(u.uid); return [level(g.xp[h]), Object.keys(g.clr[h]).length]; }), best(u.uid), plays.filter(p => p.uid === u.uid).length, t(u.made), t(u.last)])),
  '한 판 기록.csv': [['때', '아이디', '스테이지', '난이도', '영웅', '등급', '점수', '걸린 시간', '가장 긴 연속', '3단 연속기', '맞은 수', '아슬아슬', '친구가 된 몬스터']].concat(plays.slice(0, 20000).map(p => [t(p.ts), p.name, stage(p), DF[p.df], HERO[p.hero], p.grade, p.score, mm(p.time), p.combo, p.chains, p.hurt, p.perfects, p.kills])),
  '이번 주 순위.csv': [['주(월요일)', '스테이지', '영웅', '순위', '아이디', '점수', '난이도', '걸린 시간']].concat(Array.from({ length: STAGES }, (_, i) => i + 1).flatMap(st => Object.keys(HERO).flatMap(h => users.map(u => [u.name, top(u.uid, h, wk, st)]).filter(x => x[1]).sort((a, b) => b[1].score - a[1].score).map((x, i) => [d(wk), st + '번', HERO[h], i + 1, x[0], x[1].score, DF[x[1].df], mm(x[1].time)]))))
};
fs.mkdirSync(out, { recursive: true }); let n = 0;
for (const [f, rows] of Object.entries(files)) { const p = path.join(out, f), s = csv(rows); if (fs.existsSync(p) && fs.readFileSync(p, 'utf8') === s) continue; fs.writeFileSync(p + '.tmp', s); fs.renameSync(p + '.tmp', p); n++; }
console.log(n ? `바뀐 표 ${n}개` : '바뀐 것 없음'); process.exit(0);
