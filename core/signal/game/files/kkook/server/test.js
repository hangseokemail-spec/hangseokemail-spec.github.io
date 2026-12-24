// 서버 시험: node test.js
const { spawn, execFileSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path'), KS = require('./save.js');
const D = fs.mkdtempSync(path.join(os.tmpdir(), 'kk-')), P = 18499; let sv, bad = 0, n = 0; const ok = (c, m) => { n++; if (!c) bad++; console.log(c ? '  맞음' : '  틀림', m); };
const up = async () => { sv = spawn('node', ['--no-warnings', path.join(__dirname, 'server.js')], { env: { ...process.env, PORT: P, DATA_DIR: D }, stdio: 'inherit' }); for (let i = 0; i < 50; i++) { try { if ((await fetch(`http://127.0.0.1:${P}/health`)).ok) return; } catch (e) {} await new Promise(r => setTimeout(r, 100)); } throw 1; };
const down = () => new Promise(r => { sv.once('exit', r); sv.kill('SIGTERM'); });
class Dev { constructor(ip) { this.ip = ip; this.c = ''; } async go(m, a, b, h = {}) { const q = m === 'GET' && b ? '?' + new URLSearchParams(b) : '', r = await fetch(`http://127.0.0.1:${P}/api/${a}${q}`, { method: m, headers: { 'x-forwarded-for': this.ip, cookie: this.c, ...(m === 'POST' ? { 'content-type': 'application/json' } : {}), ...h }, body: m === 'POST' ? JSON.stringify(b || {}) : undefined }); const s = r.headers.get('set-cookie'); if (s) { this.sc = s; this.c = s.split(';')[0]; } return { code: r.status, ...(await r.json()) }; } }
const k = i => 'play' + String(i).padStart(8, '0'), log = s => Array.from({ length: 121 }, (_, i) => Math.floor(s * i / 120));
(async () => {
  await up(); const a = new Dev('1.1.1.1'), b = new Dev('2.2.2.2'), x = new Dev('3.3.3.3'); let r;
  r = await a.go('GET', 'me'); ok(r.kkook === 1 && !r.users.length, '처음 온 기기에는 아무도 없음');
  r = await a.go('POST', 'join', { id: '새벽별', pw: '1234' }); ok(r.ok && r.cur && r.users[0].name === '새벽별', '아이디 만들기'); const A = r.cur;
  ok(/HttpOnly/.test(a.sc) && /Secure/.test(a.sc) && /SameSite=Lax/.test(a.sc) && /Max-Age=34560000/.test(a.sc), '기억하는 쿠키 400일, 안전 표시');
  ok((await b.go('POST', 'join', { id: '새벽 별', pw: '9999' })).code === 409, '같은 아이디는 막음(띄어쓰기 달라도)');
  for (const [id, pw, m] of [['가', '1234', '한 글자'], ['<b>x', '1234', '기호'], ['=합계', '1234', '표 수식'], ['01012345678', '1234', '전화번호'], ['달토끼', '12', '짧은 비밀번호']]) ok((await b.go('POST', 'join', { id, pw })).code === 400, '아이디 규칙: ' + m);
  ok((await b.go('POST', 'login', { id: '새벽별', pw: '0000' })).code === 403, '틀린 비밀번호'); r = await b.go('POST', 'login', { id: '없는아이', pw: '0000' }); ok(r.code === 403 && r.msg === '아이디나 비밀번호가 달라요', '없는 아이디도 같은 말');
  r = await b.go('POST', 'join', { id: 'Moon', pw: 'abcd' }); const B = r.cur; ok(r.users.length === 1, '다른 기기에는 다른 아이만');
  ok((await b.go('POST', 'save', { uid: A, save: {} })).code === 401 && (await b.go('POST', 'switch', { uid: A })).code === 401, '들어오지 않은 아이디의 기록은 못 건드림');
  r = await a.go('POST', 'save', { uid: A, save: { at: 5, stars: { 0: 3, 1: 1 }, best: 900, race: { score: 5000, log: log(5000) } }, plays: [{ k: k(1), mode: 'race', score: 5000, rows: 30, log: log(5000) }, { k: k(2), mode: 'endless', score: 900, rows: 12 }] }); ok(r.save.at === 5 && r.took.length === 2, '기록 저장');
  await a.go('POST', 'save', { uid: A, save: { at: 2, stars: { 1: 2 }, best: 100 }, plays: [{ k: k(1), mode: 'race', score: 5000, rows: 30, log: log(5000) }] }); r = await a.go('GET', 'me'); ok(r.save.at === 5 && r.save.stars[0] === 3 && r.save.stars[1] === 2 && r.save.best === 900, '낮은 기록이 와도 잘한 기록이 남음');
  r = await a.go('GET', 'home'); ok(r.quilt.rows === 42, '같은 판을 두 번 보내도 한 번만 셈');
  r = await b.go('POST', 'save', { uid: B, save: { __proto__: 1, at: 1e9, stars: { 0: 99, constructor: 3 }, hero: '<x>', quilts: [{ l: [['<script>']] }], race: { score: 1, log: 'x' } }, plays: [{ k: 'x', mode: 'race', score: 9e9 }, null, { k: k(3), mode: 'hack', score: 1 }] }); ok(r.ok && r.save.at === 40 && r.save.stars[0] === 3 && r.save.hero === 'sheep' && !JSON.stringify(r.save).includes('script') && !r.took.length, '이상한 자료는 걸러짐');
  r = await b.go('GET', 'rank', { m: 'race' }); ok(r.list.length === 1 && r.list[0].name === '새벽별' && !r.me, '아직 안 논 아이는 순위에 없음');
  await b.go('POST', 'save', { uid: B, save: {}, plays: [{ k: k(4), mode: 'race', score: 7000, rows: 40, log: log(7000) }, { k: k(5), mode: 'endless', score: 50, rows: 1, old: true }, { k: k(6), mode: 'endless', score: 5000, rows: 3, ts: Date.now() - 9 * 864e5 }] });
  r = await a.go('GET', 'rank', { m: 'race' }); ok(r.list.map(x => x.name).join() === 'Moon,새벽별' && r.me.no === 2, '점수 높은 순서, 내 순위'); ok(!JSON.stringify(r).match(/pw|salt|tok/), '순위에 비밀 자료 없음');
  r = await a.go('GET', 'home'); ok(r.news.length === 1 && r.news[0].name === 'Moon' && r.news[0].my === 5000, '나를 앞지른 소식'); await a.go('POST', 'seen'); ok(!(await a.go('GET', 'home')).news.length, '한 번 본 소식은 안 나옴');
  r = await a.go('GET', 'rank', { m: 'endless' }); ok(r.list.length === 1, '지난주 판은 이번 주 순위에 없음'); r = await a.go('GET', 'rank', { m: 'endless', w: 'all' }); ok(r.list[0].score === 5000, '모두 합친 순위에는 있음');
  r = await a.go('GET', 'ghost', { of: B }); ok(r.score === 7000 && r.log.length === 121, '친구 기록 받아 겨루기');
  ok((await x.go('GET', 'rank', { m: 'race' })).code === 401 && (await x.go('GET', 'ghost', { of: A })).code === 401, '들어오지 않으면 순위도 못 봄');
  r = await b.go('POST', 'login', { id: '새벽별', pw: '1234' }); ok(r.users.length === 2 && r.cur === A && r.save.at === 5, '한 기기에 둘, 기록이 따라옴'); r = await b.go('POST', 'switch', { uid: B }); ok(r.cur === B && r.save.at === 40, '누르기만 하면 바뀜'); r = await b.go('POST', 'out', { uid: A }); ok(r.users.length === 1 && r.cur === B, '이 기기에서 내보내기');
  ok((await b.go('POST', 'save', { uid: B }, { origin: 'https://evil.example' })).code === 403 && (await b.go('POST', 'save', {}, { 'content-type': 'text/plain' })).code === 415, '다른 사이트에서 보낸 요청 막음');
  let c = 0; for (let i = 0; i < 17; i++) c = (await x.go('POST', 'login', { id: 'Moon', pw: 'no' + i })).code; ok(c === 429, '비밀번호를 자꾸 틀리면 쉼'); ok((await b.go('GET', 'me')).cur === B, '그동안 들어와 있던 기기는 그대로');
  ok((await b.go('POST', 'pw', { uid: A, pw: 'zzzz' })).code === 401 && (await b.go('POST', 'pw', { uid: B, pw: 'newpw' })).ok, '비밀번호는 들어와 있는 기기에서만 바꿈');
  const adm = (...z) => execFileSync('node', ['--no-warnings', path.join(__dirname, 'admin.js'), D, ...z]).toString(); const np = /비밀번호 (\d{6})/.exec(adm('reset', 'moon'))[1]; ok(!(await b.go('GET', 'me')).users.length && (await b.go('POST', 'login', { id: 'moon', pw: np })).ok, '어른이 새 비밀번호를 내줌');
  await down(); await up(); r = await a.go('GET', 'me'); ok(r.cur === A && r.save.at === 5, '서버를 껐다 켜도 로그인과 기록이 남음');
  const O = path.join(D, 'out'), run = () => execFileSync('node', ['--no-warnings', path.join(__dirname, 'export.js'), D, O]).toString().trim(); ok(run() === '바뀐 표 3개' && run() === '바뀐 것 없음', '표 세 개, 안 바뀌면 그대로');
  const t = fs.readdirSync(O).map(f => fs.readFileSync(path.join(O, f), 'utf8')).join('\n'); ok(t.includes('새벽별') && t.includes('7000') && !/[0-9a-f]{32}/.test(t), '표에 기록은 있고 비밀번호는 없음'); console.log(t);
  const all = fs.readFileSync(path.join(D, 'kkook.db')).toString('latin1'); ok(!all.includes(a.c.split('=')[1]) && fs.readdirSync(D + '/backup').length === 1, '기기 열쇠는 해시로만, 사본 있음');
  await down(); fs.rmSync(D, { recursive: true }); console.log(`${n}개 가운데 ${n - bad}개 맞음`); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); sv && sv.kill(); process.exit(1); });
