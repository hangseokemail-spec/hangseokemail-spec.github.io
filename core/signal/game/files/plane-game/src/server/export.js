// 기록을 표(CSV)로 적는다. 비밀번호와 기기 정보는 넣지 않는다. 쓰는 법: node export.js <data 폴더> <내보낼 폴더>
// 마지막으로 적은 뒤 바뀐 것이 없으면 아무 파일도 건드리지 않는다
'use strict';
const fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite');
const [data, out] = process.argv.slice(2); if (!data || !out) { console.error('node export.js <data> <out>'); process.exit(2); }
const db = new DatabaseSync(path.join(data, 'plane.db'), { readOnly: true }), all = (s, ...a) => db.prepare(s).all(...a);
const t = ms => ms ? new Date(ms + 9 * 36e5).toISOString().slice(0, 16).replace('T', ' ') : '', d = n => n ? String(n).replace(/(\d{4})(\d\d)(\d\d)/, '$1-$2-$3') : '';
const Z = ['1 우리 동네', '2 뭉게구름', '3 여객기 길', '4 오존층', '5 별똥별 하늘', '6 오로라', '7 우주정거장', '8 먼 우주'], zn = lv => lv < 0 ? '끝없이 날기' : Z[lv], D = ['쉬움', '보통', '어려움'], LV = [0, 1, 2, 3, 4, 5, 6, 7, -1], mm = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, '0')}`;
const csv = rows => '\ufeff' + rows.map(r => r.map(v => { v = String(v ?? ''); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(',')).join('\r\n') + '\r\n';
const DAY = 864e5, K = 9 * 36e5, dd = Math.floor((Date.now() + K) / DAY), wk = +new Date((dd - (dd + 3) % 7) * DAY).toISOString().slice(0, 10).replace(/-/g, '');
const users = all('SELECT uid,name,made,last FROM users ORDER BY uid'), plays = all('SELECT p.*,u.name FROM plays p JOIN users u USING(uid) ORDER BY p.ts DESC, p.k');
const top = (uid, lv, w) => plays.filter(p => p.uid === uid && p.lv === lv && (!w || p.week === w)).sort((a, b) => b.score - a.score)[0];
const files = {
  '아이디별 기록.csv': [['아이디', '모두 더한 점수', ...LV.map(zn), '지금까지 날아 본 판', '만든 날', '마지막으로 논 때']].concat(users.map(u => { const b = LV.map(lv => top(u.uid, lv)); return [u.name, b.reduce((n, p) => n + (p ? p.score : 0), 0), ...b.map(p => p ? p.score : ''), plays.filter(p => p.uid === u.uid).length, t(u.made), t(u.last)]; })),
  '한 판 기록.csv': [['때', '아이디', '판', '난이도', '결과', '점수', '별', '걸린 시간', '찢어진 수', '잡은 종이 동물', '동물 점수', '색종이', '높이 점수 거리']].concat(plays.slice(0, 20000).map(p => [t(p.ts), p.name, zn(p.lv), D[p.d], p.lv < 0 ? '' : p.win ? '깸' : '못 깸', p.score, p.stars || '', mm(p.time), p.hurts, p.kills, p.kp, p.sc, p.dist || ''])),
  '이번 주 순위.csv': [['주(월요일)', '판', '순위', '아이디', '점수', '난이도', '걸린 시간']].concat(LV.flatMap(lv => users.map(u => [u.name, top(u.uid, lv, wk)]).filter(x => x[1]).sort((a, b) => b[1].score - a[1].score).map((x, i) => [d(wk), zn(lv), i + 1, x[0], x[1].score, D[x[1].d], mm(x[1].time)])))
};
fs.mkdirSync(out, { recursive: true }); let n = 0;
for (const [f, rows] of Object.entries(files)) { const p = path.join(out, f), s = csv(rows); if (fs.existsSync(p) && fs.readFileSync(p, 'utf8') === s) continue; fs.writeFileSync(p + '.tmp', s); fs.renameSync(p + '.tmp', p); n++; }
console.log(n ? `바뀐 표 ${n}개` : '바뀐 것 없음'); process.exit(0);
