/* 석스 자산관리사 2판(2026-12-10) — 서버 장부·판단 카드·바뀐 기록·앱 안 백테스트·알림 단추.
   석스님 12/10 13:14~13:25: "계좌 구성은 데이터베이스에 담아두고 매일매일 기록해 … 뭘 언제 어떻게 바꾸는지" · "판단은 여기서(구독 Claude)"
   · "백테스트도 아예 여기 붙여.. 읽어오는데 시간 걸리게 하지 말고" · "검은색이었다가 흰색으로 바뀌는거 너무 어색해".
   정본은 비공개 장부(seoks-ledger wealth/db) — 이 파일은 공개 저장소라 보유·숫자를 담지 않는다(화면에서만 받아 그린다). */
import { esc, fmtPct } from '../stock/js/ui/format.js';
import { runBacktest } from '../stock/js/core/engine.js';
import { computeMetrics, drawdown } from '../stock/js/core/metrics.js';
import { assetInfo } from '../stock/js/core/data.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const pct = (x, d = 1) => fmtPct(x, d);
export const fmtWhen = (iso) => { const d = new Date(iso); if (isNaN(d)) return String(iso || '').slice(0, 16).replace('T', ' '); const p = (x) => String(x).padStart(2, '0'); return `${d.getMonth() + 1}/${d.getDate()} ${p(d.getHours())}:${p(d.getMinutes())}`; };

/* ------------------------------------------------------------------ 장부 주고받기 */
export const BOOK = { on: false, data: null, at: 0, err: null };
/* 12/14 석스님 "50일선에 닿으면 … 가격이 얼마가 되는지 현재 가격과 차이가 얼만지" — 'N일선' 글 바로 뒤에 (선 가격, 현재가보다 ±차이 · ±%).
   숫자는 서버 core/wealth/ma_levels.py가 매 거래일 종가 뒤 계산(장부 wealth/ma_levels.json → 거울 ma_levels). 틀은 파이썬 phrase()와 같음.
   부호 = 선 − 기준일 종가(−면 선이 그 종가보다 아래) — 장중 값이 아니라 종가 기준이라 '현재가' 대신 'M/D 종가'(12/14 두 번째 시각). 종가가 묵었으면 숫자 대신 '종가 갱신 전', 거래일이 모자라면 '계산 불가'. */
const MA_RE = /(?<![0-9])(20|50|60|100|120|150|200)일\s?(?:이동평균)?선(?!\s?\()/g;
const maMoney = (v, cur) => (cur === 'KRW' ? `${Math.round(v).toLocaleString('en-US')}원` : `${v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}달러`);
const maSign = (v) => (v > 0 ? '+' : v < 0 ? '−' : '±');
const maMD = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(d || '')); return m ? `${+m[2]}/${+m[3]}` : '마지막'; };
/* 화면에서 한 번 더: 서버가 신선하다고 적었어도 기준일이 오늘보다 6일 넘게 앞서거나 미래면 숫자를 막음(서버 작업이 멈춘 날 대비) */
const maOld = (d) => { const t = Date.parse(`${String(d || '').slice(0, 10)}T00:00:00+09:00`); if (!t) return true; const age = (Date.now() - t) / 864e5; return age > 6 || age < -1; };
export function maPhrase(n, r, now = true) {
  if (!r || r.missing) return `${n}일선(시세 없음)`;
  if ((r.warn || []).includes('unchecked')) return `${n}일선(기준일 확인 못 함 — 숫자 표시 안 함)`;
  if (r.fresh === false || (now && maOld(r.asof))) return `${n}일선(종가 갱신 전 — 기준 ${r.asof})`;
  const m = (r.ma || {})[String(n)];
  if (!m) return `${n}일선(계산 불가 — 거래일 부족)`;
  const cur = r.cur || 'USD', gap = (r.warn || []).includes('gap') ? ' · 이상값 의심' : '';
  return `${n}일선(${maMoney(m.level, cur)}, ${maMD(r.asof)} 종가보다 ${maSign(m.diff)}${maMoney(Math.abs(m.diff), cur)} · ${maSign(m.pct)}${Math.abs(m.pct).toFixed(1)}%${gap})`;
}
export const maRec = (t) => BOOK.data?.ma_levels?.tickers?.[String(t || '').split(':').pop().trim()] || null;
const MA_OTHER = /S&P|SPY|QQQ|나스닥|코스피|코스닥|다우|지수|시장|VIX/;   // 바로 앞에 이게 있으면 다른 대상의 선 — 그대로
export function maNote(text, t) {
  const s = text == null ? '' : String(text), k = String(t || '').split(':').pop().trim();
  if (!k || !s.includes('일')) return s;
  const r = maRec(k) || { missing: true };
  return s.replace(MA_RE, (all, n, off) => (MA_OTHER.test(s.slice(Math.max(0, off - 14), off)) ? all : maPhrase(n, r)));
}
let early = null, editVersion = 0;
const askBook = () => fetch('/api/wealth/book', { cache: 'no-store', signal: AbortSignal.timeout(20000) }); /* 답 없는 서버를 끝없이 기다리지 않게 */
/* 로그인을 되살리는 동안 장부를 미리 받아 둠(12/25 첫 숫자를 앞당김). 30초 안에 처음 한 번만 쓰고, 그 사이 무엇이든 저장하면 버린다 */
export function warmBook() { early = { at: Date.now(), r: askBook() }; early.r.catch(() => {}); return early.r.then((r) => (r.ok ? r.clone().json() : null)).then((j) => j?.book || null).catch(() => null); }
export async function getBook() {
  try {
    const e = early, version = editVersion; early = null;
    const r = await (e && Date.now() - e.at < 3e4 ? e.r.catch(askBook) : askBook());
    if (!r.ok) { BOOK.on = false; BOOK.err = r.status === 401 ? '잠금' : `서버 ${r.status}`; return null; }
    const j = await r.json();
    if (version !== editVersion) return null;
    BOOK.on = true; BOOK.data = j.book || null; BOOK.at = Date.now(); BOOK.err = null;
    return BOOK.data;
  } catch (e) { BOOK.on = false; BOOK.err = '서버에 닿지 못함'; return null; }
}
export async function postBook(body) {
  early = null;
  const r = await fetch('/api/wealth/book', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  let j = {}; try { j = await r.json(); } catch { /* 빈 응답 */ }
  if (!r.ok || !j.ok) throw Object.assign(new Error(j.error || `서버 ${r.status}`), { status: r.status });
  if (body.kind === 'edit') editVersion++;
  return j;
}
export function latestEdit(account, now = Date.now()) {
  const changes = (BOOK.data?.changes || []).filter(c => c.account === account && c.kind === 'edit');
  const undone = new Set(changes.map(c => c.undo_of));
  return changes.find(c => c.eid && c.edit && !c.undo_of && !undone.has(c.eid) && Date.parse(c.ts) >= now - 7 * 864e5);
}
/* 못 보낸 것은 금고(ss.wealth.v2.outbox)에 — 다음에 열 때·돌아올 때 다시 */
export async function flushOutbox(D, save) {
  const box = D.outbox || []; if (!box.length) return 0;
  let sent = 0;
  while (box.length) {
    try { await postBook(box[0].body); box.shift(); sent++; }
    catch (e) { if (e.status === 400) { box.shift(); continue; } break; }
  }
  D.outbox = box; save();
  return sent;
}

/* 서버 장부 → 화면 계좌 모양({id,name,cur,cash,holdings[{key,name,qty,avg,cur}],shotAt}) */
export function accountsFromBook(b) {
  if (!b) return null;
  const hold = b.holdings?.accounts || {};
  return (b.accounts?.accounts || []).map((a) => {
    const h = hold[a.id] || {}, rows = (h.holdings || []).map((x) => ({ key: String(x.ticker), name: x.name || x.ticker, qty: +x.qty || 0, avg: x.avg ?? null, cur: x.cur === 'USD' ? 'USD' : 'KRW' }));
    const usd = rows.filter((x) => x.cur === 'USD').length;
    return { id: a.id, name: a.name || a.id, owner: a.owner, kind: a.kind, cur: a.cur || (usd > rows.length / 2 ? 'USD' : 'KRW'), cash: h.cash || {}, holdings: rows, shotAt: h.updated || null, fp: h.fp || '', src: h.source || null, server: true };
  });
}

/* ------------------------------------------------------------------ 새 판단 표시(JUDGE 12절) — 이 기기에 본 판단 id + 장부 '봤음' */
const SEENK = 'wealth.seenJ';
const seenSet = () => { try { return new Set(JSON.parse(localStorage.getItem(SEENK) || '[]')); } catch { return new Set(); } };
export const isNewJ = (j) => !!(j?.id && !seenSet().has(j.id) && !BOOK.data?.acks?.[j.id]);
export function markSeenJ(j) {
  if (!j?.id || !isNewJ(j)) return;
  try { const s = seenSet(); s.add(j.id); localStorage.setItem(SEENK, JSON.stringify([...s].slice(-300))); } catch { /* 없음 */ }
  postBook({ op: 'ack', id: j.id, what: 'judgment' }).catch(() => {});
}
export const newJudgments = (b) => Object.values(b?.judgments || {}).map((e) => e?.latest).filter(isNewJ);
const KSTF = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false });
export const fmtFull = (iso) => { const d = new Date(iso); if (isNaN(d)) return String(iso || '').slice(0, 16).replace('T', ' '); return KSTF.format(d).replace(',', '').slice(0, 16); }; /* 판단 시각은 늘 KST */

/* ------------------------------------------------------------------ 첫 화면 세 줄(JUDGE 7절) */
export function topLines(b, sc) {
  const J = b?.judgments || {}, j = (J[sc === 'all' ? 'all' : sc] || J.all)?.latest;
  const doNow = arr(j?.do_now)[0];
  const doTxt = typeof doNow === 'string' ? doNow : doNow?.what || doNow?.text || '';
  const dates = [];
  for (const k of Object.keys(J)) for (const w of arr(J[k]?.latest?.watch)) { const d = typeof w === 'string' ? (w.match(/\d{4}-\d{2}-\d{2}|\d{1,2}\/\d{1,2}/) || [])[0] : w?.date; if (d) dates.push({ d, what: typeof w === 'string' ? w : w.what || '' }); }
  const iso = (d) => (/\//.test(d) ? `${new Date().getFullYear()}-${d.split('/').map((x) => x.padStart(2, '0')).join('-')}` : d);
  const t = new Date().toISOString().slice(0, 10);
  const next = b?.scoreboard?.next_decision || dates.map((x) => ({ ...x, iso: iso(x.d) })).filter((x) => x.iso >= t).sort((a, c) => a.iso.localeCompare(c.iso))[0];
  const sb = b?.scoreboard;
  const nj = newJudgments(b).length;
  return `${nj ? `<p class="newj"><span class="pill new">새 판단 ${nj}건</span> <span class="sub">아래 판단 카드·계좌에서 보세요</span></p>` : ''}<section class="three" aria-label="오늘 요약">
    <div><span class="k">지금 할 일</span><b>${esc(doTxt || (j ? '할 일 없음' : '판단 대기 중'))}</b>${!doTxt && j?.headline ? `<span class="sub"> — ${esc(j.headline)}</span>` : ''}</div>
    <div><span class="k">다음 결정일</span><b>${next ? esc(typeof next === 'string' ? next : `${next.d || next.date || ''} ${next.what || ''}`) : '정해진 날 없음'}</b></div>
    <div><span class="k">성적표</span><b>${esc(sb?.line || (sb?.n != null ? `판단 ${sb.n}건 채점${sb.hit != null ? ` · 맞음 ${pct(sb.hit, 0)}` : ''}` : '아직 결과 없음 — 1·3개월 뒤부터 나와요'))}</b>${sb?.n != null && sb.n < 30 ? '<span class="sub"> (30건 미만 — 참고)</span>' : ''}</div>
  </section>`;
}

/* ------------------------------------------------------------------ 판단 카드(장부 판단 — JUDGE 3절 틀) */
const vCls = (v) => (/손볼|뺀다|줄인|보유 안 함|매우 높음/.test(v || '') ? 'warn' : /괜찮음|유지|더 산다/.test(v || '') ? 'ok' : '');
const txt = (x) => (x == null ? '' : typeof x === 'string' || typeof x === 'number' ? String(x) : x.text || x.what || x.why || x.line || JSON.stringify(x));
function li(list, cls = 'list') { const a = arr(list); return a.length ? `<ul class="${cls}">${a.map((x) => `<li>${typeof x === 'object' && x?.date ? `<b class="num">${esc(x.date)}</b> ` : ''}${esc(typeof x === 'object' && x?.date ? x.what || '' : txt(x))}</li>`).join('')}</ul>` : ''; }
function stockHtml(s, nm) {
  const mine = s.mine || s.i_would || s.call || {}, call = typeof mine === 'string' ? mine : mine.call || mine.action || '', why = typeof mine === 'string' ? s.why || '' : mine.why || '';
  const parts = [['펀더멘털', s.fundamental], ['센티멘털', s.sentiment], ['매크로', s.macro], ['강점', s.strength], ['약점', s.weakness]].filter(([, v]) => v);
  const vote = s.hold_vote;
  return `<details class="stk"><summary><b>${esc(nm(s.key || s.ticker))}</b> <span class="pill ${vCls(call)}">${esc(call || '–')}</span> <span class="sub">${esc(why)}</span></summary>
    <dl class="kv">${parts.map(([k, v]) => `<dt>${k}</dt><dd>${esc(txt(v))}</dd>`).join('')}${vote ? `<dt>표결</dt><dd>${esc(arr(vote.votes || vote).map((v) => (typeof v === 'object' ? `${v.lens || ''} ${v.vote || ''}${v.prob != null ? ` ${v.prob}%` : ''}` : v)).join(' · '))}${vote.prob != null ? ` — 보유 안 함 확률 ${esc(vote.prob)}%` : ''}</dd>` : ''}${s.pledge ? `<dt>약정</dt><dd>${esc(txt(s.pledge))}</dd>` : ''}</dl></details>`;
}
function altHtml(alts, i) {
  const a = alts[i]; if (!a) return '';
  const w = a.weights || a.w || null, bt = a.backtest || {};
  const q = w ? Object.entries(w).map(([k, v]) => `${k}:${v}`).join(',') : '';
  const row = (lbl, m, c) => (m != null || c != null ? `<tr><td>${lbl}</td><td class="r num">${m == null ? '–' : esc(m)}</td><td class="r num">${c == null ? '–' : esc(c)}</td></tr>` : '');
  return `<div class="alt">${a.why ? `<p>${esc(a.why)}</p>` : ''}
    <div class="grid half"><div><h3>뺀다</h3>${li(a.out || a.remove) || '<p class="sub">없음</p>'}</div><div><h3>넣는다</h3>${li(a.in || a.add) || '<p class="sub">없음</p>'}</div></div>
    ${bt && (bt.mdd != null || bt.alt_mdd != null) ? `<table class="mini"><thead><tr><th></th><th class="r">MDD</th><th class="r">CAGR</th></tr></thead><tbody>${row('지금', bt.mdd, bt.cagr)}${row('대안', bt.alt_mdd, bt.alt_cagr)}${row('위기 구간', bt.crisis, bt.alt_crisis)}</tbody></table>` : ''}
    <div class="row">${q ? `<button type="button" class="btn small gold" data-btw="${esc(q)}" data-btn="${esc(a.direction || a.name || '대안')}">백테스트로 보기 ›</button>` : ''}${arr(a.in || a.add).slice(0, 2).map((t) => { const k = typeof t === 'string' ? t.split(/[\s(]/)[0] : t.key || t.ticker; return k ? `<a class="btn small" href="/chart/view.html#${encodeURIComponent(k)}" target="_blank" rel="noopener">${esc(k)} 차트</a>` : ''; }).join('')}</div></div>`;
}
/* 12/23 석스님 "아스트라가 뭘 반대하면 그 근거도 같이 알려줘" — 의견이 갈린 곳: 누가·무엇을·근거·채택하지 않은 이유(JUDGE.md 5-1절). 판단 파일의 split이 먼저, 없으면 첫 화면 정리(screen.split)의 같은 판단 것 */
export function splitsOf(latest, S = BOOK.data?.screen) {
  if (!latest) return [];
  return Array.isArray(latest.split) ? latest.split : arr(S?.split).filter((x) => x.jid && x.jid === latest.id);
}
export const splitHtml = (L) => arr(L).map((x) => `<li class="sp"><p class="sp-h"><b>${esc(x.on)}</b><span>결정: ${esc(x.ours)}</span></p><p class="sp-w"><b>${esc(x.who)}</b> ${esc(x.say)}${x.blind ? '<small>계좌를 모르고 종목만 본 의견</small>' : ''}</p><dl><div><dt>반대한 근거</dt><dd>${esc(x.why)}</dd></div><div><dt>채택하지 않은 이유</dt><dd>${esc(x.not_taken)}</dd></div></dl></li>`).join('');
function councilHtml(c) {
  const a = arr(c); if (!a.length) return '';
  return `<details class="council"><summary>위원별 의견 ${a.length}명</summary>${a.map((m) => `<div class="member"><div class="spread"><b>${esc(m.lens || m.member || m.name || '위원')}</b><span class="pill ${vCls(m.conclusion || m.verdict)}">${esc(m.conclusion || m.verdict || '')}${m.prob != null ? ` · ${esc(m.prob)}%` : ''}</span></div>
    ${m.evidence || m.why ? `<p><span class="k">근거</span> ${esc(txt(m.evidence || m.why))}</p>` : ''}${m.worry ? `<p><span class="k">걱정</span> ${esc(txt(m.worry))}</p>` : ''}${m.alt || m.alternative ? `<p><span class="k">대안</span> ${esc(txt(m.alt || m.alternative))}</p>` : ''}${arr(m.sources).length ? `<p class="cap">${esc(arr(m.sources).join(' · '))}</p>` : ''}</div>`).join('')}</details>`;
}
/* JUDGE 9절 — 걸어 둔 트리거: 발동은 맨 위 빨간 띠(봤음 누를 때까지), 대기는 '이 구간에 오면 이렇게' */
/* trigger_watch.py cond 모양 → 사람 말 */
function condTxt(c) {
  if (!c || typeof c !== 'object') return txt(c);
  const v = c.value;
  return ({ price_above: `${v} 위`, price_below: `${v} 아래`, price_range: `${c.lo}~${c.hi}`, ma_gap: `${c.ma}일선 이격 ${c.op || ''} ${v}%`, from_high: `52주 고점 −${v}% 이상`, indicator: `${c.op || ''} ${v}`, eps_cut: `EPS 추정 30일 −${v}% 이상` })[c.type] || txt(c);
}
const fired = (t) => /발동|fired/.test(t.state || t.status || '');
/* 이번에 울린 뒤에 누른 '봤음'만 — 지난 울림의 봤음이 새 울림의 띠와 단추를 숨기지 않게(서버 wbase.acked와 같게) */
/* '봤음'은 트리거 이름이 아니라 이번 울림에 — 옛 화면에서 눌러도 그 뒤에 새로 울린 할 일이 사라지지 않게 */
const ackKey = (t) => (t.fire_id ? `${t.fire_id}:${t.id}` : t.id);
/* 울린 카드의 할 일 — 지나쳤거나 되돌아왔으면 휴대폰과 같은 그 단계의 말 */
const doTxt = (t) => (!fired(t) ? t.action : t.fired_say || (/^(past|back)$/.test(t.stage || '') && t.say_now) || t.action);
export function ackedNow(t, acks) {
  if (acks?.[ackKey(t)]) return true;
  const at = acks?.[t.id], since = t.fired_ts || t.fired_at;
  if (!at) return false;
  const a = Date.parse(at), s = Date.parse(since);
  return !isFinite(a) || !isFinite(s) || Math.floor(a / 6e4) >= Math.floor(s / 6e4);
}
function trigHtml(trigs, acks) {
  const T = arr(trigs); if (!T.length) return '';
  const hot = T.filter((t) => fired(t) && !ackedNow(t, acks)), wait = T.filter((t) => !fired(t));
  const one = (t) => `${esc(txt(t.target || t.ticker || ''))}${t.cond || t.condition ? ` — ${esc(maNote(condTxt(t.cond || t.condition), t.target || t.ticker))}` : ''}${doTxt(t) ? ` → <b>${esc(txt(doTxt(t)))}</b>` : ''}`;
  return `${hot.map((t) => `<div class="fire" role="alert"><b>트리거 발동</b> ${one(t)}${t.now ? `<br><span>지금: ${esc(txt(t.now))}</span>` : ''}${t.if_not || t.risk ? `<br><span>안 하면: ${esc(txt(t.if_not || t.risk))}</span>` : ''}<br><button type="button" class="btn small" data-ack="${esc(ackKey(t))}">확인</button></div>`).join('')}
    ${wait.length ? `<details class="trig"><summary>걸어 둔 트리거 ${wait.length}개 — 이 구간에 오면 이렇게</summary><ul class="list">${wait.map((t) => `<li>${one(t)}${t.until || t.expires ? ` <span class="cap">~${esc(t.until || t.expires)}</span>` : ''}${t.why || t.basis ? `<br><span class="sub">${esc(txt(t.why || t.basis))}</span>` : ''}</li>`).join('')}</ul></details>` : ''}`;
}
/* 장부 판단 칸 이름 맞추기(12/10 — 판단 쪽이 쓴 칸: stocks[].me·fund·senti·beta_qqq·hold_vote{probs,avg,result}, alternatives[].dir·when·beta, risk·council 객체) */
const RISKK = { beta_now: '포트 베타', mix: '구성', overlap: '겹침', fx: '환율', crisis: '위기 낙폭', roles: '계좌 역할', level: '수준', why: '이유' };
function riskTxt(r) {
  if (!r || typeof r !== 'object') return r;
  return Object.entries(r).map(([k, v]) => `${RISKK[k] || k}: ${v && typeof v === 'object' ? Object.entries(v).map(([a, b]) => `${a} ${b}${typeof b === 'number' && k === 'mix' ? '%' : ''}`).join(', ') : v}`).join(' / ');
}
function normJ(j0) {
  if (!j0) return j0;
  const j = { ...j0 };
  j.risk = riskTxt(j.risk);
  j.stocks = arr(j.stocks).map((s0) => {
    const s = { ...s0 };
    if (!s.mine && s.me) s.mine = typeof s.me === 'string' ? { call: s.me.split(/[—\-:]/)[0].trim().slice(0, 14), why: s.me } : s.me;
    s.fundamental = s.fundamental || s.fund; s.sentiment = s.sentiment || s.senti;
    if (s.beta_qqq != null && !String(s.weakness || '').includes('베타')) s.strength = `${s.strength ? `${txt(s.strength)} · ` : ''}베타(QQQ 대비) ${s.beta_qqq}`;
    const v = s.hold_vote;
    if (v && Array.isArray(v.probs)) s.hold_vote = { votes: v.probs.map((p, i) => ({ lens: `위원 ${i + 1}`, prob: p })), prob: v.avg != null ? Math.round(v.avg) : null, result: v.result };
    return s;
  });
  j.alternatives = arr(j.alternatives).map((a0) => ({ ...a0, direction: a0.direction || a0.dir || a0.name, why: [a0.why, a0.when ? `언제: ${a0.when}` : '', a0.beta ? `베타: ${a0.beta}` : ''].filter(Boolean).join(' · ') }));
  j.council = arr(j.council).map((m) => ({ ...m, lens: [m.model, m.lens].filter(Boolean).join(' — ') || m.lens, conclusion: m.conclusion || [m.verdict, m.headline].filter(Boolean).join(' — '), alt: m.alt || m.alternative || (Array.isArray(m.alternatives) ? m.alternatives.map(txt).join(' / ') : m.alternatives), evidence: m.evidence || m.why || (Array.isArray(m.do_now) ? m.do_now.join(' · ') : m.do_now) }));
  return j;
}
export function judgeCard(entry, { fpNow = '', nameOf = (k) => k, title = '판단', triggers = [], acks = {} } = {}) {
  const j = normJ(entry?.latest);
  const tg = trigHtml(triggers, acks);
  if (!j) return `<section class="card judge"><h2>${esc(title)}</h2>${tg}<p class="sub">아직 판단이 없어요. 보유가 바뀌면 새 판단이 여기에 떠요.</p></section>`;
  const waiting = fpNow && j.fp && j.fp !== fpNow;
  const alts = arr(j.alternatives);
  const stocks = arr(j.stocks);
  const fresh = isNewJ(j), chg = j.changed || j.changed_auto;
  return `<section class="card judge" data-judge>
    <div class="spread"><h2>${esc(title)}</h2><span><b class="num">${esc(fmtFull(j.at || j.made))}</b> ${fresh ? '<span class="pill new">새 판단</span>' : '<span class="pill">지금 판단</span>'}</span></div>
    <p class="cap" style="margin:2px 0 0">${esc(j.by || '전략실')}${j.model ? ` · ${esc(j.model)}` : ''}${j.criteria_v ? ` · 기준 v${esc(j.criteria_v)}` : ''}${chg ? ` · <b>지난 판단과 달라진 점:</b> ${esc(txt(chg))}` : ''}</p>
    ${tg}
    ${waiting ? '<p class="note warn">보유가 바뀐 뒤 판단 대기 중 — 아래는 바뀌기 전 보유로 낸 판단이에요.</p>' : ''}
    <div class="row" style="margin-top:6px"><span class="pill big ${vCls(j.verdict)}">${esc(j.verdict || '–')}</span>${j.confidence != null ? `<b>확신 ${esc(j.confidence)}</b>` : ''}</div>
    <p class="head">${esc(j.headline || '')}</p>
    ${arr(j.triggers).length ? `<p class="cap">왜 지금: ${esc(arr(j.triggers).map(txt).join(' · '))}</p>` : ''}
    <div class="grid three-col">
      <div><h3>지금 할 일</h3>${li(j.do_now) || '<p class="sub">오늘 할 일 없음</p>'}</div>
      <div><h3>볼 일정</h3>${li(j.watch) || '<p class="sub">–</p>'}</div>
      <div><h3>하지 말 것</h3>${li(j.dont) || '<p class="sub">–</p>'}</div>
    </div>
    ${j.risk || j.macro ? `<div class="grid half">${j.risk ? `<div><h3>위험</h3><p class="sub">${esc(txt(j.risk))}</p></div>` : ''}${j.macro ? `<div><h3>매크로</h3><p class="sub">${esc(txt(j.macro))}</p></div>` : ''}</div>` : ''}
    ${stocks.length ? `<h3>종목마다</h3><div class="stks">${stocks.map((s) => stockHtml(s, nameOf)).join('')}</div>` : ''}
    ${arr(j.model_ports).length ? `<h3>협의체 추천 포트(백지 상태 — 석스님 포트와 상관없이)</h3><div class="stks">${arr(j.model_ports).map((m) => { const b = m.backtest || {}; const w = arr(m.holdings).map((h) => `${h.ticker}:${h.weight}`).join(','); return `<details class="stk"><summary><b>${esc(m.direction)}</b> <span class="sub">3년 MDD ${esc(b['3y']?.mdd ?? '–')}% · CAGR ${esc(b['3y']?.cagr ?? '–')}% · 2022 ${esc(b['2022_mdd'] ?? '–')}% · 베타 ${esc(b.beta ?? '–')}</span></summary><p class="sub">${esc(m.note || '')}</p><table class="rt zebra"><tbody>${arr(m.holdings).map((h) => `<tr><td><b>${esc(h.ticker)}</b></td><td class="r num">${esc(h.weight)}%</td><td class="sub">${esc(h.why || '')}</td></tr>`).join('')}</tbody></table><button type="button" class="btn small" data-btw="${esc(w)}" data-btn="${esc(m.direction)}">백테스트로 보기</button></details>`; }).join('')}</div>${j.benchmarks ? `<p class="cap">비교 3년 MDD·CAGR — ${Object.entries(j.benchmarks).map(([k, v]) => `${esc(k)} ${esc(v['3y']?.mdd ?? '–')}%·${esc(v['3y']?.cagr ?? '–')}%`).join(' · ')} (오늘 고른 종목으로 과거 시세에 대입한 값이라 수익은 실제보다 크게 나옴 — 낙폭 비교용)</p>` : ''}` : ''}
    ${alts.length ? `<h3>대안 방향</h3><div class="alttabs" role="tablist">${alts.map((a, i) => `<button type="button" role="tab" class="chip" data-alt="${i}" aria-selected="${i === 0}">${esc(a.direction || a.name || `대안 ${i + 1}`)}</button>`).join('')}</div><div class="altbox">${altHtml(alts, 0)}</div>` : ''}
    ${splitsOf(j).length ? `<h3>의견이 갈린 곳</h3><ul class="sps">${splitHtml(splitsOf(j))}</ul>` : ''}
    ${councilHtml(j.council)}
    ${arr(entry.history).length ? `<details class="hist dim"><summary>이전 판단 ${entry.history.length}개(${esc(fmtFull(entry.history[0].at).slice(0, 10))}부터)</summary><ul class="list">${entry.history.map((h) => `<li>이전 판단(<b class="num">${esc(fmtFull(h.at))}</b>) <span class="pill ${vCls(h.verdict)}">${esc(h.verdict || '')}</span> ${esc(h.headline || '')}</li>`).join('')}</ul></details>` : ''}
    <p class="cap">투자 권유가 아니라 장부 자료로 낸 점검이에요. 결정은 석스님이 하시면 돼요.</p></section>`;
}
export function bindJudgeCard(box, entry, onBacktest, onAck = null) {
  if (onAck) $$('[data-ack]', box).forEach((b) => b.onclick = async () => { b.disabled = true; try { await fetch('/api/wealth/ack', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id: b.dataset.ack }) }).then((r) => { if (!r.ok) throw new Error('기록하지 못했어요'); }); await postBook({ op: 'ack', id: b.dataset.ack, what: 'trigger' }); /* 다시 알림 멈춤(push/ack.json)이 된 뒤에만 장부에 — 앞이 실패했는데 단추가 사라지지 않게 */ b.closest('.fire')?.remove(); onAck(); } catch (e) { b.disabled = false; b.textContent = `다시(${e.message})`; } });
  const alts = arr(entry?.latest?.alternatives);
  $$('[data-alt]', box).forEach((b) => b.onclick = () => { $$('[data-alt]', box).forEach((x) => x.setAttribute('aria-selected', x === b)); $('.altbox', box).innerHTML = altHtml(alts, +b.dataset.alt); bindBt(); });
  const bindBt = () => $$('[data-btw]', box).forEach((b) => b.onclick = () => onBacktest(Object.fromEntries(b.dataset.btw.split(',').map((x) => x.split(':')).map(([k, v]) => [k, +v])), b.dataset.btn));
  bindBt();
}

/* ------------------------------------------------------------------ 바뀐 기록 탭 */
const SRC = { capture: '캡처', trades: '거래 내역', message: '메시지', chat: '채팅', edit: '직접 편집' };
export function historyHtml(changes, accName) {
  const c = arr(changes);
  if (!c.length) return '<section class="card"><p class="sub">아직 바뀐 기록이 없어요. 캡처·거래 내역·메시지를 반영하면 여기에 쌓여요.</p></section>';
  return `<section class="card"><ol class="changes">${c.map((x) => `<li><div class="spread"><b>${esc(fmtWhen(x.ts))} · ${esc(accName(x.account))}</b><span class="pill">${esc(SRC[x.source] || x.source || '')}${x.kind === 'delta' ? ' · 더하고 빼기' : x.kind === 'replace' ? ' · 통째로' : ''}</span></div>
    ${arr(x.diff).length ? `<ul class="diff">${x.diff.map((d) => `<li><span>${esc(d.name || d.ticker)}</span> <span class="num money">${esc(+d.before || 0)} → ${esc(+d.after || 0)}주</span>${!d.before ? ' <span class="pill ok">새로</span>' : !d.after ? ' <span class="pill warn">뺌</span>' : ''}</li>`).join('')}</ul>` : '<p class="cap">수량 변화 없음(현금·평균단가만)</p>'}
    ${x.note ? `<p class="sub">“${esc(x.note)}”</p>` : ''}</li>`).join('')}</ol></section>`;
}

/* ------------------------------------------------------------------ 백테스트(앱 안 — iframe 없음) */
const BT = { runs: [], period: 'max', busy: false };
const PERIODS = [['1y', '1년'], ['3y', '3년'], ['5y', '5년'], ['10y', '10년'], ['max', '가능한 최대']];
/* 12/12 08:19 석스님 "단서가 많아.. 짧으면 짧은대로, 상장 얼마 안 된 건 빼고, 상장 1년이면 기간을 자동으로 1년으로" —
   상장 12달 안 된 종목은 빼고 남은 비중으로, 나머지 중 가장 늦게 시작한 종목에 맞춰 기간을 자동으로 줄임. 안내는 한 줄. */
const ymNum = (v) => { if (!v) return null; v = +v; return v >= 1e7 ? Math.floor(v / 100) : v >= 1e5 ? v : null; };
const ymNow = () => { const d = new Date(); return d.getFullYear() * 100 + d.getMonth() + 1; };
const monthsSince = (ym) => (ym ? (Math.floor(ymNow() / 100) - Math.floor(ym / 100)) * 12 + (ymNow() % 100) - (ym % 100) : 999);
const ymStr = (ym) => `${Math.floor(ym / 100)}-${String(ym % 100).padStart(2, '0')}`;
function fitAssets(assets) {
  const out = [], drop = [];
  for (const a of assets) { const st = ymNum(assetInfo(a.key)?.s); if (monthsSince(st) < 12) drop.push(nameK(a.key)); else out.push({ ...a, st }); }
  const t = out.reduce((x, a) => x + a.w, 0) || 1;
  return { assets: out.map((a) => ({ key: a.key, w: +(a.w * 100 / t).toFixed(2), st: a.st })), drop };
}
const ymBack = (y) => { const d = new Date(); d.setMonth(d.getMonth() - y * 12); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
const COL = ['#e6194b', '#1f5fe0', '#2e9e3e', '#f58231', '#8b2fc9', '#00a8c6', '#e83e8c', '#8a5a1f', '#111111', '#9a9a9a'];   /* 12/16 수익 비교 선은 서로 멀리 떨어진 10색(compare.js PAL10과 같음) */
function lineSvg(series, key, { h = 220, pctAxis = false } = {}) {
  const W = 640, P = 34, all = series.flatMap((s) => s[key]);
  if (!all.length) return '';
  let lo = Math.min(...all), hi = Math.max(...all); if (hi === lo) hi = lo + 1;
  const n = Math.max(...series.map((s) => s[key].length));
  const x = (i) => P + (i / Math.max(1, n - 1)) * (W - P - 8), y = (v) => 8 + (1 - (v - lo) / (hi - lo)) * (h - 28);
  const ticks = [lo, (lo + hi) / 2, hi];
  return `<svg viewBox="0 0 ${W} ${h}" class="bt-svg" role="img" aria-label="${pctAxis ? '낙폭' : '누적 수익'}">
    ${ticks.map((t) => `<line x1="${P}" x2="${W - 8}" y1="${y(t).toFixed(1)}" y2="${y(t).toFixed(1)}" stroke="var(--line)"/><text x="2" y="${(y(t) + 4).toFixed(1)}" class="ax">${pctAxis ? pct(t, 0) : `${(t).toFixed(1)}배`}</text>`).join('')}
    ${series.map((s, k) => `<polyline fill="none" stroke="${COL[k % COL.length]}" stroke-width="${k ? 2.4 : 3}" points="${s[key].map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ')}"/>`).join('')}
    <text x="${P}" y="${h - 4}" class="ax">${esc(series[0].labels[0] || '')}</text><text x="${W - 8}" y="${h - 4}" class="ax" text-anchor="end">${esc(series[0].labels.at(-1) || '')}</text></svg>`;
}
async function runOne(name, assets, period, from = null) {
  const t0 = performance.now();
  const s = { name, kind: 'static', assets: assets.map((a) => ({ key: a.key, w: a.w })), rebalance: 'band', band: { abs: 3, rel: 0 }, currency: 'KRW', initial: 10000000, reinvest: true, feeBp: 10, start: from || (period === 'max' ? null : ymBack(+period.replace('y', ''))), end: null };
  const res = await runBacktest(s);
  const m = computeMetrics(res);
  const lv = res.monthly.map((x) => x.t), base = lv[0] || 1;
  const ym = (v) => `${Math.floor(v / 100)}.${String(v % 100).padStart(2, '0')}`;
  return { name, assets, m, level: lv.map((v) => v / base), dd: Array.from(drawdown(lv).dd), labels: res.monthly.map((x) => ym(x.ym)), ms: Math.round(performance.now() - t0), notes: res.notes || [] };
}
const nameK = (k) => assetInfo(k)?.n || k;
function btResult() {
  if (!BT.runs.length) return '<p class="sub">위에서 고르고 ‘계산하기’를 누르면 이 창 안에서 바로 계산해요.</p>';
  const R = BT.runs, f = (x) => (x == null || !isFinite(x) ? '–' : pct(x));
  const aligned = (() => { const n = Math.min(...R.map((r) => r.level.length)); return R.map((r) => ({ ...r, level: r.level.slice(-n).map((v, i, a) => v / a[0]), dd: r.dd.slice(-n), labels: r.labels.slice(-n) })); })();
  const years = [...new Set(R.flatMap((r) => r.m.years.map((y) => y.year)))].sort((a, b) => b - a).slice(0, 12);
  return `<div class="legend-row">${R.map((r, k) => `<span><i style="background:${COL[k % COL.length]}"></i>${esc(r.name)}</span>`).join('')}</div>
    <div class="scroll"><table class="mini bt-tbl"><thead><tr><th></th>${R.map((r) => `<th class="r">${esc(r.name)}</th>`).join('')}</tr></thead><tbody>
      <tr><td><b>MDD(월말)</b></td>${R.map((r) => `<td class="r num down">${f(r.m.mdd)}</td>`).join('')}</tr>
      <tr><td>MDD(일별)</td>${R.map((r) => `<td class="r num">${f(r.m.mddDaily)}</td>`).join('')}</tr>
      <tr><td><b>CAGR</b></td>${R.map((r) => `<td class="r num">${f(r.m.cagr)}</td>`).join('')}</tr>
      <tr><td>변동성</td>${R.map((r) => `<td class="r num">${f(r.m.vol)}</td>`).join('')}</tr>
      <tr><td>기간</td>${R.map((r) => `<td class="r num">${esc(r.labels[0])}~${esc(r.labels.at(-1))}</td>`).join('')}</tr>
      ${years.map((y) => `<tr><td class="num">${y}</td>${R.map((r) => { const v = r.m.years.find((x) => x.year === y); return `<td class="r num ${v && v.r < 0 ? 'down' : v && v.r > 0 ? 'up' : ''}">${v ? f(v.r) : '–'}</td>`; }).join('')}</tr>`).join('')}
    </tbody></table></div>
    <h3>누적(처음 = 1배)</h3>${lineSvg(aligned, 'level')}
    <h3>낙폭</h3>${lineSvg(aligned, 'dd', { h: 160, pctAxis: true })}
    <p class="cap">계산 ${R.map((r) => `${esc(r.name)} ${(r.ms / 1000).toFixed(1)}초`).join(' · ')} · 월말 기준·원화·3%p 밴드 리밸런싱·수수료 0.1% · 같은 창에서 받은 시세는 다시 받지 않아요.</p>
    ${BT.info ? `<p class="cap">${esc(BT.info)}</p>` : ''}`;
}
/* mine = [{key,w}] 지금 포트, extra = {name, weights{키:%}} 판단 카드 대안에서 넘어온 것 */
export function renderBacktestIn(main, { scopes, current, mineOf, extra, toast }) {
  if (extra) BT.pendingAlt = extra;
  main.innerHTML = `<div><h1>백테스트</h1><p class="sub">지금 비중(또는 판단 카드의 대안)을 과거 시세에 대입해 최대 낙폭(MDD)과 수익을 확인해요. 이 창 안에서 계산해요.</p></div>
    <section class="card" style="margin-top:12px">
      <div class="row" role="group" aria-label="어느 포트">${scopes.map((s) => `<button type="button" class="chip" data-bs="${esc(s.id)}" aria-pressed="${s.id === current}">${esc(s.name)}</button>`).join('')}</div>
      <div class="row" role="group" aria-label="기간" style="margin-top:8px">${PERIODS.map(([k, t]) => `<button type="button" class="chip" data-bp="${k}" aria-pressed="${BT.period === k}">${t}</button>`).join('')}</div>
      <label class="f" style="margin-top:10px">비교 대안 — 최대 4개, 한 줄에 하나(이름: 종목 %, 종목 %)<textarea id="btAlt" rows="3" placeholder="방어 보강: QQQ 50, SOXX 25, BIL 25">${esc(BT.altText || '')}</textarea></label>
      <div class="row" style="margin-top:10px"><button type="button" class="btn gold" id="btRun">돌리기</button><span class="cap" id="btStep" role="status"></span></div>
    </section><section class="card" id="btOut" style="margin-top:14px">${btResult()}</section>`;
  let cur = current;
  if (BT.pendingAlt) { const a = BT.pendingAlt; BT.pendingAlt = null; const line = `${a.name}: ${Object.entries(a.weights).map(([k, v]) => `${k} ${v}`).join(', ')}`; BT.altText = [line, ...(BT.altText || '').split('\n').filter((x) => x.trim() && !x.startsWith(`${a.name}:`))].slice(0, 4).join('\n'); $('#btAlt').value = BT.altText; }
  $$('[data-bs]').forEach((b) => b.onclick = () => { cur = b.dataset.bs; $$('[data-bs]').forEach((x) => x.setAttribute('aria-pressed', x === b)); });
  $$('[data-bp]').forEach((b) => b.onclick = () => { BT.period = b.dataset.bp; $$('[data-bp]').forEach((x) => x.setAttribute('aria-pressed', x === b)); });
  const parseAlts = (t) => t.split('\n').map((l) => l.trim()).filter(Boolean).slice(0, 4).map((l, i) => { const [nm, rest] = l.includes(':') ? [l.slice(0, l.indexOf(':')), l.slice(l.indexOf(':') + 1)] : [`대안 ${i + 1}`, l]; const assets = rest.split(/[,，]/).map((x) => x.trim().match(/^(\S+)\s+([\d.]+)%?$/)).filter(Boolean).map((m) => ({ key: m[1].toUpperCase() === m[1] || /^\d/.test(m[1]) ? m[1] : m[1].toUpperCase(), w: +m[2] })); return { name: nm.trim() || `대안 ${i + 1}`, assets }; }).filter((a) => a.assets.length);
  const run = async () => {
    if (BT.busy) return; BT.busy = true;
    const step = $('#btStep'), t0 = performance.now(); BT.altText = $('#btAlt').value;
    const tick = setInterval(() => { if (step.isConnected) step.textContent = `계산 중… ${((performance.now() - t0) / 1000).toFixed(1)}초`; }, 200);
    try {
      const mine = mineOf(cur); if (mine.err) { toast(mine.err); return; }
      const sets = [{ name: `지금 — ${scopes.find((s) => s.id === cur)?.name || ''}`, ...fitAssets(mine.assets) }, ...parseAlts(BT.altText).map((a) => ({ name: a.name, ...fitAssets(a.assets) }))].filter((x) => x.assets.length);
      const want = BT.period === 'max' ? null : +ymBack(+BT.period.replace('y', '')).replace('-', '');
      const late = sets.flatMap((x) => x.assets.filter((a) => a.st).map((a) => ({ k: a.key, st: a.st }))).sort((a, b) => b.st - a.st)[0];
      const from = late && (!want || late.st > want) ? late.st : want;
      const out = await Promise.allSettled(sets.map((x) => runOne(x.name, x.assets, BT.period, from ? ymStr(from) : null)));
      BT.runs = out.filter((x) => x.status === 'fulfilled').map((x) => x.value);
      const st = BT.runs.map((r) => r.labels[0]).sort().at(-1);
      if (BT.runs.length > 1 && BT.runs.some((r) => r.labels[0] !== st)) { const f2 = st.replace('.', '-'); BT.runs = (await Promise.allSettled(BT.runs.map((r) => runOne(r.name, r.assets, BT.period, f2)))).filter((x) => x.status === 'fulfilled').map((x) => x.value); }
      const dropAll = [...new Set([...(mine.skipped || []), ...sets.flatMap((x) => x.drop)])];
      BT.info = [late && (!want || late.st > want) ? `기간은 가장 늦게 상장한 ${nameK(late.k)}에 맞춰 ${st || ymStr(late.st)}부터` : '', dropAll.length ? `상장 1년 미만·비상장이라 뺀 것: ${dropAll.join(' · ')}` : ''].filter(Boolean).join(' · ');
      const bad = out.filter((x) => x.status === 'rejected');
      if (bad.length) toast(`계산 못 한 대안 ${bad.length}개 — ${bad[0].reason?.message || ''}`);
      if ($('#btOut')) $('#btOut').innerHTML = btResult();
    } catch (e) { toast(`백테스트를 하지 못했어요 — ${e.message}`); }
    finally { clearInterval(tick); BT.busy = false; if (step.isConnected) step.textContent = `${((performance.now() - t0) / 1000).toFixed(1)}초`; }
  };
  $('#btRun').onclick = run;
  if (extra || !BT.runs.length) run();
}
export { nameK };

/* ------------------------------------------------------------------ 알림 단추(웹 푸시는 짝 일감의 서버 길) */
const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const b64u = (s) => { const p = '='.repeat((4 - (s.length % 4)) % 4), b = atob((s + p).replace(/-/g, '+').replace(/_/g, '/')); return Uint8Array.from([...b].map((c) => c.charCodeAt(0))); };
export async function pushState() {
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) return 'none';
  try { const r = await navigator.serviceWorker.getRegistration('/wealth/'); const s = r && await r.pushManager.getSubscription(); return s ? 'on' : 'off'; } catch { return 'off'; }
}
export async function enablePush() {
  if (!standalone()) return { ok: false, msg: '홈 화면에 추가하면 알림을 받을 수 있어요 — 아이폰·아이패드는 사파리 공유 버튼 → ‘홈 화면에 추가’, 그다음 거기서 연 앱에서 켜 주세요.' };
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) return { ok: false, msg: '이 브라우저는 웹 알림을 받지 못해요.' };
  const perm = await Notification.requestPermission();
  if (perm !== 'granted') return { ok: false, msg: '알림 허용이 꺼져 있어요 — 기기 설정에서 켜 주세요.' };
  const reg = await navigator.serviceWorker.register('/wealth/sw.js', { scope: '/wealth/' });
  await navigator.serviceWorker.ready;
  let key = null;
  try { const r = await fetch('/api/wealth/push/key', { cache: 'no-store' }); if (r.ok) key = (await r.json()).key; } catch { /* 없음 */ }
  if (!key) return { ok: false, msg: '알림 서버가 아직 준비 중이에요(짝 작업) — 준비되면 이 버튼으로 바로 켤 수 있어요.' };
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64u(key) });
  const r = await fetch('/api/wealth/push/subscribe', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(sub) });
  return r.ok ? { ok: true, msg: '알림을 켰어요' } : { ok: false, msg: `알림을 등록하지 못했어요(서버 ${r.status})` };
}
export function alertsHtml(alerts) {
  const a = arr(alerts);
  const LV = { strong: '강', mid: '중', info: '소식' };
  return a.length ? `<ul class="list alerts">${a.filter((x) => !x.shadow).map((x) => `<li><b class="num">${esc(fmtWhen(x.ts || x.at))}</b> ${x.level ? `<span class="pill ${x.level === 'strong' || x.level === '강' ? 'warn' : ''}">${esc(LV[x.level] || x.level)}</span> ` : ''}${esc(x.title || x.text || '')}${x.push || x.body ? `<br><span class="sub">${esc(x.push || x.body)}</span>` : ''}</li>`).join('')}</ul>` : '<p class="sub">받은 알림이 아직 없어요.</p>';
}

/* ------------------------------------------------------------------ 물어보기(JUDGE 12절) — 질문과 답만 */
function answerHtml(a) {
  if (!a) return '';
  const tr = arr(a.triggers);
  return `<div class="ans"><div class="row"><span class="pill big ${vCls(a.conclusion)}">${esc(a.conclusion || '–')}</span>${a.confidence != null ? `<b>확신 ${esc(a.confidence)}</b>` : ''}</div>
    ${a.line || a.headline ? `<p class="head">${esc(a.line || a.headline)}</p>` : ''}${a.text ? `<p>${esc(txt(a.text))}</p>` : ''}
    ${tr.length ? `<h3>이 구간이면 이렇게</h3><ul class="list">${tr.map((t) => `<li>${esc(txt(t.target || ''))}${t.cond ? ` — ${esc(txt(t.cond))}` : ''}${t.action ? ` → <b>${esc(txt(t.action))}</b>` : ''}${typeof t === 'string' ? esc(t) : ''}</li>`).join('')}</ul>` : ''}
    ${councilHtml(a.council)}
    ${arr(a.alternatives).length ? `<details><summary>대안 ${arr(a.alternatives).length}개</summary><ul class="list">${arr(a.alternatives).map((x) => `<li><b>${esc(x.direction || x.name || '')}</b> ${esc(txt(x.why || ''))}${arr(x.out).length ? ` · 뺀다 ${esc(arr(x.out).join(', '))}` : ''}${arr(x.in).length ? ` · 넣는다 ${esc(arr(x.in).join(', '))}` : ''}</li>`).join('')}</ul></details>` : ''}</div>`;
}
export function askHtml(list) {
  const L = arr(list).slice().sort((a, b) => String(a.at).localeCompare(String(b.at)));
  const took = (q) => { const a = new Date(q.at), b = new Date(q.answered_at); return isNaN(a) || isNaN(b) ? '' : ` · ${Math.max(1, Math.round((b - a) / 6e4))}분 걸림`; };
  return `<div class="chat" id="chat">${L.length ? L.map((q) => `<div class="bub me"><p>${esc(q.q)}</p><span class="cap">${esc(fmtFull(q.at))}</span></div>
    <div class="bub ai">${q.answer ? `${answerHtml(q.answer)}<span class="cap">${esc(fmtFull(q.answered_at || ''))}${took(q)}${q.answer.by ? ` · ${esc(q.answer.by)}` : ''}</span>`
      : `<p class="sub">협의체가 검토 중 — 보통 20분 안(사실 질문은 5분 안)</p>${q.partial ? `<p class="cap">중간 답</p>${answerHtml(q.partial)}` : ''}`}</div>`).join('') : '<p class="sub">살까 말까 고민될 때 여기 적어 주세요. 사실 질문은 한 명이 짧게, 살까·팔까는 협의체(Claude 둘 + 제미나이)가 깊게 답해요.</p>'}</div>
    <form class="askf" id="askF"><textarea name="t" rows="3" maxlength="2000" placeholder="예: 지금 이 종목 더 사도 될까?" aria-label="질문"></textarea><button class="btn gold" type="submit">묻기</button></form>`;
}
export async function sendAsk(text) {
  const r = await fetch('/api/wealth/qa', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text }) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || !j.ok) throw new Error(j.error || `서버 ${r.status}`);
  return j.qa;
}
export async function getAsk() { const r = await fetch('/api/wealth/qa', { cache: 'no-store' }); if (!r.ok) return null; return (await r.json()).qa || []; }
