// seoks.app/api/ai/* → 레이더 API 서버(같은 서버)로 넘기는 Cloudflare Pages 함수 — 2026-12-17 AI 키는 서버 공용 키 하나(석스님 20:18·20:19).
// POST /api/ai/claude {app, …messages} — 누구나 여는 앱(Stock·Picker·단골집·바이오인포)의 Claude 부르기. 서버가 앱·주소마다 하루 상한을 건다.
// 키·비밀번호는 여기 없음. 원본: 허브 core/radar/cf_functions — 배포기 core/tools/deploy_cf.py가 functions/로 실어 올림.
const UPSTREAM = 'https://radar.3-34-169-45.sslip.io';
const J = (code, obj) => new Response(JSON.stringify(obj), { status: code, headers: { 'content-type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } });

export async function onRequest(ctx) {
  const req = ctx.request;
  if (req.method !== 'POST') return J(405, { ok: false, error: 'POST만' });
  const u = new URL(req.url);
  const h = new Headers();
  for (const k of ['cookie', 'content-type', 'accept', 'user-agent']) {
    const v = req.headers.get(k);
    if (v) h.set(k, v);
  }
  h.set('X-Radar-Client-IP', req.headers.get('CF-Connecting-IP') || '');  // 주소마다 하루 상한
  try {
    const r = await fetch(UPSTREAM + u.pathname + u.search, { method: 'POST', headers: h, body: await req.text(), redirect: 'manual' });
    const ct = (r.headers.get('content-type') || '').toLowerCase();
    if (!ct.includes('application/json')) return J(r.status >= 400 ? r.status : 502, { ok: false, fallback: true, error: `서버가 잠깐 답하지 않음(${r.status})` });
    return new Response(r.body, { status: r.status, headers: { 'content-type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } });
  } catch (e) {
    return J(502, { ok: false, fallback: true, error: '서버에 닿지 못함' });
  }
}
