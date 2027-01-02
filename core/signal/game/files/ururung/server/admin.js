// 어른이 서버에서 쓰는 도구: node admin.js <data 폴더> list | reset <아이디> | delete <아이디>
'use strict';
const crypto = require('crypto'), path = require('path'), { DatabaseSync } = require('node:sqlite'), [data, cmd, name] = process.argv.slice(2);
if (!data || !['list', 'reset', 'delete'].includes(cmd) || cmd !== 'list' && !name) { console.error('node admin.js <data> list | reset <아이디> | delete <아이디>'); process.exit(2); }
const db = new DatabaseSync(path.join(data, 'ururung.db')); db.exec('PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000');
if (cmd === 'list') { for (const u of db.prepare('SELECT name,made,last FROM users ORDER BY uid').all()) console.log(u.name, new Date(u.made).toISOString().slice(0, 10), new Date(u.last).toISOString().slice(0, 10)); process.exit(0); }
const u = db.prepare('SELECT uid,name FROM users WHERE nkey=?').get(name.normalize('NFC').toLowerCase().replace(/\s/g, '')); if (!u) { console.error('그런 아이디가 없어요'); process.exit(1); }
if (cmd === 'delete') { db.prepare('DELETE FROM users WHERE uid=?').run(u.uid); console.log(u.name, '지움'); }
else { const pw = String(crypto.randomInt(1e5, 1e6)), salt = crypto.randomBytes(16).toString('hex'); db.prepare('UPDATE users SET salt=?,pw=? WHERE uid=?').run(salt, crypto.scryptSync(pw, salt, 32).toString('hex'), u.uid); db.prepare('DELETE FROM device_users WHERE uid=?').run(u.uid); console.log(u.name, '새 비밀번호', pw, '(들어온 뒤 바꾸세요)'); }
