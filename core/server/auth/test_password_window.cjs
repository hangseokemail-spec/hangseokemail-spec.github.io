/* 금융 앱 비밀번호 창(/password/) 처음부터 끝까지 시험 — 가짜 계정·가짜 저장소만 쓴다. node core/server/auth/test_password_window.cjs [--shots 폴더]
   진짜 코드: 창, stock/js/core/auth.js, 계정 저장소 Code.gs(시트·드라이브만 흉내), qa_api.py, seoks_auth.py */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), c = require('crypto'), vm = require('vm'), { spawn } = require('child_process');
const R = path.resolve(__dirname, '../../..'), T = fs.mkdtempSync(path.join(os.tmpdir(), 'pwwin-')), shots = process.argv.includes('--shots') ? process.argv[process.argv.indexOf('--shots') + 1] : null;
const OLD_R = 'radar-old', OLD_S = 'stock-old', OLD_Q = 'refs-old', NEW = 'one-new-pw', NEW2 = 'two-new-pw', ID = 'tester';
let ALIAS = null; const PUBLIC = []; // 옛 아이디 줄(공개 파일에 확인용 값이 든 것)
let fail = 0, n = 0; const t = (m, ok, x = '') => { n++; if (!ok) fail++; console.log((ok ? 'ok   ' : 'FAIL ') + m, ok ? '' : x); };
/* 계정 저장소 — 저장소의 Code.gs 그대로 */
const rows = [], files = {}, props = { SHEET_ID: 's', FOLDER_ID: 'f' };
const file = (k) => ({ setContent: (b) => { files[k] = b; }, getBlob: () => ({ getDataAsString: () => files[k] }) });
const sh = { getDataRange: () => ({ getValues: () => rows.map((r) => [...r]) }), appendRow: (r) => rows.push([...r]), getRange: (r, k) => ({ setValue: (v) => { rows[r - 1][k - 1] = v; } }) };
const G = { PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => props[k], setProperty: () => 0 }) }, SpreadsheetApp: { openById: () => ({ getSheetByName: () => sh }) },
  DriveApp: { getFolderById: () => ({ getFilesByName: (k) => { let d = k in files; return { hasNext: () => d, next: () => { d = false; return file(k); } }; }, createFile: (k, b) => { files[k] = b; } }) },
  LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) }, MimeType: {}, JSON, Date, Number, String, Object };
vm.createContext(G); vm.runInContext(fs.readFileSync(R + '/stock/tools/apps_script/Code.gs', 'utf8') + '\nthis.handle=handle_;this.HEADS=HEAD;', G); rows.push([...G.HEADS]);
let hook = null; const gas = (q) => { const x = hook && hook(q); return x || G.handle(q); };
/* 서버들 */
fs.mkdirSync(T + '/led/radar', { recursive: true }); fs.mkdirSync(T + '/state'); fs.mkdirSync(T + '/sa');
const gatef = T + '/led/radar/gate.json', mk = (pw) => { const s = c.randomBytes(16); return JSON.stringify({ algo: 'pbkdf2_sha256', iter: 1000, salt: s.toString('hex'), hash: c.pbkdf2Sync(pw, s, 1000, 32, 'sha256').toString('hex'), set: '2026-12-01T00:00+09:00' }); };
fs.writeFileSync(gatef, mk(OLD_R)); fs.writeFileSync(T + '/sa/pepper', 'p'.repeat(40));
fs.writeFileSync(T + '/sa/sites.json', JSON.stringify({ sites: { 'research.seoks.app': { id: 'research', title: 't', users: [['seoks', '$2a$x']] } } }));
const log = fs.openSync(T + '/log', 'a'), kids = [];
kids.push(spawn('python3', [R + '/core/radar/qa_api.py', '--ledger', T + '/led', '--port', '8861', '--state', T + '/state', '--gate'], { stdio: ['ignore', log, log], env: { ...process.env, SEOKS_AUTH_URL: 'http://127.0.0.1:8862/check' } }));
let sa = null; const auth = () => { sa = spawn('python3', [R + '/core/server/auth/seoks_auth.py'], { stdio: ['ignore', log, log], env: { ...process.env, SA_PORT: '8862', SA_STATE: T + '/sa', SA_RADAR: 'http://127.0.0.1:8861/radar/login' } }); kids.push(sa); };
/* 석코노미 열쇠 */
const seed = c.pbkdf2Sync(OLD_Q, 'seokonomy-refs-salt-v1', 200000, 32, 'sha256');
const pub = c.createPublicKey(c.createPrivateKey({ key: Buffer.concat([Buffer.from('302e020100300506032b656e04220420', 'hex'), seed]), format: 'der', type: 'pkcs8' })).export({ format: 'der', type: 'spki' }).subarray(-32).toString('base64');
const mt = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' }, urls = [];
const srv = http.createServer((q, s) => {
  const u = new URL(q.url, 'http://x'); urls.push(q.url);
  if (u.pathname === '/gas') { let b = ''; q.on('data', (d) => b += d).on('end', () => { s.writeHead(200, { 'content-type': 'application/json' }); s.end(JSON.stringify(gas(JSON.parse(b)))); }); return; }
  if (u.pathname.startsWith('/api/radar/')) { const p = http.request({ port: 8861, host: '127.0.0.1', method: q.method, path: u.pathname.replace('/api', '') + u.search, headers: { ...q.headers, 'x-radar-client-ip': String(q.headers['x-dev'] || '1') } }, (r) => { s.writeHead(r.statusCode, r.headers); r.pipe(s); }); p.on('error', () => { s.writeHead(502); s.end(); }); q.pipe(p); return; }
  if (u.pathname.startsWith('/api/')) { s.writeHead(404); return s.end(); }
  if (u.pathname.endsWith('config/backend.json')) return s.end('{"url":"http://localhost:8863/gas"}');
  if (u.pathname.endsWith('config/accounts.json')) return s.end(JSON.stringify({ accounts: [{ h: c.createHash('sha256').update('ss-acct:' + ID).digest('hex'), role: 'master', name: '시험', remote: true, ...(ALIAS && { alias: ALIAS }) }, ...PUBLIC] }));
  if (u.pathname.endsWith('refs_pub.json')) return s.end(JSON.stringify({ x25519: pub }));
  let f = path.join(R, u.pathname); if (f.endsWith('/')) f += 'index.html';
  try { const b = fs.readFileSync(f); s.writeHead(200, { 'content-type': mt[path.extname(f)] || 'application/octet-stream' }); s.end(b); } catch { s.writeHead(404); s.end(); }
}).listen(8863);
const U = 'http://localhost:8863';
(async () => {
  await new Promise((r) => setTimeout(r, 2500));
  const b = await chromium.launch(); let dev = 0;
  const device = async (p = '/password/', o = {}) => { const x = await b.newContext({ viewport: { width: 1024, height: 1366 }, extraHTTPHeaders: { 'x-dev': '10.0.0.' + (++dev) }, ...o }); await x.route('**/*', (r) => r.request().url().startsWith(U) ? r.continue() : r.abort()); const g = await x.newPage(); g.on('pageerror', (e) => console.log('  화면 오류', e.message)); await g.goto(U + p); return g; };
  const A = (g, fn, a) => g.evaluate(`(async()=>{const m=await import('/stock/js/core/auth.js');return (${fn})(m,${JSON.stringify(a ?? null)})})()`);
  const st = (g) => g.evaluate(() => Object.fromEntries([...document.querySelectorAll('#list li')].map((l) => [l.id.slice(2), [l.dataset.s, l.querySelector('.st').textContent, l.querySelector('.nt').textContent, l.querySelector('label') ? !l.querySelector('label').hidden : false]])));
  const run = async (g, v) => { for (const [k, x] of Object.entries(v)) await g.fill(k, x); await g.click('#go'); await g.waitForFunction(() => !document.querySelector('#go').disabled || document.querySelector('#go').hidden, null, { timeout: 60000 }); return st(g); };
  const N = (id, pw, x = {}) => ({ '#id': id, '#pw': pw, ...x });
  /* 옛 계정과 자료 */
  const d0 = await device('/privacy/');
  t('시험 계정 만들기', (await A(d0, `async(m,a)=>{const r=await m.signup(a);m.vaultSet('ss.plans',{memo:'처음 자료',n:123});await new Promise(r=>setTimeout(r,2600));return r.ok}`, { id: ID, email: 'a@b.co', pw: OLD_S, pw2: OLD_S })) && files && Object.keys(files).length === 1);
  const d1 = await device('/privacy/'); await A(d1, `async(m,a)=>m.login(a[0],a[1])`, [ID, OLD_S]);
  /* 1. 로그인 안 된 기기에서 */
  let g = await device();
  if (shots) await g.screenshot({ path: shots + '/1.png' });
  let s = await run(g, N(ID, NEW));
  t('지금 비밀번호 없이는 아무것도 안 바뀜', s.server[0] === 'bad' && s.server[3] && s.stock[1] === '' && rows.length === 2, JSON.stringify(s));
  if (shots) await g.screenshot({ path: shots + '/2.png' });
  s = await run(g, { '#c-server': 'wrong' }); t('틀린 지금 비밀번호도 막힘', s.server[0] === 'bad' && fs.readFileSync(gatef, 'utf8').includes('2026-12-01'));
  /* 1회용 링크 — 지금 비밀번호 없이, 아이디와 새 비밀번호만 */
  const K = c.randomBytes(32).toString('base64url'), setup = (until) => { const d = JSON.parse(fs.readFileSync(gatef)); d.setup = { sha256: c.createHash('sha256').update(K).digest('hex'), until }; fs.writeFileSync(gatef, JSON.stringify(d)); };
  setup('2020-01-01T00:00:00+09:00'); let z = await device('/password/#k=' + K); s = await run(z, N(ID, NEW)); t('기한이 지난 링크는 안 됨', s.server[0] === 'bad');
  setup('2099-01-01T00:00:00+09:00'); z = await device('/password/#k=' + 'x'.repeat(43)); s = await run(z, N(ID, NEW)); t('틀린 링크는 안 됨', s.server[0] === 'bad');
  g = await device('/password/#k=' + K); s = await run(g, N(ID, NEW));
  t('링크 + 아이디 + 새 비밀번호 한 번: 레이더와 로그인 모두 바뀜', s.server[0] === 'ok' && s.stock[0] === 'ok' && s.stock[2].includes('지워지지 않았'), JSON.stringify(s));
  t('링크 값은 쓰고 나면 주소와 서버에서 사라짐', !g.url().includes('#k') && !JSON.parse(fs.readFileSync(gatef)).setup);
  if (shots) await g.screenshot({ path: shots + '/3.png' });
  z = await device('/password/#k=' + K); s = await run(z, N(ID, 'other-pw')); t('쓴 링크는 다시 못 씀', s.server[0] === 'bad');
  let e = await device('/privacy/');
  t('새 비밀번호로 바로 로그인됨(자료는 아직 빈 자리)', await A(e, `async(m,a)=>(await m.login(a[0],a[1])).ok&&!m.vaultGet('ss.plans')`, [ID, NEW]));
  e = await device('/privacy/');
  t('옛 자료는 그대로 남아 있음', await A(e, `async(m,a)=>(await m.login(a[0],a[1])).ok&&m.vaultGet('ss.plans').n===123`, [ID, OLD_S]));
  auth(); await new Promise((r) => setTimeout(r, 900));
  /* 옛 비밀번호로 로그인돼 있던 기기(d0)에서 같은 두 칸 → 자료 옮김. 먼저 끊김 */
  await d0.goto(U + '/password/'); await d0.evaluate((v) => localStorage.setItem('seokonomy-refkey-v1', v), seed.toString('base64'));
  hook = (q) => q.action === 'push' && q.box?.ct ? { ok: false, error: '시험 끊김' } : null;
  s = await run(d0, N(ID, NEW)); t('자료 올리다 끊기면 알리고 옛 자료 유지', s.stock[0] === 'bad' && s.server[0] === 'ok' && s.research[0] === 'ok' && s.refs[0] === 'ok', JSON.stringify(s));
  hook = (q) => q.action === 'push' && q.box?.moved ? { ok: false, error: '시험' } : null;
  s = await run(d0, {}); t('옛 줄 닫기만 실패하면 화면에 알림', s.stock[0] === 'bad' && s.stock[2].includes('한 번 더'), JSON.stringify(s.stock));
  hook = null; s = await run(d0, {}); t('다시 누르면 모두 끝', Object.values(s).every((x) => x[0] === 'ok') && await d0.$eval('#go', (x) => x.hidden), JSON.stringify(s));
  if (shots) await d0.screenshot({ path: shots + '/4.png' });
  /* 4. 결과 */
  e = await device('/privacy/');
  t('새 기기: 같은 아이디 + 새 비밀번호로 같은 자료, 권한 그대로', await A(e, `async(m,a)=>{const r=await m.login(a[0],a[1]);return r.ok&&r.user.role==='master'&&m.vaultGet('ss.plans').memo==='처음 자료'}`, [ID, NEW]));
  e = await device('/privacy/');
  t('새 기기: 옛 비밀번호는 막힘', await A(e, `async(m,a)=>{const r=await m.login(a[0],a[1]);return !r.ok&&r.error.includes('새 비밀번호')}`, [ID, OLD_S]));
  e = d1; await e.reload();
  t('옛 비밀번호로 열려 있던 다른 기기는 로그인이 풀림', await A(d1, `async(m)=>(await m.restoreSession())===null&&m.wasMoved()&&!localStorage.getItem('ss.sess')`));
  await new Promise((r) => setTimeout(r, 1800));
  t('옛 자료 파일은 옮김 표시만 남음', Object.values(files).filter((x) => x.includes('moved')).length === 1 && Object.values(files).filter((x) => x.includes('"ct"')).length === 1);
  const w = await device('/wealth/'); await w.waitForSelector('#lid'); await w.fill('#lid', ID); await w.fill('#lpw', NEW); await w.click('#lf button'); await w.waitForFunction(() => !document.body.classList.contains('locked'), null, { timeout: 20000 }).catch(() => 0);
  t('자산관리사 화면에서 새 비밀번호로 로그인', await w.evaluate(() => !document.body.classList.contains('locked')));
  const lg = (pw) => fetch(U + '/api/radar/login', { method: 'POST', headers: { 'x-dev': 'z' + pw }, body: JSON.stringify({ pw }) }).then((r) => r.status);
  t('레이더: 새 비밀번호 열림, 옛것 막힘', await lg(NEW) === 200 && await lg(OLD_R) === 401);
  t('서버에는 해시만', !fs.readFileSync(gatef, 'utf8').includes(NEW) && (fs.statSync(gatef).mode & 0o777) === 0o640);
  /* 5. 한 번 더(다른 새 비밀번호, 로그인된 기기) — 아이디 + 지금 비밀번호 하나 */
  g = await device(); s = await run(g, N(ID, NEW)); t('이미 이 비밀번호면 새 기기도 그대로 통과', Object.values(s).every((x) => x[0] === 'ok'), JSON.stringify(s));
  await g.reload(); s = await run(g, N(ID, NEW2)); t('잠금이 풀린 기기는 두 칸만으로 바뀜', Object.values(s).every((x) => x[0] === 'ok'), JSON.stringify(s));
  e = await device('/privacy/'); t('두 번째 뒤: 새것만 열림', await A(e, `async(m,a)=>{const x=await m.login(a[0],a[1]),y=await m.login(a[0],a[2]);return !x.ok&&y.ok&&m.vaultGet('ss.plans').n===123}`, [ID, NEW, NEW2]));
  /* 계정이 둘: 옛 아이디(공개 줄에 값이 있음)를 넣고, 기기는 지금 계정으로 로그인됨 */
  const o = await device('/privacy/'); await A(o, `async(m,a)=>{await m.signup(a);m.vaultSet('ss.plans',{memo:'묵은 자료'});await new Promise(r=>setTimeout(r,2600))}`, { id: 'oldname', email: 'a@b.co', pw: 'long-ago', pw2: 'long-ago' });
  const or = rows.find((x) => x[1] === 'oldname'); PUBLIC.push({ h: or[0], salt: or[5], iter: or[6], ver: or[7], role: 'master', name: '시험' });
  const f1 = await device('/privacy/'); await A(f1, `async(m,a)=>m.login(a[0],a[1])`, [ID, NEW2]);
  g = await device('/privacy/'); await A(g, `async(m,a)=>m.login(a[0],a[1])`, [ID, NEW2]); await g.goto(U + '/password/');
  s = await run(g, N('oldname', NEW2));
  t('다른 계정으로 로그인된 기기에서 옛 아이디를 넣어도 한 번에 끝', s.stock[0] === 'ok' && s.stock[2].includes('방금 넣으신 아이디로'), JSON.stringify(s.stock));
  e = await device('/privacy/'); t('옛 아이디 + 새 비밀번호로 지금 자료가 열림', await A(e, `async(m,a)=>{const r=await m.login('oldname',a);return r.ok&&r.user.role==='master'&&m.vaultGet('ss.plans').n===123}`, NEW2));
  /* 옛 아이디의 첫 줄을 닫음(retired) — 옛 비밀번호로 로그인이 남은 기기 o도 저절로 풀림 */
  t('닫기 전: 옛 로그인이 남은 기기는 묵은 자료를 봄', await A(o, `async(m)=>!!(await m.restoreSession())&&m.vaultGet('ss.plans').memo==='묵은 자료'`));
  const idx = PUBLIC.findIndex((x) => x.h === or[0]); PUBLIC[idx] = { h: or[0], role: 'master', name: '시험', remote: true, retired: true };
  { const k = c.pbkdf2Sync(ID, 'ss-alias', 310000, 32, 'sha256'), iv = c.randomBytes(12), x = c.createCipheriv('aes-256-gcm', k, iv), ct = Buffer.concat([x.update('oldname'), x.final(), x.getAuthTag()]); ALIAS = { iv: iv.toString('base64'), ct: ct.toString('base64') }; }
  const keep = JSON.stringify(files); await o.reload();
  t('닫은 뒤: 그 기기는 로그인이 풀리고 새 비밀번호 안내', await A(o, `async(m)=>(await m.restoreSession())===null&&m.wasMoved()&&!localStorage.getItem('ss.sess')`));
  t('그 기기에서 옛 비밀번호는 막히고 새 비밀번호로 지금 자료', await A(o, `async(m,a)=>{const x=await m.login('oldname','long-ago'),y=await m.login('oldname',a);return !x.ok&&x.error.includes('새 비밀번호')&&y.ok&&y.user.role==='master'&&m.vaultGet('ss.plans').n===123}`, NEW2));
  t('옛 자료 파일은 건드리지 않음', JSON.stringify(files) === keep);
  /* 석스님 상황(12/24 23:16): 두 번째 아이디로 로그인이 남은 기기 f1, 새 기기에서 대문자·빈칸 섞어 로그인 */
  fs.writeFileSync(gatef, mk(NEW2));
  const wl = async (id, pw) => { const w = await device('/wealth/'); await w.waitForSelector('#lid'); await w.fill('#lid', id); await w.fill('#lpw', pw); await w.click('#lf button'); await w.waitForFunction(() => !document.body.classList.contains('locked') || !document.querySelector('#lerr')?.hidden, null, { timeout: 20000 }).catch(() => 0); return w; };
  const w2 = await wl(' ' + ID.toUpperCase() + ' ', NEW2 + ' ');
  t('두 번째 아이디(대문자·빈칸)로 자산관리사가 열림', await w2.evaluate(() => !document.body.classList.contains('locked')));
  t('그 기기는 서버 장부도 함께 열림', await w2.evaluate(async () => (await (await fetch('/api/radar/me')).json()).unlocked));
  t('같은 자료가 보임', await A(w2, `async(m)=>!!(await m.restoreSession())&&m.vaultGet('ss.plans').n===123`));
  await f1.reload(); t('두 번째 아이디로 로그인이 남은 기기는 다시 묻지 않고 이어짐', await A(f1, `async(m)=>!!(await m.restoreSession())&&!m.wasMoved()&&m.vaultGet('ss.plans').n===123`));
  for (const q of ['/stock/?only=retire', '/stock/?only=lab']) { const x = await device(q); t('로그인 ' + q, await A(x, `async(m,a)=>{const r=await m.login(a[0],a[1]);return r.ok&&r.user.role==='master'&&m.vaultGet('ss.plans').n===123}`, [ID[0].toUpperCase() + ID.slice(1), NEW2])); }
  e = await device('/privacy/'); t('틀린 비밀번호는 여전히 막힘', await A(e, `async(m,a)=>!(await m.login(a[0],a[1])).ok`, [ID, 'nope-nope']));
  g = await device(); s = await run(g, N(ID, NEW2)); t('창에 두 번째 아이디를 넣어도 그대로 통과', Object.values(s).every((x) => x[0] === 'ok'), JSON.stringify(s));
  g = await device(); s = await run(g, N('oldname', NEW2)); t('닫은 뒤 창을 다시 눌러도 그대로 통과', Object.values(s).every((x) => x[0] === 'ok'), JSON.stringify(s));
  g = await device(); s = await run(g, N('nobody1', NEW2)); t('없는 아이디는 알려 줌', s.stock[0] === 'bad' && s.stock[2].includes('아이디'));
  g = await device(); for (let i = 0; i < 5; i++) await run(g, N(ID, 'bad-guess' + i, i ? { '#c-server': 'no' } : {})); s = await run(g, N(ID, NEW2)); t('다섯 번 틀리면 막힘', s.server[1] === '잠시 막힘', JSON.stringify(s.server));
  const all = fs.readFileSync(T + '/log', 'utf8') + urls.join('\n'), sec = [OLD_R, OLD_S, OLD_Q, NEW, NEW2];
  t('주소와 서버 기록에 비밀번호 없음', !sec.some((x) => all.includes(x) || all.includes(Buffer.from(x).toString('base64'))));
  if (shots) { const p = await device('/password/', { viewport: { width: 390, height: 844 } }); await p.screenshot({ path: shots + '/5.png' }); const q = await device('/password/', { viewport: { width: 1366, height: 950 }, colorScheme: 'dark' }); await q.screenshot({ path: shots + '/6.png' }); }
  await b.close(); console.log(`통과 ${n - fail} / 실패 ${fail}`);
})().catch((e) => { console.error(e); fail = 1; }).finally(() => { kids.forEach((k) => k.kill()); srv.close(); fs.rmSync(T, { recursive: true, force: true }); process.exit(fail ? 1 : 0); });
