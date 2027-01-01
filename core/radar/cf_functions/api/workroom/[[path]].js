// seoks.app/api/workroom/* → 레이더 API 서버(같은 서버·같은 잠금 쿠키)로 넘기는 Cloudflare Pages 함수 — 2026-12-18 AI 작업실 명령 칸.
// POST /api/workroom/order {text, project?, lead?} · GET /api/workroom/orders · POST /api/workroom/lead {project, lead}
// 받은 명령은 서버 자료 폴더 → 실행기 workroom-order가 비공개 장부 지시서·대장 깨움·텔레그램 '받음'. 키·비밀번호는 여기 없음.
// 원본: 허브 core/radar/cf_functions — 배포기 core/tools/deploy_cf.py가 functions/로 실어 올림.
const UPSTREAM = 'https://radar.3-34-169-45.sslip.io';
const J = (code, obj) => new Response(JSON.stringify(obj), { status: code, headers: { 'content-type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } });

export async function onRequest(ctx) {
  const req = ctx.request;
  if (req.method !== 'GET' && req.method !== 'POST') return J(405, { ok: false, error: 'GET·POST만' });
  const u = new URL(req.url);
  // 쓰기는 이 사이트의 화면에서 온 것만. 다른 주소의 화면이 석스님 쿠키를 빌려 쓰지 못하게. 어디서 왔는지 모르는 쓰기에는 쿠키를 넘기지 않는다
  const from = req.headers.get('origin');
  // beat, scan, ask는 잠금 없이 받는 길이라(확장 프로그램도 씀) 쿠키를 넘기지 않고 받는다
  const open = /\/workroom\/(beat|scan|ask)\/?$/.test(u.pathname);
  if (req.method === 'POST' && !open && from && from !== u.origin) return J(403, { ok: false, error: '다른 주소에서 온 요청' });
  const h = new Headers();
  for (const k of ['cookie', 'content-type', 'accept', 'user-agent']) {
    const v = req.headers.get(k);
    if (v && !((open || (req.method === 'POST' && !from)) && k === 'cookie')) h.set(k, v);
  }
  h.set('X-Radar-Client-IP', req.headers.get('CF-Connecting-IP') || '');
  const init = { method: req.method, headers: h, redirect: 'manual' };
  if (req.method === 'POST') init.body = await req.text();
  try {
    const r = await fetch(UPSTREAM + u.pathname + u.search, init);
    const ct = (r.headers.get('content-type') || '').toLowerCase();
    if (!ct.includes('application/json')) return J(r.status >= 400 ? r.status : 502, { ok: false, retry: true, error: `서버가 잠깐 답하지 않음(${r.status})` });
    return new Response(r.body, { status: r.status, headers: { 'content-type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } });
  } catch (e) {
    return J(502, { ok: false, retry: true, error: '서버에 닿지 못함' });
  }
}
