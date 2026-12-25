// Claude API — 12/17 석스님 "AI 키는 서버 공용 키 하나": seoks.app에서는 서버 길(POST /api/ai/claude, 앱·기기마다 하루 상한)로 부른다.
// 서버 길이 안 될 때(다른 주소·서버 오류)만 예전에 넣어 둔 기기 키(계정 암호화 저장소 ss.priv)로 직접 부른다. 키 넣기 칸은 없앴다.
import { settings } from '../ui/dom.js';
import { searchAssets, getUniverse } from './data.js';
import { defaultBtState, newPortfolio } from './nlp.js';

const SERVER = /(^|\.)seoks\.app$/.test(location.hostname);
export function hasKey() { return SERVER; }

/** use: 'parse'(문장 해석·캡처 인식) | 'explain'(백테스트 결과 해석) | 'report'(리포트 요약) — 기기 키로 부를 때만 설정의 모델(서버 길은 서버가 정함) */
export const modelFor = (use) => settings().models?.[use] || settings().model || 'claude-sonnet-5-6';
async function viaServer(body) {
  try {
    const r = await fetch('/api/ai/claude', { method: 'POST', headers: { 'content-type': 'application/json' }, credentials: 'same-origin', body: JSON.stringify({ app: 'stock', ...body }) });
    const j = await r.json().catch(() => null);
    if (r.ok && j && j.content) return { j };
    return { err: (j && j.error) || `서버 ${r.status}`, fallback: !j || j.fallback !== false };
  } catch (e) { return { err: '서버에 닿지 못함', fallback: true }; }
}
async function call({ system, content, maxTokens = 1500, use = 'parse' }) {
  const s = settings();
  const body = { model: modelFor(use), max_tokens: maxTokens, system: [{ type: 'text', text: system, cache_control: { type: 'ephemeral' } }], messages: [{ role: 'user', content }] };
  let srvErr = '';
  if (SERVER) {
    const o = await viaServer(body);
    if (o.j) return (o.j.content || []).map((c) => c.text || '').join('');
    srvErr = o.err;
    throw new Error(srvErr);   // 12/22 석스님 "모든앱의 api키는 서버키 계정 a, 계정 b" — 기기 옛 키로 넘기지 않음
  }
  throw new Error('서버 공용 키는 seoks.app에서만 쓸 수 있어요');
  /* eslint-disable no-unreachable */
  const r = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: {
      'x-api-key': s.apiKey, 'anthropic-version': '2023-06-01', 'content-type': 'application/json',
      'anthropic-dangerous-direct-browser-access': 'true',
    },
    // 시스템 프롬프트는 늘 같아 프롬프트 캐시를 건다(5분 안 재호출 시 그 부분 입력비 약 90%↓, 최소 길이보다 짧으면 그냥 캐시 안 됨 — 2026-12-01 O-hq-시세판정점검)
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    const t = await r.text().catch(() => '');
    if (r.status === 401) throw new Error(srvErr || '기기에 남은 API 키가 맞지 않아요');
    throw new Error(`API 오류 ${r.status} ${t.slice(0, 120)}`);
  }
  const j = await r.json();
  seoksUsage('stock', use, modelFor(use), j.usage);
  return (j.content || []).map((c) => c.text || '').join('');
}
function extractJson(text) {
  const m = text.match(/```(?:json)?\s*([\s\S]*?)```/) || [null, text];
  const s = m[1];
  const i = s.indexOf('{'), k = s.lastIndexOf('}');
  return JSON.parse(s.slice(i, k + 1));
}
function resolveKey(x) {
  if (!x) return null;
  const U = getUniverse();
  const up = String(x).toUpperCase().replace(/\.(KS|KQ)$/, '');
  if (U.byKey.has(up)) return up;
  return searchAssets(String(x), 1)[0]?.k || null;
}

/** 자연어 → 백테스트 상태 */
export async function aiParse(text) {
  const system = `너는 한국어 백테스트 조건을 JSON으로 바꾸는 해석기다. 반드시 JSON 하나만 출력한다.
스키마: {"portfolios":[{"name":string,"kind":"static"|"rank","assets":[{"key":"미국 티커 또는 국내 6자리 코드","w":비중%}],"rank":{"group":"US_STOCK"|"KR_STOCK"|"US_ETF"|"KR_ETF","metric":"mcap"|"mom"|"lowvol"|"f:rev_yoy"|"f:rev_qoq"|"f:oi_yoy"|"f:oi_qoq"|"f:ni_yoy"|"f:ni_qoq"|"f:eps_yoy"|"f:eps_qoq"|"f:opm"|"f:npm","from":1,"top":N,"lookback":개월,"skip":개월,"weighting":"equal"|"mcap"|"invvol","maxW":null|%,"exclude":[],"ff":null|{"key":"rev_yoy"|"opm"|… 실적 지표(f: 없이),"min":%}},"rebalance":"none"|"M"|"Q"|"S"|"A"|"band","band":{"abs":%p,"rel":%,"cap":%},
"timing":null|{"kind":"switch"|"trigger"|"scale","signal":"SPY"|"QQQ"|"069500"|"self"|"each"|티커,"sell":규칙|null,"buy":규칙|null,"rule":규칙(trigger일 때),"to":"BIL"|"SHY"|"IEF"|"TLT"|"CASH"|"153130"|"148070","check":"D"|"M","startIn":true|false,"cooldown":거래일,"targetVol":%}}],
"규칙" 형식: {"type":"ma","n":숫자,"unit":"d"|"m","op":"below"|"above"} | {"type":"cross","fast":50,"slow":200,"op":"dead"|"golden"} | {"type":"ret","n":개월,"unit":"m","op":"below"|"above","th":0|"cash"} | {"type":"dd","th":-15,"op":"below"|"above"} | {"type":"rsi","n":14,"op":"below"|"above","th":30} | {"type":"vix","op":"above"|"below","th":30} | {"type":"bb","n":20,"k":2,"op":"belowLower"|"aboveUpper"} | {"type":"macd","op":"bear"|"bull"} | {"type":"trail","th":-10}
rank에는 "excludeCats":["lev","inv","bond","cash","cmdty","single","cc"](레버리지·인버스·채권·현금성·원자재·단일종목·커버드콜 제외)와 "universe":[후보로만 쓸 티커] 도 쓸 수 있다.
"period":{"preset":"Ny"|"Nm"|"max"|null,"start":"YYYY-MM"|null,"end":"YYYY-MM"|null},"currency":"KRW"|"USD","initial":숫자,"flow":{"type":"none"|"contribute"|"withdraw"|"withdrawPct","amount":숫자,"pct":숫자,"freq":"M"|"Q"|"A","growth":%},"reinvest":true|false,"feeBp":숫자,"benchmark":"SPY"|"QQQ"|"069500"|티커|null,
"said":[사용자가 직접 말한 항목: "period","assets","rank","rebalance","initial","currency","flow","benchmark"],"defaulted":[기본값으로 채운 항목],"warnings":[못 하는 요청이 있으면 한국어로 짧게]}
비교 대상은 "benchmarks":[티커 최대 6개]로 준다.
규칙: 최대 3개 포트폴리오. 비중 합은 100. 순위 전략의 리밸런싱은 M/Q/S/A만. 기간을 말하지 않으면 {"preset":"10y"}. 시작 금액을 말하지 않으면 원화 10000000 또는 달러 10000. 벤치마크는 미국 자산 위주면 SPY, 국내 위주면 069500.`;
  const out = extractJson(await call({ system, content: text }));
  const st = { ...defaultBtState(), ...out };
  st.portfolios = (out.portfolios || []).slice(0, 3).map((p, i) => {
    const base = newPortfolio(p.name || `포트폴리오 ${i + 1}`);
    const assets = (p.assets || []).map((a) => ({ key: resolveKey(a.key), w: +a.w || 0 })).filter((a) => a.key);
    return { ...base, ...p, assets, rank: { ...base.rank, ...(p.rank || {}) }, band: { ...base.band, ...(p.band || {}) } };
  });
  if (!st.portfolios.length) st.portfolios = [newPortfolio('포트폴리오 1')];
  st.benchmark = out.benchmark ? resolveKey(out.benchmark) : null;
  st.benchmarks = (out.benchmarks || (out.benchmark ? [out.benchmark] : [])).map(resolveKey).filter(Boolean).slice(0, 6);
  if (!st.benchmark && st.benchmarks.length) st.benchmark = st.benchmarks[0];
  st.meta = { said: out.said || [], defaulted: out.defaulted || [], ai: true };
  const empty = !st.portfolios.some((p) => p.kind === 'rank' || p.assets.length);
  return { state: st, report: { said: st.meta.said, defaulted: st.meta.defaulted, warnings: out.warnings || [], empty, ai: true } };
}

/** 계좌 캡처 이미지(여러 장) → 보유 종목 목록 */
export async function aiReadHoldings(images) {
  const system = `너는 한국 증권사·자산관리 앱의 계좌 캡처에서 보유 종목 표를 읽는다. JSON 하나만 출력한다.
스키마: {"account":{"broker":문자열|null,"name":문자열|null,"currency":"KRW"|"USD"|null},"total":화면의 총자산 숫자|null,"holdings":[{"name":"화면에 보이는 종목명","ticker":"보이면 티커/코드, 아니면 null","quantity":숫자|null,"avgPrice":숫자|null,"price":숫자|null,"value":평가금액 숫자|null,"weightPct":비중%|null,"currency":"KRW"|"USD"|null,"returnPct":수익률%|null,"confidence":0~1}],"cash":[{"currency":"KRW"|"USD","amount":숫자}]}
규칙: 숫자는 쉼표·단위 없이(₩·$ 빼고). 수량이 안 보이고 비중(%)만 보이면 weightPct만 채운다. "KRW"·"현금"·"예수금" 행은 holdings가 아니라 cash로. 계좌번호·이름 같은 개인정보는 출력하지 않는다. 확실하지 않은 값은 null로 두고 confidence를 낮춘다. 여러 장이면 같은 계좌의 이어진 화면으로 보고 중복 행은 한 번만.`;
  const content = [...images.map((im) => ({ type: 'image', source: { type: 'base64', media_type: im.type, data: im.data } })), { type: 'text', text: '보유 종목을 읽어 줘.' }];
  return extractJson(await call({ system, content, maxTokens: 3000 }));
}

// ------------------------------------------------------------------ 결과 해석(2026-11-27)
// 둘 다 사용자가 단추를 눌렀을 때만 부른다. 보내는 것은 화면에 보여 주는 payload 그대로다.
const EXPLAIN_RULES = `규칙:
- 숫자는 받은 자료에 있는 것만 쓴다. 새 숫자를 지어내지 않는다. 퍼센트는 받은 값을 그대로 옮긴다.
- 원인은 자료로 뒷받침되는 것만 말하고, 시장 사건(금리 인상, 코로나 급락 등)으로 설명할 때는 "~였던 때라"처럼 짧게 붙인다. 확실하지 않으면 "~로 보인다".
- 쉬운 한국어 해요체. 전문용어는 처음 나올 때 괄호로 풀이. 한 항목은 1~2문장.
- 특정 종목을 새로 사라·팔라고 권하지 않는다(투자 권유 아님). 대신 '확인해 볼 것'으로 말한다.
- 반드시 JSON 하나만 출력한다.`;

/** 백테스트 결과 숫자 → 규칙으로는 못 하는 해석(왜 뒤졌나, 무엇이 어떤 상황에 강한가) */
export async function aiExplainBacktest(payload) {
  const system = `너는 포트폴리오 백테스트 결과를 개인 투자자에게 풀어 설명하는 분석가다. 받은 결과 숫자만 보고 해석한다.
출력 스키마: {"summary":"전체 결론 1~2문장","gaps":[{"when":"기간(예: 2022년, 2020.02~2020.03)","who":"포트폴리오 이름","vs":"비교 대상 이름","diff":"차이(받은 숫자, 예: −8.1%p)","why":"왜 그런지"}],"regimes":[{"who":"포트폴리오 이름","strong":"강했던 상황","weak":"약했던 상황"}],"watch":["앞으로 확인해 볼 것"]}
gaps는 비교 대상보다 크게 뒤졌거나 앞선 구간 가운데 중요한 것 2~5개(뒤진 구간을 먼저). regimes는 포트폴리오마다 하나. watch는 1~3개.
${EXPLAIN_RULES}`;
  return extractJson(await call({ system, content: `백테스트 결과(JSON):\n${JSON.stringify(payload)}`, maxTokens: 4000, use: 'explain' }));
}

/** 리포트 한 장(비율만) → "그래서 지금 무엇을 해야 하나" */
export async function aiReportSummary(payload) {
  const system = `너는 개인의 은퇴·자산 계획을 한 장으로 읽고 다음 행동을 정리해 주는 재무 코치다. 받은 자료는 금액 없이 비율·나이·연도만 있다.
출력 스키마: {"headline":"지금 상황 한 문장","actions":[{"do":"할 일(구체적으로, 받은 숫자로)","why":"왜"}],"keep":"지금 잘하고 있어서 유지할 것 한 문장","watch":"조심할 것 한 문장"}
actions는 중요한 순서로 1~3개. 이미 충분하면 '유지·점검' 위주로 쓴다. 금액은 쓰지 않는다(받지 않았으므로) — 비율·%p·년으로만 말한다.
${EXPLAIN_RULES}`;
  return extractJson(await call({ system, content: `리포트 자료(JSON):\n${JSON.stringify(payload)}`, maxTokens: 3000, use: 'report' }));
}

// 질문하기 사용량 한 줄(숫자만, 질문·답 내용 없음) → 서버 /usage. seoks.app에서만. 실패해도 화면은 그대로(주문 O-hq-질문사용량 12/1)
function seoksUsage(app, feature, model, u) {
  try {
    if (location.hostname !== 'seoks.app' || !u) return;
    const P = { 'claude-fable-5-2': [10, 50, 12.5, 1], 'claude-opus-5-6': [4, 20, 5, 0.2], 'claude-sonnet-5-6': [2, 10, 2.5, 0.1], 'claude-haiku-5-5': [0.1, 0.5, 0.125, 0.01] };
    const p = P[model] || P['claude-opus-5-6'];
    const i = u.input_tokens || 0, o = u.output_tokens || 0, cw = u.cache_creation_input_tokens || 0, cr = u.cache_read_input_tokens || 0;
    const usd = (i * p[0] + o * p[1] + cw * p[2] + cr * p[3]) / 1e6;
    fetch('https://picker-api.3-34-169-45.sslip.io/usage', { method: 'POST', mode: 'no-cors', keepalive: true, headers: { 'Content-Type': 'text/plain' },
      body: JSON.stringify({ app, feature, model: String(model || '').slice(0, 40), in: i, out: o, cache_write: cw, cache_read: cr, usd: +usd.toFixed(6) }) }).catch(() => {});
  } catch (e) { /* 기록 실패는 무시 */ }
}
