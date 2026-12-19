// /api/keep Pages 함수 점검(12/19): node core/tools/test_keep_fn.mjs
import { onRequest } from '../radar/cf_functions/api/keep/[[path]].js';
const env = { KEEP_SECRET: 'x'.repeat(40) };
const call = async (method, path, {body, cookie, origin, e=env}={}) => {
  const h = new Headers(); if (cookie) h.set('cookie', cookie); if (origin) h.set('origin', origin); if (body) h.set('content-type','application/json');
  const r = await onRequest({ request: new Request('https://seoks.app' + path, { method, headers: h, body: body && JSON.stringify(body) }), env: e });
  return { s: r.status, j: await r.json(), c: r.headers.get('set-cookie') };
};
const a = (c, m) => { if (!c) { console.log('실패:', m); process.exitCode = 1; } else console.log('통과:', m); };
let r = await call('GET', '/api/keep'); a(r.j.on === true, '건강 on');
r = await call('GET', '/api/keep', { e: {} }); a(r.j.on === false, '비밀 없음 on=false');
r = await call('POST', '/api/keep/brief-lock', { body: { v: 'p@ss' }, e: {} }); a(r.s === 503, '비밀 없으면 503');
r = await call('POST', '/api/keep/brief-lock', { body: { v: 'p@ss' } }); a(r.s === 200 && /HttpOnly; Secure; SameSite=Lax/.test(r.c) && /Max-Age=31536000/.test(r.c), '쿠키 1년 HttpOnly');
const ck = r.c.split(';')[0]; a(!ck.includes('p@ss') && !ck.includes(btoa('p@ss')), '쿠키에 평문 없음');
r = await call('GET', '/api/keep/brief-lock', { cookie: 'a=1; ' + ck }); a(r.j.v === 'p@ss', '되살림');
r = await call('GET', '/api/keep/stock-sess', { cookie: ck.replace('kp_brief-lock', 'kp_stock-sess') }); a(r.s === 404, '다른 앱 이름으로 옮긴 쿠키는 안 열림');
r = await call('GET', '/api/keep/brief-lock', { cookie: ck, e: { KEEP_SECRET: 'y'.repeat(40) } }); a(r.s === 404 && /Max-Age=0/.test(r.c), '비밀 바꾸면 무효+지움');
r = await call('POST', '/api/keep/brief-lock', { body: { v: 'x' }, origin: 'https://evil.example' }); a(r.s === 403, '남의 사이트 쓰기 막음');
r = await call('DELETE', '/api/keep/brief-lock', { origin: 'https://seoks.app' }); a(r.s === 200 && /Max-Age=0/.test(r.c), '지우기');
r = await call('GET', '/api/keep/Bad_App'); a(r.s === 400, '앱 이름 검사');
r = await call('POST', '/api/keep/x', { body: { v: 'a'.repeat(1501) } }); a(r.s === 400, '길이 상한');
r = await call('GET', '/api/keep/brief-lock', { cookie: 'kp_brief-lock=garbage' }); a(r.s === 404, '깨진 쿠키');
const big = await call('POST', '/api/keep/stock-sess', { body: { v: 'a'.repeat(1500) } }); a(big.c.split(';')[0].length < 4000, '최대 쿠키 4KB 안 (' + big.c.split(';')[0].length + ')');
