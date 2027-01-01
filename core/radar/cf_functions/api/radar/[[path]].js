// seoks.app/api/radar/* → 레이더 문답 API 서버(Caddy radar.3-34-169-45.sslip.io → 127.0.0.1:8830)로 넘기는 Cloudflare Pages 함수.
// 같은 주소(seoks.app)라 잠금 쿠키(Path=/api/radar, HttpOnly)가 그대로 오간다. 키·비밀번호는 여기 없음(서버가 해시로 확인).
// 원본: 허브 core/radar/cf_functions — 배포기 core/tools/deploy_cf.py가 functions/로 실어 올림(2026-12-08 O-hq-실적레이더 v2).
const UPSTREAM = 'https://radar.3-34-169-45.sslip.io';

export async function onRequest(ctx) {
  const req = ctx.request;
  const u = new URL(req.url);
  // 쓰기는 이 사이트의 화면에서 온 것만. 다른 주소의 화면이 석스님 쿠키를 빌려 쓰지 못하게. 어디서 왔는지 모르는 쓰기에는 쿠키를 넘기지 않는다
  const from = req.headers.get('origin'), bare = req.method !== 'GET' && req.method !== 'HEAD' && !from;
  if (req.method !== 'GET' && req.method !== 'HEAD' && from && from !== u.origin) {
    return new Response(JSON.stringify({ ok: false, error: '다른 주소에서 온 요청' }), { status: 403, headers: { 'content-type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });
  }
  const h = new Headers();
  for (const k of ['cookie', 'content-type', 'accept', 'user-agent', 'x-claude-key']) {  // x-claude-key: 화면 설정에 넣은 키(서버가 그 요청에만 씀)
    const v = req.headers.get(k);
    if (v && !(bare && k === 'cookie')) h.set(k, v);
  }
  h.set('X-Radar-Client-IP', req.headers.get('CF-Connecting-IP') || '');  // 틀린 비밀번호 막기를 사람마다 세려고
  const init = { method: req.method, headers: h, redirect: 'manual' };
  if (req.method !== 'GET' && req.method !== 'HEAD') init.body = await req.text();
  try {
    const r = await fetch(UPSTREAM + u.pathname + u.search, init);
    const out = new Headers();
    for (const k of ['content-type', 'set-cookie', 'cache-control']) {
      const v = r.headers.get(k);
      if (v) out.set(k, v);
    }
    out.set('X-Robots-Tag', 'noindex');
    // 12/12 석스님 '원문을 못 불러왔어요 — Unexpected token <': 서버(qa_api.py)는 늘 JSON만 낸다.
    // JSON이 아닌 응답은 서버가 다시 켜지는 사이 Caddy 502(빈 본문)·HTML 오류 쪽이므로, 화면이 깨지지 않게 JSON 오류로 바꿔 준다.
    const ct = (r.headers.get('content-type') || '').toLowerCase();
    if (!ct.includes('application/json') && r.status !== 204 && r.status !== 304) {
      const code = r.status >= 400 ? r.status : 502;
      return new Response(JSON.stringify({ ok: false, retry: true, error: `레이더 서버가 잠깐 답하지 않음(${r.status}) — 잠시 뒤 다시 시도` }), {
        status: code, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'X-Robots-Tag': 'noindex' } });
    }
    return new Response(r.body, { status: r.status, headers: out });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, error: '레이더 서버에 닿지 못함' }), {
      status: 502, headers: { 'content-type': 'application/json; charset=utf-8' } });
  }
}
