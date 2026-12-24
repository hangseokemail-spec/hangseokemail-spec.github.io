// 서버 시험: node test.js (빈 임시 폴더로 돌고 스스로 지운다)
const { spawn, execFileSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const D = fs.mkdtempSync(path.join(os.tmpdir(), 'ur-')), P = 18498; let sv, bad = 0, n = 0; const ok = (c, m) => { n++; if (!c) bad++; console.log(c ? '  맞음' : '  틀림', m); };
const up = async () => { sv = spawn('node', ['--no-warnings', path.join(__dirname, 'server.js')], { env: { ...process.env, PORT: P, DATA_DIR: D }, stdio: 'inherit' }); for (let i = 0; i < 50; i++) { try { if ((await fetch(`http://127.0.0.1:${P}/health`)).ok) return; } catch (e) {} await new Promise(r => setTimeout(r, 100)); } throw 1; };
const down = () => new Promise(r => { sv.once('exit', r); sv.kill('SIGTERM'); });
class Dev { constructor(ip) { this.ip = ip; this.c = ''; } async go(m, a, b, h = {}) { const q = m === 'GET' && b ? '?' + new URLSearchParams(b) : '', r = await fetch(`http://127.0.0.1:${P}/api/${a}${q}`, { method: m, headers: { 'x-forwarded-for': this.ip, cookie: this.c, ...(m === 'POST' ? { 'content-type': 'application/json' } : {}), ...h }, body: m === 'POST' ? JSON.stringify(b || {}) : undefined }); const s = r.headers.get('set-cookie'); if (s) { this.sc = s; this.c = s.split(';')[0]; } return { code: r.status, ...(await r.json()) }; } }
const run = (i, hero, score, time, o = {}) => ({ k: 'play' + String(i).padStart(8, '0'), hero, score, time, grade: 'A', combo: 90, chains: 12, hurt: 3, perfects: 4, kills: 150, ts: Date.now(), ...o });
(async () => {
  await up(); const a = new Dev('1.1.1.1'), b = new Dev('2.2.2.2'), x = new Dev('3.3.3.3'); let r;
  r = await a.go('GET', 'me'); ok(r.ururung === 1 && !r.users.length, '처음 온 기기에는 아무도 없음');
  r = await a.go('POST', 'join', { id: '새벽별', pw: '1234' }); ok(r.ok && r.cur && r.users[0].name === '새벽별', '아이디 만들기'); const A = r.cur;
  ok(/^ururung_s=/.test(a.sc) && /HttpOnly/.test(a.sc) && /Secure/.test(a.sc) && /SameSite=Lax/.test(a.sc) && /Max-Age=34560000/.test(a.sc), '기억하는 쿠키 400일, 안전 표시');
  ok((await b.go('POST', 'join', { id: '새벽 별', pw: '9999' })).code === 409, '같은 아이디는 막음(띄어쓰기 달라도)');
  for (const [id, pw, m] of [['가', '1234', '한 글자'], ['<b>x', '1234', '기호'], ['=합계', '1234', '표 수식'], ['01012345678', '1234', '전화번호'], ['달토끼', '12', '짧은 비밀번호']]) ok((await b.go('POST', 'join', { id, pw })).code === 400, '아이디 규칙: ' + m);
  ok((await b.go('POST', 'login', { id: '새벽별', pw: '0000' })).code === 403, '틀린 비밀번호'); r = await b.go('POST', 'login', { id: '없는아이', pw: '0000' }); ok(r.code === 403 && r.msg === '아이디나 비밀번호가 달라요', '없는 아이디도 같은 말');
  r = await b.go('POST', 'join', { id: 'Moon', pw: 'abcd' }); const B = r.cur; ok(r.users.length === 1, '다른 기기에는 다른 아이만');
  ok((await b.go('POST', 'save', { uid: A })).code === 401 && (await b.go('POST', 'switch', { uid: A })).code === 401, '들어오지 않은 아이디의 기록은 못 건드림');
  r = await a.go('POST', 'save', { uid: A, plays: [run(1, 'gaon', 30000, 200), run(2, 'gaon', 25000, 150), run(3, 'cho', 20000, 300)] }); ok(r.took.length === 3, '기록 저장'); r = await a.go('POST', 'save', { uid: A, plays: [run(1, 'gaon', 33000, 99)] }); r = await a.go('GET', 'rank', { h: 'gaon' }); ok(r.list.length === 1 && r.list[0].score === 30000, '같은 판을 다시 보내도 처음 것만, 한 사람은 한 줄');
  r = await b.go('POST', 'save', { uid: B, plays: [{ k: 'x', hero: 'gaon', score: 9, time: 99 }, null, run(4, '<x>', 1, 100), run(5, 'gaon', 9e9, 100), run(6, 'gaon', 5000, 3), run(7, 'gaon', 5000, 'NaN')] }); ok(r.ok && !r.took.length, '이상한 기록은 걸러짐');
  ok(!(await b.go('GET', 'rank', { h: 'gaon' })).me, '아직 안 논 아이는 순위에 없음');
  await b.go('POST', 'save', { uid: B, plays: [run(8, 'gaon', 31000, 180), run(9, 'woong', 32000, 170, { ts: Date.now() - 9 * 864e5 })] });
  r = await a.go('GET', 'rank', { h: 'gaon' }); ok(r.list.map(x => x.name).join() === 'Moon,새벽별' && r.me.no === 2, '점수 높은 차례, 내 순위'); ok(!JSON.stringify(r).match(/pw|salt|tok/), '순위에 비밀 자료 없음');
  r = await a.go('GET', 'rank', { h: 'gaon', by: 'time' }); ok(r.list.map(x => x.time).join() === '150,180' && r.me.no === 1, '빨리 깬 차례는 따로');
  ok(!(await a.go('GET', 'rank', { h: 'woong' })).list.length && (await a.go('GET', 'rank', { h: 'woong', w: 'all' })).list.length === 1, '지난주 판은 이번 주 순위에 없고 모두에는 있음');
  ok((await x.go('GET', 'rank', { h: 'gaon' })).code === 401, '들어오지 않으면 순위도 못 봄');
  r = await b.go('POST', 'login', { id: '새벽별', pw: '1234' }); ok(r.users.length === 2 && r.cur === A, '한 기기에 둘'); r = await b.go('POST', 'switch', { uid: B }); ok(r.cur === B, '누르기만 하면 바뀜'); r = await b.go('POST', 'out', { uid: A }); ok(r.users.length === 1 && r.cur === B, '이 기기에서 내보내기');
  ok((await b.go('POST', 'save', { uid: B }, { origin: 'https://evil.example' })).code === 403 && (await b.go('POST', 'save', {}, { 'content-type': 'text/plain' })).code === 415, '다른 사이트에서 보낸 요청 막음');
  let c = 0; for (let i = 0; i < 17; i++) c = (await x.go('POST', 'login', { id: 'Moon', pw: 'no' + i })).code; ok(c === 429, '비밀번호를 자꾸 틀리면 쉼'); ok((await b.go('GET', 'me')).cur === B, '그동안 들어와 있던 기기는 그대로');
  ok((await b.go('POST', 'name', { uid: B, id: '새 벽별' })).code === 409 && (await b.go('POST', 'name', { uid: A, id: '몰래' })).code === 401, '남의 아이디로는 못 바꾸고, 남의 것도 못 바꿈'); r = await b.go('POST', 'name', { uid: B, id: '달토끼' }); ok((await a.go('GET', 'rank', { h: 'gaon' })).list[0].name === '달토끼', '아이디를 바꿔도 기록이 남음');
  ok((await b.go('POST', 'pw', { uid: A, pw: 'zzzz' })).code === 401 && (await b.go('POST', 'pw', { uid: B, pw: 'newpw' })).ok, '비밀번호는 들어와 있는 기기에서만 바꿈');
  const adm = (...z) => execFileSync('node', ['--no-warnings', path.join(__dirname, 'admin.js'), D, ...z]).toString(), np = /비밀번호 (\d{6})/.exec(adm('reset', '달토끼'))[1]; ok(!(await b.go('GET', 'me')).users.length && (await b.go('POST', 'login', { id: '달토끼', pw: np })).ok, '어른이 새 비밀번호를 내줌');
  // 레벨, 스테이지, 갈래
  const C = new Dev('4.4.4.4'); r = await C.go('POST', 'join', { id: '아침이슬', pw: '1234' }); const U = r.cur; ok(r.grow.xp.gaon === 0 && !Object.keys(r.grow.clr.gaon).length, '새 아이디는 1레벨부터');
  const P2 = [run(101, 'gaon', 23000, 150), run(102, 'gaon', 28000, 140, { stage: 2 }), run(103, 'cho', 16000, 200, { stage: 2 }), { ...run(104, 'woong', 0, 90), stage: 3, grade: 'Q', zones: 3 }, run(105, 'gaon', 30000, 130, { stage: 2 })];
  r = await C.go('POST', 'save', { uid: U, plays: P2 }); ok(r.took.length === 5 && r.grow.xp.gaon === 235 + 250 + Math.round(230 * .3) + Math.round(45 * .3) + 210, '깬 판, 처음 깬 덤, 나눠 받기, 그만둔 판까지 경험치'); const g1 = JSON.stringify(r.grow);
  r = await C.go('POST', 'save', { uid: U, plays: P2 }); ok(JSON.stringify(r.grow) === g1, '같은 판을 다시 보내도 경험치는 한 번만');
  const xf = [path.join(__dirname, '../app/xp.js'), path.join(__dirname, '../game/xp.js')].find(f => fs.existsSync(f)); if (xf) { const m = path.join(D, 'xp.mjs'); fs.copyFileSync(xf, m); const X = await import('file://' + m), KS = require('./run.js'), s1 = X.blank(); for (const p of P2.map(KS.play)) X.apply(s1, p); ok(JSON.stringify(s1) === g1 && [0, 174, 175, 999, 5000, 12788, 12789, 99999].every(v => X.level(v).lv === KS.level(v)), '화면과 서버의 레벨 셈이 똑같음'); } else ok(true, '화면 파일이 없어 셈 맞대기는 건너뜀');
  ok((await C.go('POST', 'save', { uid: U, plays: [run(110, 'gaon', 9000, 100, { stage: 9 }), { ...run(111, 'gaon', 0, 10), grade: 'Q', zones: 4 }, { ...run(112, 'gaon', 0, 100), grade: 'Q', zones: 0 }] })).took.length === 0, '없는 스테이지와 말이 안 되는 그만둔 판은 거름');
  r = await C.go('GET', 'rank', { h: 'gaon', s: 2 }); ok(r.list.length === 1 && r.list[0].score === 30000 && r.list[0].grade === 'S', '스테이지마다 순위 따로, 등급은 서버가 점수로 매김'); r = await C.go('GET', 'rank', { h: 'woong', s: 3, w: 'all' }); ok(!r.list.length, '그만둔 판은 순위에 없음');
  r = await C.go('GET', 'rank', { by: 'sum' }); ok(r.me.score === 23000 + 30000 + 16000 && r.me.n === 3, '모두 더한 점수');
  await C.go('POST', 'pick', { uid: U, pick: { gaon: { 4: 2, 8: 99, col: 3, bad: 'x' }, evil: { a: 1 } } }); r = await C.go('GET', 'me'); ok(JSON.stringify(r.pick) === '{"gaon":{"4":2,"8":2,"col":3}}', '갈래와 꾸미기를 기억하고 이상한 값은 버림'); ok((await C.go('POST', 'pick', { uid: A, pick: {} })).code === 401, '남의 갈래는 못 바꿈');
  await down(); await up(); r = await a.go('GET', 'me'); ok(r.cur === A, '서버를 껐다 켜도 로그인이 남음');
  const O = path.join(D, 'out'), ex = () => execFileSync('node', ['--no-warnings', path.join(__dirname, 'export.js'), D, O]).toString().trim(); ok(ex() === '바뀐 표 3개' && ex() === '바뀐 것 없음', '표 세 개, 안 바뀌면 그대로');
  const t = fs.readdirSync(O).map(f => fs.readFileSync(path.join(O, f), 'utf8')).join('\n'); ok(t.includes('새벽별') && t.includes('31000') && t.includes('3:00.0') && t.includes('2번') && !/[0-9a-f]{32}/.test(t), '표에 기록은 있고 비밀번호는 없음');
  const all = fs.readFileSync(path.join(D, 'ururung.db')).toString('latin1'); ok(!all.includes(a.c.split('=')[1]) && fs.readdirSync(D + '/backup').length === 1, '기기 열쇠는 해시로만, 사본 있음');
  await down(); fs.rmSync(D, { recursive: true }); console.log(`${n}개 가운데 ${n - bad}개 맞음`); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); sv && sv.kill(); process.exit(1); });
