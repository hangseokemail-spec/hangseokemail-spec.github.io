// 기록을 표(CSV)로 적는다. 비밀번호와 기기 정보는 넣지 않는다. 쓰는 법: node export.js <data 폴더> <내보낼 폴더>
// 마지막으로 적은 뒤 바뀐 것이 없으면 아무 파일도 건드리지 않는다
'use strict';
const fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite'), { monday } = require('./save.js');
const [data, out] = process.argv.slice(2); if (!data || !out) { console.error('node export.js <data> <out>'); process.exit(2); }
const db = new DatabaseSync(path.join(data, 'kkook.db'), { readOnly: true }), all = (s, ...a) => db.prepare(s).all(...a);
const t = ms => ms ? new Date(ms + 9 * 36e5).toISOString().slice(0, 16).replace('T', ' ') : '', d = n => n ? String(n).replace(/(\d{4})(\d\d)(\d\d)/, '$1-$2-$3') : '';
const MODE = { stage: '모험', race: '2분 겨루기', endless: '끝없이', daily: '오늘의 이불' }, LAND = ['눈 내리는 마을', '단추 숲', '얼음 호수', '잠든 새 언덕', '별빛 재봉소'];
const csv = rows => '\ufeff' + rows.map(r => r.map(v => { v = String(v ?? ''); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(',')).join('\r\n') + '\r\n';
const users = all('SELECT uid,name,made,last,save FROM users ORDER BY uid'), plays = all('SELECT p.*,u.name FROM plays p JOIN users u USING(uid) ORDER BY p.ts DESC, p.k'), now = Date.now(), wk = monday(now);
const best = (uid, m, w) => plays.reduce((a, p) => p.uid === uid && p.mode === m && (!w || p.week === w) ? Math.max(a, p.score) : a, 0);
const files = {
  '아이디별 기록.csv': [['아이디', '모험에서 깬 판', '모은 별', '끝없이 최고', '2분 겨루기 최고', '지금까지 논 판', '지금까지 채운 줄', '만든 날', '마지막으로 논 때']].concat(users.map(u => { const s = JSON.parse(u.save), my = plays.filter(p => p.uid === u.uid); return [u.name, s.at, Object.values(s.stars).reduce((a, b) => a + b, 0), Math.max(s.best, best(u.uid, 'endless')), Math.max(s.race ? s.race.score : 0, best(u.uid, 'race')), my.length, my.reduce((a, p) => a + p.rows, 0), t(u.made), t(u.last)]; })),
  '점수 기록.csv': [['때', '아이디', '놀이', '점수', '채운 줄', '한 번에 가장 많이', '가장 긴 연속', '모험 판', '별']].concat(plays.slice(0, 20000).map(p => [t(p.ts), p.name, MODE[p.mode], p.score, p.rows, p.multi, p.combo, p.mode === 'stage' ? `${LAND[Math.floor(p.stage / 8)] || ''} ${p.stage % 8 + 1}판` : '', p.mode === 'stage' ? p.stars : ''])),
  '이번 주 순위.csv': [['주(월요일)', '놀이', '순위', '아이디', '점수']].concat(['race', 'endless'].flatMap(m => users.map(u => [u.name, best(u.uid, m, wk)]).filter(x => x[1]).sort((a, b) => b[1] - a[1]).map((x, i) => [d(wk), MODE[m], i + 1, x[0], x[1]])))
};
fs.mkdirSync(out, { recursive: true }); let n = 0;
for (const [f, rows] of Object.entries(files)) { const p = path.join(out, f), s = csv(rows); if (fs.existsSync(p) && fs.readFileSync(p, 'utf8') === s) continue; fs.writeFileSync(p + '.tmp', s); fs.renameSync(p + '.tmp', p); n++; }
console.log(n ? `바뀐 표 ${n}개` : '바뀐 것 없음'); process.exit(0);
