// seoks.app/api/wealth/* → 레이더 API 서버(같은 서버·같은 잠금 쿠키)로 넘기는 Cloudflare Pages 함수 — 2026-12-09 자산관리사 비중 받기.
// POST /api/wealth/weights(비중 %만, 금액은 서버가 거절) · GET /api/wealth/feed(판단 재료). 키·비밀번호·숫자는 여기 없음.
// 원본: 허브 core/radar/cf_functions — 배포기 core/tools/deploy_cf.py가 functions/로 실어 올림(레이더 함수와 같은 길).
const UPSTREAM = 'https://radar.3-34-169-45.sslip.io';

export async function onRequest(ctx) {
  const req = ctx.request;
  if (req.method !== 'GET' && req.method !== 'POST') {
    return new Response(JSON.stringify({ ok: false, error: 'GET·POST만' }), { status: 405, headers: { 'content-type': 'application/json; charset=utf-8' } });
  }
  const u = new URL(req.url);
  // 쓰기는 이 사이트의 화면에서 온 것만. 다른 주소의 화면이 석스님 쿠키를 빌려 쓰지 못하게. 어디서 왔는지 모르는 쓰기에는 쿠키를 넘기지 않는다
  const from = req.headers.get('origin'), bare = req.method !== 'GET' && req.method !== 'HEAD' && !from;
  if (req.method !== 'GET' && req.method !== 'HEAD' && from && from !== u.origin) {
    return new Response(JSON.stringify({ ok: false, error: '다른 주소에서 온 요청' }), { status: 403, headers: { 'content-type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });
  }
  const h = new Headers();
  for (const k of ['cookie', 'content-type', 'accept', 'user-agent']) {
    const v = req.headers.get(k);
    if (v && !(bare && k === 'cookie')) h.set(k, v);
  }
  h.set('X-Radar-Client-IP', req.headers.get('CF-Connecting-IP') || '');
  const init = { method: req.method, headers: h, redirect: 'manual' };
  if (req.method === 'POST') init.body = await req.text();
  try {
    const r = await fetch(UPSTREAM + u.pathname + u.search, init);
    const out = new Headers();
    for (const k of ['content-type', 'set-cookie']) {
      const v = r.headers.get(k);
      if (v) out.set(k, v);
    }
    out.set('Cache-Control', 'no-store');
    out.set('X-Robots-Tag', 'noindex');
    return new Response(r.body, { status: r.status, headers: out });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, error: '서버에 닿지 못함' }), {
      status: 502, headers: { 'content-type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });
  }
}
