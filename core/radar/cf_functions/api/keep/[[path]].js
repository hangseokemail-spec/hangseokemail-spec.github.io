// seoks.app/api/keep/<앱> — '이 기기 기억' 쿠키(2026-12-19 석스님 "같은 기기일 경우 1년 동안 다시 묻지 마", 전략실 일감 사파리 7일 정리 막기).
// 사파리(ITP)는 7일 넘게 안 연 사이트의 localStorage·스크립트 쿠키를 지울 수 있다. 서버가 내려 준 HttpOnly 쿠키는 그 정리 대상이 아니므로
// localStorage에만 두던 잠금 열쇠를 여기에 한 벌 더 둔다. 화면은 localStorage가 비었을 때 GET으로 되살린다.
//   POST   /api/keep/<앱>  {v:"<문자열>"} → 쿠키 kp_<앱> = AES-GCM(서버 비밀 KEEP_SECRET, HKDF로 앱마다 다른 열쇠) 암호문. 1년(Max-Age=31536000)
//   GET    /api/keep/<앱>  → {ok:true, v} | 404 {ok:false}
//   DELETE /api/keep/<앱>  → 쿠키 지움(로그아웃·'잠그기')
//   GET    /api/keep       → {ok:true, on:<비밀 있음>} (배포 확인용)
// 쿠키에는 비밀번호·해시를 평문으로 두지 않는다 — 서버 비밀로 잠근 암호문(GCM 꼬리표가 서명 몫)만. 비밀은 Cloudflare Pages 비밀 KEEP_SECRET
// (배포기 core/tools/deploy_cf.py가 처음 한 번 만들어 넣음). 비밀을 바꾸면 모든 기기의 쿠키가 한 번에 무효 → 한 번 다시 묻는다.
// 앱 비밀번호를 바꾸면 되살린 값이 맞지 않으므로 화면이 지우고 다시 묻는다(앱마다 같은 규칙).
const YEAR = 31536000;
const APP = /^[a-z0-9-]{1,24}$/;
const enc = new TextEncoder(), dec = new TextDecoder();
const J = (o, status = 200, extra = {}) => new Response(JSON.stringify(o), {
  status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'X-Robots-Tag': 'noindex', ...extra } });
const b64u = a => btoa(String.fromCharCode(...a)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64u = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));

async function keyFor(secret, app) {
  const base = await crypto.subtle.importKey('raw', enc.encode(secret), 'HKDF', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'HKDF', hash: 'SHA-256', salt: enc.encode('seoks-keep-v1'), info: enc.encode('app:' + app) },
    base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
function readCookie(req, name) {
  for (const part of (req.headers.get('cookie') || '').split(';')) {
    const i = part.indexOf('=');
    if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return null;
}
const cookie = (name, val, age) => `${name}=${val}; Max-Age=${age}; Path=/api/keep; HttpOnly; Secure; SameSite=Lax`;

export async function onRequest(ctx) {
  const req = ctx.request, u = new URL(req.url);
  const secret = (ctx.env && ctx.env.KEEP_SECRET) || '';
  const app = u.pathname.replace(/^\/api\/keep\/?/, '').replace(/\/+$/, '');
  if (!app) return J({ ok: true, on: secret.length >= 32 });
  if (!APP.test(app)) return J({ ok: false, error: 'app' }, 400);
  if (secret.length < 32) return J({ ok: false, off: true }, 503);   // 비밀이 아직 없으면 화면은 조용히 localStorage만 쓴다
  const name = 'kp_' + app;
  // 다른 사이트가 이 기기에 쿠키를 심거나 지우지 못하게 — 쓰기는 같은 주소에서 온 것만
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    const o = req.headers.get('origin');
    if (o && o !== u.origin) return J({ ok: false, error: 'origin' }, 403);
  }
  try {
    if (req.method === 'DELETE') return J({ ok: true }, 200, { 'set-cookie': cookie(name, '', 0) });
    if (req.method === 'POST') {
      const body = await req.json().catch(() => ({}));
      const v = typeof body.v === 'string' ? body.v : '';
      if (!v || v.length > 1500) return J({ ok: false, error: 'v' }, 400);
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const ct = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: enc.encode(name) },
        await keyFor(secret, app), enc.encode(JSON.stringify({ v, at: Date.now() }))));
      const out = new Uint8Array(12 + ct.length); out.set(iv); out.set(ct, 12);
      return J({ ok: true }, 200, { 'set-cookie': cookie(name, b64u(out), YEAR) });
    }
    if (req.method === 'GET') {
      const raw = readCookie(req, name);
      if (!raw) return J({ ok: false }, 404);
      let p;
      try {
        const all = unb64u(raw);
        const pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: all.slice(0, 12), additionalData: enc.encode(name) },
          await keyFor(secret, app), all.slice(12));
        p = JSON.parse(dec.decode(pt));
      } catch (e) { return J({ ok: false, bad: true }, 404, { 'set-cookie': cookie(name, '', 0) }); }
      if (!p || typeof p.v !== 'string' || Date.now() - (p.at || 0) > YEAR * 1000) return J({ ok: false }, 404, { 'set-cookie': cookie(name, '', 0) });
      return J({ ok: true, v: p.v });
    }
    return J({ ok: false, error: 'method' }, 405);
  } catch (e) {
    return J({ ok: false, error: 'keep' }, 500);
  }
}
