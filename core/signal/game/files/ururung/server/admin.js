// 어른이 서버에서 쓰는 도구: node admin.js <data 폴더> list | reset <아이디> | delete <아이디> [지울 판 수]
// delete 는 판 수를 함께 적어야 지운다. 지우기 바로 앞에 사본을 남긴다
'use strict';
const crypto = require('crypto'), fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite'), [data, cmd, name, sure] = process.argv.slice(2);
if (!data || !['list', 'reset', 'delete'].includes(cmd) || cmd !== 'list' && !name) { console.error('node admin.js <data> list | reset <아이디> | delete <아이디>'); process.exit(2); }
const db = new DatabaseSync(path.join(data, 'ururung.db')); db.exec('PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000');
if (cmd === 'list') { for (const u of db.prepare('SELECT name,made,last FROM users ORDER BY uid').all()) console.log(u.name, new Date(u.made).toISOString().slice(0, 10), new Date(u.last).toISOString().slice(0, 10)); process.exit(0); }
const u = db.prepare('SELECT uid,name FROM users WHERE nkey=?').get(name.normalize('NFC').toLowerCase().replace(/\s/g, '')); if (!u) { console.error('그런 아이디가 없어요'); process.exit(1); }
const tx = f => { db.exec('BEGIN IMMEDIATE'); try { f(); db.exec('COMMIT'); } catch (e) { db.exec('ROLLBACK'); throw e; } };
if (cmd === 'delete') {
  const count = () => db.prepare('SELECT COUNT(*) n FROM plays WHERE uid=?').get(u.uid).n, n = count(); if (sure !== String(n)) { console.error(`${u.name}의 기록 ${n}판이 함께 지워져요. 정말 지우려면 끝에 ${n}을 붙여 다시 하세요`); process.exit(3); }
  const dir = path.join(data, 'backup'), f = path.join(dir, `before-delete-${u.uid}-${Date.now()}.db`); fs.mkdirSync(dir, { recursive: true }); db.exec(`VACUUM INTO '${f.replace(/'/g, "''")}'`);
  tx(() => { if (count() !== n) throw new Error('그 사이 새 기록이 들어왔어요. 다시 하세요'); db.prepare('DELETE FROM users WHERE uid=?').run(u.uid); }); console.log(u.name, '지움. 사본', f);
} else {
  const pw = String(crypto.randomInt(1e5, 1e6)), salt = crypto.randomBytes(16).toString('hex'), h = crypto.scryptSync(pw, salt, 32).toString('hex');
  tx(() => { db.prepare('UPDATE users SET salt=?,pw=? WHERE uid=?').run(salt, h, u.uid); db.prepare('UPDATE devices SET cur=NULL WHERE cur=?').run(u.uid); db.prepare('DELETE FROM device_users WHERE uid=?').run(u.uid); }); console.log(u.name, '새 비밀번호', pw, '(들어온 뒤 바꾸세요)');
}
