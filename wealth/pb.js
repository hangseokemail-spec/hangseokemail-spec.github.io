/* 자산관리사 첫 화면 넷 — 오늘 · 계좌 · 추천 · 성적(12/24 12:59 석스님 "올려 좋아").
   종목·비중·금액은 모두 비공개 장부(BOOK.data)와 app.js가 넘기는 ctx에서 읽는다. 여기에는 종목 이름이나 숫자를 적지 않는다(공개 저장소).
   사라는 안내를 낼지는 gateOf·recOf·orderOf 세 함수만 정한다. 그리는 함수는 이 답을 따르고 따로 판단하지 않는다. */
import { BOOK, splitsOf } from './book.js?v=20261225b';
import { accState, sayOfScreen } from './today.js?v=20261225c';

const DAY = 864e5, HOUR = 36e5, CASH = '현금';
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const kst = (t = Date.now()) => new Date(+new Date(t) + 9 * HOUR).toISOString();
export const kday = (t) => kst(t).slice(0, 10);
const addDay = (d, n) => new Date(Date.parse(`${d}T00:00Z`) + n * DAY).toISOString().slice(0, 10);
const isDay = (d) => /^\d{4}-\d{2}-\d{2}$/.test(String(d || ''));
const md = (d) => (isDay(String(d || '').slice(0, 10)) ? `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일` : '');
const dd = (d) => `${+String(d).slice(8, 10)}일`;
const wd = (d) => '일월화수목금토'[new Date(`${d}T00:00Z`).getUTCDay()];
const n1 = (v) => (v == null ? '–' : Math.abs(v % 1) >= 0.05 ? (+v).toFixed(1) : String(Math.round(v)));
const N = (v, d = 0) => (+v).toLocaleString('ko-KR', { maximumFractionDigits: d });
const sg = (v, d = 1) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(d)}`;
const pc = (x, d = 1) => (x == null || !isFinite(x) ? '' : `<b class="${x > 0 ? 'up' : x < 0 ? 'dn' : ''}">${x > 0 ? '▲' : x < 0 ? '▼' : ''}${Math.abs(x).toFixed(d)}%</b>`);
const bare = (n) => String(n || '').replace(/\s*\([^)]*\)\s*$/, '');
const last = (a) => a[a.length - 1];
const dot = (s) => { const t = String(s || '').trim(); return t && !/[.!?]$/.test(t) ? `${t}.` : t; };

/* ------------------------------------------------------------------ 안전 규칙 */
export const OLD = 5 * HOUR;
/** 모든 계좌에 걸리는 문 — ok가 아니면 어느 계좌에도 사라는 안내를 내지 않는다 */
export function gateOf(P, now = Date.now()) {
  if (!P || !P.accounts || !Object.keys(P.accounts).length) return { k: 'prep', line: '자료를 준비하고 있습니다.' };
  if (P.broken) return { k: 'broken', line: dot(arr(P.broken).join(' ')) };
  const at = Date.parse(P.made || '');
  if (!(now - at <= OLD) || at - now > HOUR) return { k: 'stale', line: '자료를 새로 받지 못하고 있습니다.' };
  return { k: 'ok', line: '' };
}
/** 한 계좌의 추천을 지금 따라 사도 되는지. ok는 '추천' 상태이고 멈춤 표시가 없을 때만 참 */
export function recOf(P, id, now = Date.now()) {
  const g = gateOf(P, now), rec = P?.accounts?.[id]?.rec || null, no = (k, state, line) => ({ ok: false, k, state, line, rec });
  if (g.k !== 'ok') return no(g.k, g.k === 'prep' ? '준비 중' : '확인 중', g.line);
  if (arr(P.wrong).some((x) => String(x).split(':')[0].trim() === id)) return no('wrong', '확인 중', '이 계좌의 자료를 만들지 못해 확인하고 있습니다.');
  if (!rec) return no('prep', '준비 중', '첫 추천을 정하고 있습니다.');
  if (rec.stop !== false || rec.state !== '추천') return no('stop', rec.state && rec.state !== '추천' ? rec.state : '확인 중', dot(rec.stop_why) || '추천을 확인하고 있습니다.');
  const end = Date.parse(rec.order_close || '');
  if (!isDay(rec.order_day) || isNaN(end)) return no('closed', '확인 중', '사는 날을 확인하고 있습니다.');
  if (now >= end) return no('closed', '확인 중', '이번 장이 끝나 다음 사는 날을 확인하고 있습니다.');
  return { ok: true, k: 'ok', state: '추천', line: '', rec };
}
/* 화면에 적을 사는 날: 지금 주문하면 체결될 날(order_day). 확정 전에는 처음 정한 날(buy_day) */
const dayOf = (rec) => (isDay(rec?.order_day) ? rec.order_day : isDay(rec?.buy_day) ? rec.buy_day : '');
/* 목적의 값을 바꾸시면 서버가 다시 만들기 전이라도 곧바로 매수 안내를 멈춘다. 적어 둔 값 그대로 저장하신 것은 멈추지 않는다 */
const redo = (r, id, B) => (r.ok && purposeOf(id, B).items.some((i) => i.mine && i.v !== i.was) ? { ...r, ok: false, k: 'stop', state: '다시 보는 중', line: '목적을 바꾸셔서 추천을 다시 정하고 있습니다.' } : r);
const HARD = new Set(['stale', 'broken', 'wrong']);
/** 주문표를 보일지(show), '샀음'을 누를 수 있는지(open). 하나라도 어긋나면 주식 수를 감춘다 */
export function orderOf(a, B = BOOK.data, now = Date.now()) {
  const S = B?.screen, plan = S?.accounts?.[a.id]?.plan || null, r = redo(recOf(B?.perf?.acct, a.id, now), a.id, B), rec = r.rec; let st = accState(a, S, B?.judgments, now);
  /* 자료를 믿을 수 없을 때는 전에 써 둔 '사라'는 문장도 함께 거둔다. 보유가 있는 계좌의 판단은 자료가 끊겼을 때만 */
  if (HARD.has(r.k) || ((r.k === 'prep' || r.k === 'closed') && !a.holdings?.length)) st = { ...st, kind: 'hold', now: r.line, line: r.line, tag: r.state, next: [] };
  const f = B?.fills?.[a.id], fill = f && rec?.id && f.rec === rec.id ? { paid: !!f.paid, fx: !!f.fx, end: !!f.end, done: f.done || {} } : { paid: false, fx: false, end: false, done: {} };
  const out = { show: false, open: false, fresh: false, why: '', plan, fill, r, st, from: null, to: null };
  if (!r.ok) return { ...out, why: r.line };
  if (!plan || !arr(plan.rows).length) return out;
  out.from = Date.parse(`${addDay(rec.order_day, 1)}T00:00+09:00`); out.to = Date.parse(rec.order_close);
  if (out.from >= out.to) return out; /* 한국 장에서 사는 계좌. 주문표(달러)는 미국 주식 계좌에만 있다 */
  if (st.kind !== 'ok') return { ...out, why: st.now };
  const W = Object.fromEntries(arr(rec.rows).filter((x) => x.t !== CASH).map((x) => [x.t, x.w]));
  const same = plan.rows.length === Object.keys(W).length && plan.rows.every((x) => W[x.t] != null && Math.abs(W[x.t] - x.w) <= 3);
  if (!same || rec.tentative) return { ...out, why: '추천 비중과 주식 수가 맞지 않아 다시 계산하고 있습니다.' };
  out.show = true;
  out.fresh = kday(S.at) >= rec.order_day; /* 사는 날 아침에 새 종가로 다시 계산한 주식 수인지 */
  out.open = out.fresh && now >= out.from && fill.paid && fill.fx && !fill.end;
  return out;
}
/** 오늘이 사는 날인 계좌 — 사는 날 0시부터 미국 장이 끝날 때까지 */
export const buyingNow = (o, now = Date.now()) => o.show && now >= Date.parse(`${o.r.rec.order_day}T00:00+09:00`) && now < o.to;

/* ------------------------------------------------------------------ 목적과 답 */
export const UNIT = {
  goal: { q: '1년에 얼마를 벌고 싶으신가요', pre: '1년에', u: '% 이상', lo: 1, hi: 100, say: (v) => `1년에 ${v}% 이상`, bad: '1%에서 100% 사이로 적어 주세요' },
  years: { q: '몇 년 넘게 두실 돈인가요', pre: '', u: '년 넘게', lo: 1, hi: 60, say: (v) => `${v}년 넘게`, bad: '1년에서 60년 사이로 적어 주세요' },
  fall: { q: '얼마까지 내려도 들고 가시겠어요', pre: '', u: '% 안', lo: 1, hi: 100, say: (v) => `${v}% 안`, bad: '1%에서 100% 사이로 적어 주세요' },
};
/** 적어 주신 값 → 장부에 쓸 말. 범위를 벗어나면 bad에 이유 */
export function answerOf(k, raw) {
  const t = String(raw ?? '').replace(/\s+/g, ' ').trim(), u = UNIT[k];
  if (!t) return { v: '' };
  if (!u) return t.length > 200 ? { bad: '200자 안으로 적어 주세요' } : { v: t };
  return /^\d+(\.\d+)?$/.test(t) && +t >= u.lo && +t <= u.hi ? { v: u.say(String(+t)) } : { bad: u.bad };
}
/** 장부의 목적에, 아직 엔진이 옮기지 않은 새 답을 얹는다. 이미 옮긴 옛 답이 나중 값을 덮지 않게 만든 때(made)로 가른다 */
export function purposeOf(id, B = BOOK.data) {
  const P = B?.perf?.acct, p = P?.accounts?.[id]?.purpose || {}, made = Date.parse(P?.made || '') || 0, A = {};
  for (const x of arr(B?.answers)) if (arr(x.accounts).includes(id) && Date.parse(x.at) > made - 30 * 6e4 && !(A[x.k] && Date.parse(A[x.k].at) > Date.parse(x.at))) A[x.k] = x;
  return { line: p.line || '', items: arr(p.items).map((i) => (A[i.k] ? { ...i, v: A[i.k].v, asked: true, mine: true, was: i.v } : i)) };
}
/** 같은 물음에 같은 값으로 잡아 둔 계좌는 한 번의 답을 함께 쓴다 */
export function sharedBy(id, k, B = BOOK.data) {
  const at = (x) => purposeOf(x, B).items.find((i) => i.k === k), me = at(id);
  return !me ? [id] : Object.keys(B?.perf?.acct?.accounts || {}).filter((x) => { const y = at(x); return x === id || (y && y.v === me.v && y.asked === me.asked); });
}

/* ------------------------------------------------------------------ 화면 상태 */
const S0 = () => BOOK.data?.screen || {}, PA = () => BOOK.data?.perf?.acct, AP = (id) => PA()?.accounts?.[id] || null;
const U = { tab: 'today', acc: 'all', part: 'do', sel: 0, sd: 0, ra: null, pa: 'all', pk: {}, rs: null, split: 0, edit: -1, drawer: null, keep: {} };
export const pbState = U;
let C = null, box = null, M = {};
const QP = {};
const NOW = () => (C?.now ? C.now() : Date.now());
const A = () => C.accounts, aOf = (id) => A().find((a) => a.id === id) || null;
const nm = (a) => S0().accounts?.[a.id]?.name || a.name;
const nmId = (id) => S0().accounts?.[id]?.name || aOf(id)?.name || id;
const ord = (a) => (M[a.id] ||= orderOf(a, BOOK.data, NOW()));
const wonOf = (v) => `<em class="won">${esc(C.won(v))}</em>`;
const tot = (id) => C.totals(id);
const waits = (a) => arr(S0().wait).filter((w) => String(w.a || '').split('·').map((x) => x.trim()).includes(nm(a)));
const pips = (w) => `<span class="pips">${arr(w.c).map((c) => `<i class="${c[0]}"></i>`).join('')}</span>`;
const kindOf = (n) => (/사기$|늘리기$|담기$/.test(n) ? 'b' : /팔기$|덜기$|줄이기$/.test(n) ? 's' : '');
const what = (w) => { const k = kindOf(w.n); return `<span>${k ? `<b class="tg ${k === 'b' ? 'b' : ''}">${k === 'b' ? '사기' : '팔기'}</b>` : ''}${esc(w.n)}</span>`; };
const cnt = (w) => `조건 ${arr(w.c).length}개 중 ${arr(w.c).filter((c) => c[0] === 'y').length}개 맞음`;
const until = () => Date.parse(S0().until || '');
/* 계좌 이름 옆 말: 누구 차례인지 */
function turn(a) {
  const o = ord(a), now = NOW();
  if (o.fill.end && o.r.ok) return ['', '끝냄'];
  if (buyingNow(o, now)) return ['me', '내 차례'];
  if (HARD.has(o.r.k)) return ['ai', '확인 중'];
  if (o.st.kind !== 'ok') return ['ai', o.st.tag];
  if (o.r.state === '다시 보는 중') return ['ai', '다시 보는 중'];
  if (o.r.state === '잠정') return ['ai', '잠정 추천'];
  if (dayOf(o.r.rec) && kday(now) < dayOf(o.r.rec) && !a.holdings?.length) return ['', `${dd(dayOf(o.r.rec))} 매수 예정`];
  return [/확인|현금/.test(o.st.tag || '') ? 'ai' : '', o.st.tag || ''];
}
const RG = { 약함: 0, 보통: 1, 강함: 2 }, GK = ['변화', '해자', '실적', '주가'], GQ = ['세상이 바뀌고 있나', '이 회사가 가져가나', '실적으로 확인됐나', '지금 주가에 사도 되나'];
const RT = (g) => (g ? `<em class="rt g${RG[g] ?? 1}n">${esc(g)}</em>` : '');
const RD = (w) => (w?.grade ? `<span class="rd" aria-label="${GK.map((k) => `${k} ${w.grade[k] || ''}`).join(', ')}">${GK.map((k) => `<i class="d${RG[w.grade[k]] ?? 1}"></i>`).join('')}</span>` : '');
/** 추천을 멈춘 계좌(rec.stop)에는 장부의 지난 판단에서 이유나 갈린 의견을 가져와 채우지 않는다.
   다만 '잠정'은 정한 뒤 한 의견을 기다리는 것이라, 사라는 안내만 닫고 이번에 정한 이유와 반대 의견은 보인다. 이때도 지난 판단의 것은 섞지 않는다 */
export const early = (rec) => rec?.state === '잠정';
export const whyFrom = (rec, S, t) => (early(rec) ? rec.why?.tickers?.[t] || null : rec?.stop === true ? null : rec?.why?.tickers?.[t] || S?.why?.tickers?.[t] || null);
export const splitsFrom = (rec, latest, S) => (early(rec) ? arr(rec.split) : rec?.stop === true ? [] : [...splitsOf(latest, S), ...arr(rec?.split)]);
const AGAIN = '추천을 다시 보고 있습니다', stopped = (id) => AP(id)?.rec?.stop === true && !early(AP(id).rec);
const whyOf = (id, t) => whyFrom(AP(id)?.rec, S0(), t);
const recRows = (id) => arr(AP(id)?.rec?.rows).filter((r) => r.t !== CASH);
/* '20%씩'으로 묶어 읽는 비중 문장 */
function weightLine(rows) { const G = new Map(); for (const r of rows) G.set(n1(r.w), [...(G.get(n1(r.w)) || []), bare(r.name)]); return [...G].map(([w, L]) => `${L.join(', ')} ${w}%${L.length > 1 ? '씩' : ''}`).join(', '); }

/* ------------------------------------------------------------------ 오늘 */
/* 미국 거래소가 쉬는 날(2027년까지, NYSE 달력) */
const OFFS = new Set(['2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24']);
const off = (d) => ['토', '일'].includes(wd(d)) || OFFS.has(d);
const evOf = (a, d) => { const L = arr(AP(a.id)?.watch).filter((w) => w.date === d); return L.length ? (L.some((w) => w.kind === '실적') ? '실적 발표' : L[0].kind === '매크로' ? '경제 지표' : L[0].kind) : ''; };
/* 표에 놓을 여섯 날: 오늘, 앞으로 두 주 안에 일이 있는 날, 남는 칸은 가까운 날로 */
export function sixDays(from, busy) {
  const L = [from, ...[...new Set(busy)].filter((d) => d > from && d <= addDay(from, 14)).sort()].slice(0, 6);
  for (let i = 1; L.length < 6; i++) if (!L.includes(addDay(from, i))) L.push(addDay(from, i));
  return L.sort();
}
function leafNow() {
  const now = NOW(), L = [];
  if (until() > now) { const t = kst(until()); L.push([until(), '새 정리가 나옵니다', t]); }
  for (const a of A()) { const o = ord(a); if (o.show && !o.fill.end && o.from > now) L.push([o.from, '주문하는 때', kst(o.from)]); }
  const w = A().flatMap((a) => arr(AP(a.id)?.watch)).filter((x) => isDay(x.date) && x.date > kday(now)).sort((x, y) => (x.date < y.date ? -1 : 1))[0];
  if (w) L.push([Date.parse(`${w.date}T12:00+09:00`), w.what, `${w.date}T--`]);
  const x = L.sort((p, q) => p[0] - q[0])[0]; if (!x) return ['–', '다음에 볼 때', '날짜를 정하고 있습니다', '', ''];
  const d = x[2].slice(0, 10), h = +x[2].slice(11, 13);
  return [String(+d.slice(8)), '다음에 볼 때', `${md(d)} ${wd(d)}요일`, isNaN(h) ? '' : h === 0 ? '0시부터 6시까지' : `${h < 12 ? '아침' : h < 18 ? '오후' : '저녁'} ${h > 12 ? h - 12 : h}시`, x[1]];
}
/** 맨 위 답 한 줄 — 문이 닫혔으면 그 말을, 사는 날이면 살 것을, 아니면 장부 정리의 말을 그대로 */
export function sayToday(accounts, B = BOOK.data, now = Date.now(), O = (a) => orderOf(a, B, now)) {
  const g = gateOf(B?.perf?.acct, now), L = accounts.map((a) => [a, O(a)]);
  if (g.k === 'stale' || g.k === 'broken') return { cls: 'stale', h: g.line, p: '새 자료가 들어올 때까지 주문하지 마세요.' };
  const buy = L.filter(([, o]) => buyingNow(o, now) && !o.fill.end);
  if (buy.length) {
    const k = buy[0][1].plan.rows.length, tm = now >= buy[0][1].from;
    return { cls: 'buy', h: `${tm ? '지금' : '오늘 밤'} ${buy.length > 1 ? `${buy.length}개 계좌에서 ${k}종목씩` : `${k}종목을`} 삽니다`, p: buy.every(([, o]) => o.fresh) ? '추천에 담긴 종목과 비중 그대로입니다. 주문은 증권사 앱에서 직접 넣습니다.' : '주식 수는 새 종가로 다시 계산한 뒤에 확정됩니다. 그 전에는 주문하지 마세요.', buy: true };
  }
  if (L.some(([, o]) => buyingNow(o, now))) return { cls: 'buy', h: '오늘 살 것을 모두 샀습니다', p: '증권사 앱에서 체결 내역을 찍어 올리면 보유 종목에 반영합니다.', buy: true };
  if (L.some(([, o]) => o.r.k === 'closed' && arr(o.plan?.rows).length && !o.fill.end)) return { cls: 'check', h: '산 내역을 확인해 주세요', p: '체결 내역을 찍어 올려 주세요. 못 산 종목은 새 종가로 다시 계산하기 전에는 주문하지 마세요.' };
  const s = sayOfScreen(accounts.map((a) => accState(a, B?.screen, B?.judgments, now)), B?.screen, B?.triggers, now);
  return { cls: s.cls, h: s.h.join(' ').replace(/\.$/, ''), p: s.p };
}
const newsOf = () => A().flatMap((a) => arr(AP(a.id)?.changes).map((c) => ({ ...c, a }))).sort((x, y) => (x.at < y.at ? 1 : -1));
function band(say) {
  const l = leafNow(), c = newsOf().find((x) => arr(x.moves).length && x.kind !== '첫 추천'), k = S0().look, la = k && A().find((a) => { const w = String(k.a).replace(/ 계좌$/, ''); return nm(a).includes(w); });
  return `<section class="band ${say.cls}"><div><h1>${esc(say.h)}</h1><p>${esc(say.p)}</p>${c ? `<button class="chgl" data-ra="${esc(c.a.id)}"><b>${settled(c) ? '잠정안에서 달라진 것' : '바뀐 추천'}</b><span>${esc(nm(c.a))} ${esc(c.moves.slice(0, 2).map((m) => `${bare(m.name)} ${n1(m.a)}% → ${n1(m.b)}%`).join(', '))}</span><i>›</i></button>` : ''}${la && !say.buy ? `<button class="plea" data-acc="${esc(la.id)}">${esc(k.a)} ${esc(String(k.h).replace(/\.$/, ''))} ›</button>` : ''}</div>
  <div class="leaf"><b class="${/^\d{1,2}$/.test(l[0]) ? '' : 'sm'}">${l[0]}</b><p><small>${esc(l[1])}</small><span>${esc(l[2])}</span>${l[3] ? `<span>${esc(l[3])}</span>` : ''}<small>${esc(l[4])}</small></p></div></section>`;
}
const nameCell = (a, tag) => { const [c, t] = turn(a), v = tot(a.id); return `<button class="nm" data-acc="${esc(a.id)}"><span><b>${esc(nm(a))}</b>${tag && t ? `<small class="${c}">${esc(t)}</small>` : ''}</span><span class="amt">${wonOf(v.total)}${a.holdings?.length ? pc(v.dayPct == null ? null : v.dayPct * 100) : CASH}</span></button>`; };
/* 계좌마다 남은 조건 하나. 조건이 없으면 지금 상태 한 문장 */
function nearCell(a) {
  const o = ord(a), w = waits(a)[0];
  if (HARD.has(o.r.k)) return `<span class="idle"><b>${esc(o.r.line)}</b></span>`;
  if (w && o.st.kind === 'ok') return `<div class="rl"><p>${what(w)}<em>${cnt(w)}</em></p><p class="lo"><span>${esc(arr(w.c).find((c) => c[0] !== 'y')?.[1] || '')}</span>${pips(w)}</p></div>`;
  const x = arr(AP(a.id)?.watch).filter((y) => y.date)[0];
  return `<span class="idle"><b>${esc(o.st.line)}</b>${x ? `${md(x.date)} ${esc(x.what)}` : ''}</span>`;
}
/* 사는 날과 비중이 같은 이웃 계좌는 한 칸으로 묶는다 */
function buyBlocks(L) {
  const B = [], sig = (a) => { const r = AP(a.id)?.rec; return dayOf(r) >= kday(NOW()) && !a.holdings?.length && recRows(a.id).length ? `${dayOf(r)}|${recRows(a.id).map((x) => `${x.t}${x.w}`)}` : ''; };
  L.forEach((a, i) => { const s = sig(a), p = last(B); if (!s) return; if (p && p.s === s && p.i + p.L.length === i) p.L.push(a); else B.push({ s, i, L: [a], rec: AP(a.id).rec }); });
  return B;
}
function famText(b) {
  const o = ord(b.L[0]), alt = arr(b.rec.alt).find((x) => x.state === '기다림' && arr(x.rows).length), sum = b.L.reduce((s, a) => s + tot(a.id).total, 0);
  const cash = b.L.every((a) => !a.holdings?.length);
  /* 계좌 하나짜리 줄은 두 줄 높이라 문장을 다 적으면 위아래 줄을 덮는다. 비중과 이유는 눌러서 본다 */
  if (b.L.length === 1) return `<span><b>${dd(dayOf(b.rec))} 매수 ${o.r.ok ? '예정' : '전'}, ${recRows(b.L[0].id).length}종목 ${esc(o.r.ok ? '추천' : o.r.state === '잠정' ? '잠정 추천' : o.r.state)}</b><small>눌러서 비중과 이유를 봅니다 ›</small></span>`;
  return `<span><b>${cash ? `${dd(dayOf(b.rec))}까지 현금 <span class="won">${esc(C.won(sum))}</span>` : `${md(dayOf(b.rec))} 매수 예정`}</b><small>${o.r.ok ? '' : `${esc(o.r.line)} `}비중은 ${esc(weightLine(recRows(b.L[0].id)))}${alt ? `입니다. 조건에 걸리면 ${Math.round((alt.k || 1) * 100)}%만 담습니다.` : '입니다.'}</small></span>`;
}
function board() {
  const now = NOW(), today = kday(now), L = A(), B = buyBlocks(L), ends = until() > now ? kday(until()) : null;
  const days = sixDays(today, [...L.flatMap((a) => [...arr(AP(a.id)?.watch).map((w) => w.date), a.holdings?.length ? '' : dayOf(AP(a.id)?.rec)].filter(isDay)), ...(ends ? [ends] : []), ...arr(BOOK.data?.cal?.events).map((e) => e.date).filter(isDay)]);
  const head = (d) => (d === today ? '오늘' : d === ends ? '새 정리' : B.some((b) => dayOf(b.rec) === d) ? '매수일' : off(d) ? (OFFS.has(d) ? '미국 휴장' : '주말') : arr(BOOK.data?.cal?.events).some((e) => e.date === d && e.kind === 'macro') ? '경제 지표' : arr(BOOK.data?.cal?.events).some((e) => e.date === d) || L.some((a) => evOf(a, d)) ? '확인하는 날' : '');
  const t = tot('all'), again = days.findIndex((d) => d === ends && d !== today), cols = days.map((d, i) => { const o = off(d); return `<div class="hd d ${o ? 'off' : ''} ${i === 0 ? 'now' : ''} ${i === again ? 'again' : ''}" style="grid-column:${i + 2}"><b>${+d.slice(8)}<i>${wd(d)}</i></b><small>${head(d)}</small></div><div class="col ${o ? 'off' : ''} ${i === 0 ? 'now' : ''}" style="grid-column:${i + 2}"></div>`; }).join('');
  const inB = (a) => B.some((b) => b.L.includes(a)), row = L.map((a, r) => {
    const y = r + 2, [c, tg] = turn(a), lk = S0().look, mine = lk && nm(a).includes(String(lk.a).replace(/ 계좌$/, '')), to = days.indexOf(ends);
    const mark = inB(a) ? '' : mine ? `<button class="mk me" data-acc="${esc(a.id)}" style="grid-row:${y};grid-column:2">내 차례</button>` : c === 'ai' ? `<div class="mk ai" style="grid-row:${y};grid-column:2/${to > 0 ? to + 3 : 3}">${esc(tg)}</div>` : '';
    const ev = days.map((d, i) => { const e = i && !(c === 'ai' && !mine && i <= to) ? evOf(a, d) : ''; return e ? `<div class="mk ev" style="grid-row:${y};grid-column:${i + 2}">${esc(e)}</div>` : ''; }).join('');
    return `<div class="rowbg" style="grid-row:${y}"></div><div class="c0" style="grid-row:${y}">${nameCell(a, false)}</div>${mark}${ev}${inB(a) ? '' : `<button class="near" data-acc="${esc(a.id)}" style="grid-row:${y}">${nearCell(a)}</button>`}`;
  }).join('');
  const blk = B.map((b) => { const i = days.indexOf(dayOf(b.rec)), o = ord(b.L[0]), g = `grid-row:${b.i + 2}/${b.i + 2 + b.L.length}`, id = esc(b.L[0].id); return `${i < 0 ? '' : `<button class="mk ${o.r.ok ? 'plan' : 'ai pl0'}" data-ra="${id}" style="${g};grid-column:${i + 2}"><b>${dd(dayOf(b.rec))} 밤</b><span>${b.L.length > 1 ? `${b.L.length}개 계좌<br>` : ''}${recRows(b.L[0].id).length}종목${b.L.length > 1 ? '<br>' : ' '}${o.r.ok ? '삽니다' : esc(o.r.state)}</span></button>`}<button class="near fam" data-ra="${id}" style="${g}">${famText(b)}</button>`; }).join('');
  return `<section class="board" style="--rows:${L.length}"><div class="hd c0"><span>${L.length}개 계좌 합계</span><span class="amt"><b class="won">${esc(C.won(t.total))}</b>${pc(t.dayPct == null ? null : t.dayPct * 100)}</span></div>${cols}<div class="hd near"><span>남은 조건과 다음에 볼 것</span></div>${row}${blk}</section>${mobile(L, B)}`;
}
function mobile(L, B) {
  const t = tot('all'), rank = (a) => ({ me: 0, ai: 1 }[turn(a)[0]] ?? 2), one = L.filter((a) => !B.some((b) => b.L.includes(a))).sort((a, b) => rank(a) - rank(b));
  const row = (a) => { const v = tot(a.id), [c, s] = turn(a), w = waits(a)[0]; return `<button class="mr" data-acc="${esc(a.id)}"><span><b>${esc(nm(a))}</b><small class="${c}">${esc(s)}</small></span><span class="amt">${wonOf(v.total)}${pc(v.dayPct == null ? null : v.dayPct * 100)}</span><span class="wh"><span>${esc(w ? w.n : ord(a).st.line)}</span><em>${w ? cnt(w).replace('조건 ', '') : ''}</em></span></button>`; };
  return `<section class="mob"><p class="mt"><span>${L.length}개 계좌 합계</span><b class="won">${esc(C.won(t.total))}</b>${pc(t.dayPct == null ? null : t.dayPct * 100)}</p>${B.map((b) => `<button class="mr fm ${ord(b.L[0]).r.ok ? '' : 'hold'}" data-ra="${esc(b.L[0].id)}"><span><b>${esc(b.L.map(nm).join(', '))}</b><small>${dd(dayOf(b.rec))} 매수 예정</small></span><span class="wh"><span>${famText(b).replace('</b><small>', '. ').replace(/<\/?(small|span|b)[^>]*>/g, ' ')}</span></span></button>`).join('')}${one.map(row).join('')}</section>`;
}
const dirOf = () => { const s = C.stance; return s ? { d: s.direction || '', ok: isDay(s.valid_until) && s.valid_until >= kday(NOW()), u: s.valid_until } : null; };
function foot() {
  const sp = splits(), a = sp.find((x) => /아스트라/.test(x.who)) || sp[0], c = newsOf()[0], n = arr(S0().not)[0], d = dirOf();
  const cell = (at, h, t) => `<button ${at}><small>${h}</small><b>${esc(t)}</b></button>`;
  return `<section class="foot">${cell('data-sp="0"', `의견이 갈린 곳 ${sp.length}건`, a ? `${bare(a.on)}: ${a.ours}. ${a.who}의 의견은 ‘${a.say}’입니다` : noSplit())}${cell(c ? `data-ra="${esc(c.a.id)}"` : 'data-sp="0"', '최근에 반영한 것', c ? c.cause?.line || c.why || '첫 추천을 정했습니다' : '아직 없습니다')}${cell('data-sp="0"', '하지 않을 일', n ? n[0] : '정한 것이 없습니다')}${cell('data-sp="0"', '시장 판단', d ? `${d.d}. ${d.ok ? `${md(d.u)}까지 봅니다` : '기한이 지나 새 판단을 기다립니다'}` : '시장 판단을 읽지 못했습니다')}</section>`;
}
function tickets() {
  const now = NOW(), T = A().filter((a) => buyingNow(ord(a), now)), R = A().filter((a) => !T.includes(a)), t = tot('all');
  return `<section class="tix" style="--n:${Math.min(3, T.length)}">${T.map((a) => { const o = ord(a), R2 = o.plan.rows, k = R2.filter((r) => (o.fill.done[r.t] || 0) >= r.n).length; return `<button class="tk ${o.fill.end ? 'fin' : ''}" data-acc="${esc(a.id)}"><p><span><b>${esc(nm(a))}</b></span><em>${o.fill.end ? '끝냄' : `${R2.length}종목 중 ${k}종목 샀음`}</em></p>${R2.map((r) => `<div class="${(o.fill.done[r.t] || 0) >= r.n ? 'ok' : ''}"><span><b>${esc(r.t)}</b>${esc(tname(a.id, r.t))}</span><strong>${o.fresh ? `${N(r.n)}주` : `${n1(r.w)}%`}</strong></div>`).join('')}<p class="end"><span>${o.fresh ? '살 주식 수' : '주식 수는 새 종가로 다시 계산합니다'}</span><b>${o.fill.end ? '주문표 보기' : k ? '이어서 사기' : o.fill.paid && o.fill.fx ? '주문표 열기' : o.fill.paid ? '환전 확인하기' : '입금 확인하기'}</b></p></button>`; }).join('')}</section>
  ${R.length ? `<section class="rest"><h2>나머지 ${R.length}개 계좌<span class="amt">${A().length}개 계좌 <b class="won">${esc(C.won(t.total))}</b>${pc(t.dayPct == null ? null : t.dayPct * 100)}</span></h2><div>${R.map((a) => `<div>${nameCell(a, true)}${nearCell(a)}</div>`).join('')}</div></section>` : ''}`;
}
const todayView = () => { const s = sayToday(A(), BOOK.data, NOW(), ord); return `${band(s)}${s.buy ? tickets() : board()}${foot()}`; };
const tname = (id, t) => bare(recRows(id).find((r) => r.t === t)?.name || C.nameK?.(t) || t);

/* ------------------------------------------------------------------ 계좌 */
const listNav = (L) => `<nav class="list" aria-label="계좌 고르기">${L.join('')}</nav>`;
const accList = () => listNav([`<button data-acc="all" aria-pressed="${U.acc === 'all'}"><b>모두</b><small class="won">${esc(C.won(tot('all').total))}</small></button>`, ...A().map((a) => { const [c, t] = turn(a); return `<button data-acc="${esc(a.id)}" aria-pressed="${a.id === U.acc}"><b>${esc(nm(a))}</b><small class="${c}">${esc(t)}</small></button>`; })]);
const dated = (s) => (s.date ? `${md(s.date)} 판단` : '판단 기록 없음');
function accHead(a, o, cls, h) { return `<div class="ah ${cls}"><div><p>${esc(nm(a))}, ${dated(o.st)}${S0().accounts?.[a.id]?.who ? ` · ${esc(S0().accounts[a.id].who)}` : ''}</p><h1>${esc(h)}</h1></div><div class="seg" role="group"><button data-part="do" aria-pressed="${U.part === 'do'}">할 일</button><button data-part="money" aria-pressed="${U.part === 'money'}">금액과 배당</button></div></div>`; }
const brief = (w) => (w?.grade ? `<ol class="bf">${GK.map((k, i) => { const t = [w.change, w.moat, ...nowPair(w)][i]; return t ? `<li>${RT(w.grade[k])}<span><small>${GQ[i]}</small><b>${esc(firstLine(t))}</b></span></li>` : ''; }).join('')}</ol>` : '');
const lines = (t) => String(t || '').match(/[^.!?]+(?:[.!?](?=\d)[^.!?]+)*[.!?]?/g)?.map((x) => x.trim()).filter(Boolean) || [];
const firstLine = (t) => (lines(t)[0] || '').replace(/\.$/, '');
/* 장부의 now 한 칸에 실적과 주가가 함께 있다. 주가를 말하는 문장만 넷째 칸으로 옮긴다. 나눌 수 없으면 둘을 한 칸에 둔다 */
export function nowPair(w) { const L = lines(w?.now), p = L.filter((x) => /주가|이익의 \d|고점/.test(x)), e = L.filter((x) => !p.includes(x)); return p.length && e.length ? [e.join(' '), p.join(' ').replace(/^(다만|하지만) /, '')] : [L.join(' '), '']; }
const leftBox = (a, h) => { const usd = arr(a.holdings).some((x) => /^[A-Z.\-]+$/.test(x.key || '')) || a.cur === 'USD' || !!a.cash?.USD; return `<div class="lft"><h3>${h}</h3><p><input data-left="${esc(a.id)}" data-cur="${usd ? 'USD' : 'KRW'}" inputmode="decimal" aria-label="남은 현금"> ${usd ? '달러' : '원'} <button class="gs" data-saveleft="${esc(a.id)}">저장</button></p><em class="er" role="alert"></em></div>`; };
const needCash = (a) => AP(a.id)?.gap?.cash === false;
function planView(a, o) {
  const P = o.plan, F = o.fill, R = P.rows, done = (r) => F.done[r.t] || 0, k = R.filter((r) => done(r) >= r.n).length, full = k === R.length, now = NOW(), sum = R.reduce((s, r) => s + r.usd, 0) + (P.left || 0), day = o.r.rec.order_day;
  const sel = R[Math.min(U.sel, R.length - 1)], w = whyOf(a.id, sel.t), cur = R.findIndex((r) => done(r) < r.n); let rest = sum;
  const step = !F.paid ? 0 : !F.fx ? 1 : now < o.from ? 2 : full ? 4 : 3, buyDay = now >= Date.parse(`${day}T00:00+09:00`);
  const ST = [['입금 확인', '살 돈이 계좌에 들어왔는지 봅니다', 'paid', '입금 확인했음'], ['환전', '전액을 달러로 바꿉니다', 'fx', '환전했음'], ['자정까지 대기', `${md(addDay(day, 1))} 0시가 되면 주문합니다`], ['0시부터 6시', '지정가로 한꺼번에 주문합니다'], ['모두 산 뒤', '남은 달러를 적고 체결 내역을 올립니다']];
  return `<div class="steps">${ST.map(([t, s, key, btn], i) => `<div class="${i < step ? 'ok' : i === step && buyDay ? 'on' : ''}"><b>${t}</b><small>${s}</small>${key && buyDay && i === step ? `<button data-fl="${key}">${btn}</button>` : key && i === step - 1 && !k && buyDay ? `<button class="undo" data-fl="${key}" data-off="1">되돌리기</button>` : ''}</div>`).join('')}</div>
  <div class="two order"><section><div class="oh"><span>종목</span><span>주식 수</span><span>최대 금액</span><span class="key"><i></i>이번에 씀 <u></u>남음</span><span></span></div>
  ${R.map((r, i) => { const ok = done(r) >= r.n, f = done(r), from = rest; rest -= r.usd; return `<div class="or ${ok ? 'ok' : ''} ${o.open && i === cur ? 'cur' : ''} ${r === sel ? 'sel' : ''}" data-sel="${i}"><span><b>${esc(tname(a.id, r.t))} <i>${esc(r.t)}</i></b><small>${f && !ok ? `<b class="pt">${N(f)}주 샀음, ${N(r.n - f)}주 남음</b>` : `지정가 ${(+r.cap).toLocaleString('ko-KR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}달러까지`}</small>${o.open && !ok ? (U.edit === i ? `<label class="ed">산 주식 수 <input data-fill="${esc(r.t)}" data-max="${r.n}" inputmode="numeric" value="${f || ''}"></label>` : `<button class="undo" data-edit="${i}">일부만 샀음</button>`) : ''}</span><strong>${N(ok ? r.n : r.n - f)}주</strong><span class="won usd">${N(r.usd)}달러</span><span class="stair"><i style="width:${Math.max(0, rest / sum * 100)}%"></i><u style="left:${Math.max(0, rest / sum * 100)}%;width:${(from - rest) / sum * 100}%"></u></span><span class="mo won">최대 ${N(r.usd)}달러</span>${buyDay ? `<button data-done="${esc(r.t)}" data-n="${r.n}" ${o.open || (ok && !F.end && now >= o.from) ? '' : 'disabled'}>${ok ? '✓ 샀음' : f ? '나머지 샀음' : '샀음'}</button>` : '<em></em>'}</div>`; }).join('')}
  <div class="sum"><p>${F.end ? '오늘 주문을 모두 마쳤습니다. 체결 내역을 올리면 보유 종목에 반영합니다.' : !o.fresh ? esc(P.note || '사는 날 아침에 새 종가로 주식 수를 다시 계산합니다.') : full ? '모두 샀습니다. 남은 달러를 적어 주세요.' : `모두 체결된 종목만 ‘샀음’을 누르세요. ${esc(P.add || '')}`}</p>${full ? `${leftBox(a, '사고 남은 현금')}<p>${F.end ? '<button class="undo" data-fl="end" data-off="1">되돌리기</button>' : '<button class="more" data-fl="end">주문을 마쳤음</button>'} <button class="lk" data-go="upload">체결 내역 올리기 ›</button></p>` : ''}</div></section>
  <section class="side"><div class="seg sg" role="group"><button data-sd="0" aria-pressed="${!U.sd}">사는 이유</button><button data-sd="1" aria-pressed="${!!U.sd}">산 뒤에는</button></div>${U.sd ? `${arr(o.st.next).map((t) => `<p>${esc(t)}</p>`).join('')}<h3>하지 않을 일</h3>${arr(o.st.no).map((t) => `<p>${esc(t)}</p>`).join('')}` : `<h2>${esc(tname(a.id, sel.t))} (${esc(sel.t)})</h2>${w ? `${brief(w)}${arr(w.anti)[0] ? `<h3>가장 센 반대</h3><p>${esc(w.anti[0].q)}</p>` : ''}<h3>파는 때</h3><p>${esc(w.sell || '')}</p><button class="lk" data-rs="${esc(sel.t)}" data-of="${esc(a.id)}">근거와 반대 의견 모두 보기 ›</button>` : '<p>이유를 불러오지 못했습니다.</p>'}`}</section></div>`;
}
/* 추천이 확정되기 전의 살 종목: 주식 수 없이 비중만 */
function soonView(a, o) {
  const R = recRows(a.id), M0 = Math.max(...R.map((r) => r.w), 20), alt = arr(o.r.rec.alt).find((x) => arr(x.rows).length);
  return `<div class="two dv"><section><h2>${!HARD.has(o.r.k) && dayOf(o.r.rec) >= kday(NOW()) ? `${md(dayOf(o.r.rec))}에 담을 비중` : '추천 비중'}</h2><ul class="own"><li><span>종목</span><span class="ax"><i>0</i><i>${n1(M0)}%</i></span><span>비중</span><span></span></li>${R.map((r) => `<li><span>${esc(r.name)}</span><span class="bar"><i style="width:${r.w / M0 * 100}%"></i></span><b>${n1(r.w)}%</b>${RD(whyOf(a.id, r.t))}</li>`).join('')}</ul></section>
  <section class="side"><h2>${esc(o.r.ok ? '주식 수를 확인하고 있습니다' : '확정되기 전에는 주문하지 마세요')}</h2>${o.r.ok ? `<p>${esc(o.why || '사는 날 아침에 새 종가로 주식 수를 계산합니다.')}</p>` : '<p>주식 수와 지정가는 확정된 뒤에 나옵니다.</p>'}${alt ? `<h3>조건에 걸리면</h3><p>${esc(weightLine(alt.rows.map((x) => ({ ...x, name: tname(a.id, x.t) }))))}만 담습니다.</p>` : ''}${arr(o.st.next).length ? '<h3>산 뒤에는</h3>' : ''}${arr(o.st.next).map((t) => `<p>${esc(t)}</p>`).join('')}<p class="lks"><button class="lk" data-ra="${esc(a.id)}">이 계좌의 추천</button><button class="lk" data-full="${esc(a.id)}">판단 전문</button></p></section></div>`;
}
const nextBox = (o) => `<section><h3>다음에 할 일</h3><ol>${arr(o.st.next).map((t) => `<li>${esc(t)}</li>`).join('') || '<li>새 정리를 기다립니다.</li>'}</ol></section><section><h3>하지 않을 일</h3><ul class="no">${arr(o.st.no).map((t) => `<li>${esc(t)}</li>`).join('')}</ul></section>`;
const ownRows = (a) => C.rowsOf(a.id).map((r) => ({ n: r.isCash ? CASH : C.nameK?.(r.key) || r.name, w: r.weight * 100, p: r.plPct == null ? null : r.plPct * 100, cash: r.isCash, key: r.key, v: r.value })).sort((x, y) => y.w - x.w);
function doView(a, o) {
  const L = ownRows(a), top = L[0]?.w > 40 ? Math.ceil(L[0].w / 10) * 10 : 40, W = o.st.kind === 'ok' ? waits(a) : [], nc = needCash(a);
  return `<div class="two dv"><section><h2>담은 것</h2><ul class="own ${L.length < 5 ? 'few' : ''}"><li><span>종목</span><span class="ax"><i>0</i><i>${top}%</i></span><span>${nc ? '현금 빼고' : '비중'}</span><span>수익률</span></li>${L.map((r) => `<li><span>${esc(r.n)}</span><span class="bar"><i style="width:${Math.min(100, r.w / top * 100)}%"></i></span><b>${r.w.toFixed(1)}%</b>${r.p == null ? '<span></span>' : pc(r.p)}</li>`).join('')}</ul></section>
  <section class="side">${nc ? leftBox(a, '이 계좌에 남은 현금을 적어 주세요') : ''}<h2>${W.length ? '조건을 기다리는 매매' : '지금 상태'}</h2>${W.map((w, i) => `<details class="cond" name="cond" ${i ? '' : 'open'}><summary class="rl"><p>${what(w)}<em>${cnt(w)}</em></p></summary><ul>${arr(w.c).map((c) => `<li class="${esc(c[0])}"><i></i><span>${esc(c[1])}<small>${esc(c[2] || '')}</small></span><em>${{ y: '맞음', n: '아직', q: '확인 중' }[c[0]] || ''}</em></li>`).join('')}</ul></details>`).join('') || `<p>${esc(o.st.line)}</p>`}<p class="lks"><button class="lk" data-ra="${esc(a.id)}">이 계좌의 추천</button><button class="lk" data-full="${esc(a.id)}">판단 전문</button></p></section></div><div class="two eq">${nextBox(o)}</div>`;
}
const G4 = ['지수', 'AI와 반도체', '개별 종목', '현금과 채권'];
const grp = (r) => { if (r.isCash) return 3; const i = S0().axis?.[r.key]; return i === 5 ? 3 : i === 0 || i === 1 ? 0 : i >= 2 && i <= 4 ? 1 : 2; };
const mixOf = (id) => C.rowsOf(id).reduce((m, r) => { m[grp(r)] += r.weight * 100; return m; }, [0, 0, 0, 0]);
const stk = (m) => `<div class="stk">${m.map((v, g) => (v >= 0.5 ? `<div class="g${g}" style="flex:${v}">${v > 9 ? `<b>${G4[g]}</b><span>${Math.round(v)}%</span>` : ''}</div>` : '')).join('')}</div>`;
const slot = (id, k, f) => { const key = `${id}|${k}|${C.fp(id)}`; /* 보유가 바뀌면 다시 잰다 */ if (key in QP) return QP[key]; QP[key] = undefined; Promise.resolve(f()).catch(() => null).then((v) => { QP[key] = v || null; if (U.tab === 'acc') paint(); }); return undefined; };
function moneyView(a) {
  const v = tot(a.id), dv = slot(a.id, 'dv', () => C.divs(a.id)), pp = slot(a.id, 'pp', () => C.perfs(a.id)), wait = '<p class="sm">계산하고 있습니다.</p>';
  const mon = dv ? Array.from({ length: 12 }, (_, i) => { const d = new Date(`${kday(NOW()).slice(0, 7)}-15T00:00Z`); d.setUTCMonth(d.getUTCMonth() + i); const ym = d.toISOString().slice(0, 7); return [ym, dv.events.filter((e) => kday(e.date).slice(0, 7) === ym).reduce((s, e) => s + e.amt, 0)]; }) : [], MX = Math.max(...mon.map((m) => m[1]), 1);
  const cm = pp ? [1, 3, 5].map((y) => [y, pp.me?.[y], pp.spy?.[y]]).filter((x) => x[1] || x[2]) : [], MC = Math.max(1, ...cm.flatMap((x) => [Math.abs(x[1]?.cagr || 0) * 100, Math.abs(x[2]?.cagr || 0) * 100]));
  const hb = (n, x, c) => `<div class="hb ${c}"><span>${n}</span><i style="width:${x ? Math.max(1, Math.abs(x.cagr) * 100 / MC * 100) : 0}%"></i><b>${x ? `${sg(x.cagr * 100)}%` : '없음'}</b></div>`;
  return `<div class="three"><section><h2>금액</h2><p class="big won">${esc(C.won(v.total))}</p><p>${v.dayPct == null ? '' : `지난 종가보다 ${pc(v.dayPct * 100)}`}</p>${v.plPct == null ? '' : `<p>산 값보다 ${pc(v.plPct * 100)}</p>`}<h3>묶음별 비중</h3>${stk(mixOf(a.id))}${needCash(a) ? leftBox(a, '남은 현금을 적어 주세요') : ''}</section>
  <section><h2>${dv ? `배당은 1년에 <span class="won">${esc(C.won(dv.annual))}</span>쯤입니다` : '배당'}</h2>${dv === undefined ? wait : dv && dv.annual > 0 ? `<div class="cols">${mon.map(([ym, x]) => `<div><b class="won">${x ? esc(C.won(x).replace(/ ?원$/, '')) : ''}</b><i style="height:${x / MX * 100}%"></i><small>${+ym.slice(5)}${x ? '월' : ''}</small></div>`).join('')}</div><p class="sm">지난 1년에 준 배당이 이어진다고 보고 추정한 세전 금액입니다.</p>` : '<p>앞으로 1년에 들어올 배당이 없습니다.</p>'}</section>
  <section><h2>지금 비중으로 지난 몇 년을 보냈다면</h2>${pp === undefined ? wait : cm.length ? `${cm.map(([y, m, s]) => `<div class="cmp"><h3>${y}년, 1년 평균</h3>${hb('내 비중', m, '')}${hb('S&P500', s, 'q')}</div>`).join('')}<p class="sm">지금 담은 비중으로 과거를 다시 계산했습니다. 실제로 번 돈이 아닙니다.</p>` : '<p>계산할 기록이 모자랍니다.</p>'}</section></div>`;
}
function allView() {
  const t = tot('all'), L = A().map((a) => ({ a, v: tot(a.id), m: mixOf(a.id) })), M0 = Math.max(...L.map((x) => x.v.total), 1), all = mixOf('all'), hit = L.map((x) => [x.a, x.v.total * x.m[1] / 100 * 0.3]).filter((x) => x[1] > 0).sort((p, q) => q[1] - p[1]), H = Math.max(...hit.map((x) => x[1]), 1), top = all.indexOf(Math.max(...all));
  const lose = hit.reduce((s, x) => s + x[1], 0);
  return `<div class="ah"><div><p>${A().length}개 계좌 모두${t.dayPct == null ? '' : ` · 지난 종가보다 ${pc(t.dayPct * 100)}`}</p><h1>모두 합치면 ${G4[top]} 비중이 ${Math.round(all[top])}%로 가장 큽니다</h1></div><p class="big won">${esc(C.won(t.total))}</p></div>
  <div class="two dv"><section><p class="lg">${G4.map((n, g) => `<span><i class="g${g}"></i>${n} <b>${Math.round(all[g])}%</b></span>`).join('')}<span class="r">지난 종가 대비</span></p>${L.map(({ a, v, m }) => `<button class="mx" data-acc="${esc(a.id)}"><span><b>${esc(nm(a))}</b><small class="won">${esc(C.won(v.total))}</small></span><span class="mb"><u style="width:${v.total / M0 * 100}%">${m.map((x, g) => (x >= 0.5 ? `<i class="g${g}" style="flex:${x}"></i>` : '')).join('')}</u></span>${a.holdings?.length ? pc(v.dayPct == null ? null : v.dayPct * 100) || '<b>–</b>' : `<b class="nil">${CASH}</b>`}</button>`).join('')}</section>
  <section class="side"><h2>AI와 반도체가 30% 내리면</h2><p>전체 돈은 <b class="won">${esc(C.won(lose))}</b>, ${(lose / Math.max(1, t.total) * 100).toFixed(1)}% 줄어듭니다.</p><h3>많이 줄어드는 계좌</h3>${hit.slice(0, 6).map(([a, x]) => `<div class="hb hit"><span>${esc(nm(a))}</span><i style="width:${x / H * 100}%"></i><b class="won">${esc(C.won(x).replace(/ ?원$/, ''))}</b></div>`).join('')}<p class="lks"><button class="lk" data-go="account">계좌 금액 고치기</button><button class="lk" data-go="upload">화면 사진 올리기</button></p></section></div>`;
}
function accView() {
  const a = aOf(U.acc); if (!a) return `<div class="ac">${accList()}<div class="body">${allView()}</div></div>`;
  const o = ord(a), buy = buyingNow(o, NOW()) && !o.fill.end, soon = !o.show && arr(o.plan?.rows).length && recRows(a.id).length && !a.holdings?.length;
  const cur = o.show && o.plan.rows.find((r) => (o.fill.done[r.t] || 0) < r.n), h = buy && o.open && cur ? `지금 ${tname(a.id, cur.t)} ${N(cur.n - (o.fill.done[cur.t] || 0))}주를 삽니다` : o.show && !o.fill.end && NOW() < o.to ? `${md(o.r.rec.order_day)} 밤에 ${o.plan.rows.length}종목을 삽니다` : o.r.k !== 'ok' && o.r.k !== 'stop' && o.r.k !== 'prep' ? o.r.line : soon ? o.r.ok ? o.why : o.r.line : o.st.now || o.st.line;
  return `<div class="ac">${accList()}<div class="body">${accHead(a, o, buy && o.open ? 'go' : '', firstLine(h))}${U.part === 'money' ? moneyView(a) : o.show && (!a.holdings?.length || buy) ? planView(a, o) : soon ? soonView(a, o) : doView(a, o)}</div></div>`;
}

/* ------------------------------------------------------------------ 추천 */
const ralist = () => listNav(A().map((a) => { const r = ord(a).r; return `<button data-ra="${esc(a.id)}" aria-pressed="${a.id === U.ra}"><b>${esc(nm(a))}</b><small>${esc(r.state)}</small></button>`; }));
const drop = (v) => String(v || '').replace(/\.\s*$/, '');
/* 목적을 읽는 문장. 석스님이 정하지 않으신 말은 노란 단추 */
function sentence(id) {
  const p = purposeOf(id), I = Object.fromEntries(p.items.map((i) => [i.k, i])), w = (k) => { const i = I[k]; return `<span class="jw"><button data-goal="${k}" class="${i.asked ? (i.mine ? 'nw1' : '') : 'q'}">${esc(drop(i.v))}</button></span>`; };
  const s = [];
  if (p.line) s.push(`${esc(drop(p.line))}입니다.`);
  const a = [I.years && `${w('years')} 두고`, I.goal && `${w('goal')} 벌기를 바랍니다.`].filter(Boolean).join(' '); if (a) s.push(I.goal ? a : a.replace(/ 두고$/, ' 둘 돈입니다.'));
  if (I.fall) s.push(`하락은 ${w('fall')}에서 견딥니다.`);
  if (I.scope && !I.scope.asked) s.push(`ETF는 ${w('scope')}에서 고릅니다.`);
  return s.join(' ');
}
const gapOf = (id) => AP(id)?.gap || {};
/* 줄 그림에 놓을 것: 추천과 지금을 함께 알 때(both), 추천만(rec), 지금만(now) */
export function chartRows(ap, name = (t) => t) {
  const rec = arr(ap?.rec?.rows).filter((r) => r.w > 0 || r.t !== CASH), G = Object.fromEntries(arr(ap?.gap?.rows).map((r) => [r.t, r])), gap = arr(ap?.gap?.rows);
  if (!rec.length) { const L = gap.filter((r) => (r.now ?? r.part) > 0).map((r) => ({ t: r.t, n: bare(r.name || name(r.t)), now: r.now ?? r.part, rec: null })); return { k: 'now', part: ap?.gap?.cash === false, L: L.sort((a, b) => b.now - a.now) }; }
  const both = ap.gap?.cash === true && gap.some((r) => r.diff != null);
  if (!both) return { k: 'rec', L: rec.map((r) => ({ t: r.t, n: bare(r.name || name(r.t)), rec: r.w, now: null })) };
  const L = rec.map((r) => ({ t: r.t, n: bare(r.name || name(r.t)), rec: r.w, now: G[r.t]?.now ?? 0 }));
  for (const r of gap) if (!L.some((x) => x.t === r.t) && r.now > 0) L.push({ t: r.t, n: bare(r.name || name(r.t)), rec: 0, now: r.now });
  return { k: 'both', L };
}
const pickOf = (id, L) => Math.min(L.length - 1, U.pk[id] ?? Math.max(0, L.findIndex((r) => r.t !== CASH)));
/* 종목마다 할 일. 추천이 멈췄으면 사라는 말을 쓰지 않는다 */
function doOf(o, r) {
  const rec = o.r.rec, now = NOW();
  if (o.r.state === '잠정') return ['wt', '확정 전', r.rec ? '확정되면 이 자리에 사는 날이 나옵니다.' : '추천에는 담지 않은 종목입니다.'];
  if (!o.r.ok) return ['wt', '새로 사지 않음', o.r.line];
  if (r.now == null) return ['', '비중만 비교합니다', gapOf(U.ra).reason || ''];
  const d = r.now - r.rec; if (Math.abs(d) < 1) return ['', '그대로 둠', '지금 비중이 추천과 거의 같습니다.'];
  if (r.t === CASH) return ['', d > 0 ? '현금이 더 많음' : '현금이 더 적음', '종목을 추천대로 맞추면 함께 맞춰집니다.'];
  if (d < 0) return ['go', o.show ? `${md(rec.order_day)} 밤에 사기` : '추천보다 적게 담음', o.show ? '주식 수와 지정가는 주문표에 있습니다.' : o.why || `추천까지 ${n1(-d)}%포인트 남았습니다.`];
  return r.rec === 0 ? ['no', '추천에 없는 종목', '추천에는 담지 않은 종목입니다.'] : ['', '추천보다 많이 담음', `추천보다 ${n1(d)}%포인트 많습니다.`];
}
/* 잠정안을 확정한 줄의 moves는 잠정안과 견준 값이라, 가진 것을 파는 말로 읽히지 않게 이름을 붙인다 */
export const settled = (c) => c?.status === '잠정안을 확정함';
const chg1 = (c, hl) => { const m = arr(c.moves).filter((x) => Math.abs((x.a || 0) - (x.b || 0)) >= 0.05), k = 96 / Math.max(1, ...m.flatMap((x) => [x.a || 0, x.b || 0])), s = arr(c.split)[0], h = c.kind === '첫 추천' ? '첫 추천을 정했습니다' : c.cause?.line || c.why;
  return `<div class="cg"><p><b class="kd">${esc(c.kind)}</b><span>${md(kday(c.at))}</span><em>${esc(settled(c) || c.status === '확정 전' ? c.status : c.result === '바꿈' || c.status === '반영했고 그대로' ? c.result || c.status : c.status || c.result)}</em></p><h3>${esc(h)}</h3>${settled(c) && m.length ? '<p class="wy1"><b>잠정안에서 달라진 것</b></p>' : ''}${(c.kind === '첫 추천' ? [] : m.slice(0, 6)).map((x) => `<div class="mvr"><span>${esc(bare(x.name))}</span><i><u style="width:${(x.a || 0) * k}%"></u></i><b>${n1(x.a || 0)}% → ${n1(x.b || 0)}%</b><i class="af"><u style="width:${(x.b || 0) * k}%"></u></i></div>`).join('')}${c.kind === '첫 추천' && c.cause?.line ? `<p class="wy1">${esc(c.cause.line)}</p>` : ''}${c.means ? `<p class="wy1">${esc(c.means)}</p>` : ''}${c.why && c.why !== h && drop(c.why) !== drop(hl) ? `<p class="wy1">${esc(c.why)}</p>` : ''}${s ? `<p class="no1"><b>반대</b> ${esc(s.who)}: ${esc(bare(s.on))}, ${esc(s.say)}</p>` : ''}</div>`; };
/* 같은 날 실적이 여럿이면 회사 이름만 이어 한 줄로 */
const whatOf = (L) => { const E = L.filter((x) => x.kind === '실적'), nmE = (x) => String(x.what || '').replace(/ ?실적 발표.*$/, ''); return [E.length ? `${E.map((x) => (E.length > 1 ? bare(nmE(x)) : nmE(x))).join(', ')} 실적` : '', ...L.filter((x) => x.kind !== '실적').map((x) => x.what)].filter(Boolean).join(', '); };
function watchRows(id) {
  const G = []; for (const w of arr(AP(id)?.watch)) { const p = last(G); if (p && w.date && p.date === w.date) { p.L.push(w); } else G.push({ date: w.date, L: [w], now: w.now, state: w.state, st: w.kind }); }
  return G.sort((a, b) => (a.date ? 1 : 0) - (b.date ? 1 : 0) || (a.date > b.date ? 1 : -1)).map((w, n) => `<details class="nxr" name="nxr" ${n || (innerHeight <= 880 && innerWidth > 760) ? '' : 'open'}><summary><b>${w.date ? md(w.date) : '매주'}</b><span>${esc(whatOf(w.L))}</span></summary><div>${w.L.map((x) => `<p>${w.L.length > 1 ? `<b>${esc(whatOf([x]))}</b> ` : ''}${esc(x.line || '')}</p>`).join('')}${w.state === '모름' ? '<p><b class="un">자료를 읽지 못해 어느 쪽인지 모릅니다</b></p>' : !w.date && w.now ? `<p><b class="un ${w.state === '닿음' ? 'hit1' : ''}">${esc(w.now)}</b></p>` : ''}</div></details>`).join('') || '<p class="sm">날짜가 정해진 것이 없습니다.</p>';
}
function recommend() {
  const a = aOf(U.ra), id = a.id, ap = AP(id), o = ord(a), CR = chartRows(ap, C.nameK), L = CR.L, rec = o.r.rec, un = purposeOf(id).items.filter((i) => !i.asked);
  const head = `<div class="pp ${L.length > 6 ? 'mny' : ''}"><div class="pt"><small>${esc(nm(a))}, ${isDay(rec?.date) ? `${md(rec.date)} 판단${rec.conf ? `, 확신 ${esc(rec.conf)}%` : ''}` : esc(o.r.state)}</small><button data-acc="${esc(id)}">${o.show ? '주문표 보기' : '내 계좌 보기'} ›</button></div><h1>${sentence(id) || esc(drop(o.r.line))}</h1><p>${esc([o.r.ok || !sentence(id) ? '' : o.r.line, rec?.headline ? dot(rec.headline) : '', rec?.fit?.line && rec.fit.line !== rec.headline ? dot(rec.fit.line) : ''].filter(Boolean).join(' '))}</p></div>`;
  if (!L.length) return `${head}<div class="nod"><h2>아직 보여 드릴 추천이 없습니다</h2><p>자료가 들어오면 이 자리에 비중과 이유가 나옵니다.</p></div>`;
  if (CR.k === 'now') return `${head}<div class="rc w1"><section class="cv"><div id="rcv"></div>${CR.part ? `<p class="sm ptn">${esc(gapOf(id).reason || '남은 현금을 몰라 종목끼리의 비중만 보여 드립니다.')}</p>` : ''}</section>${ask3(id, un)}</div>`;
  const k = pickOf(id, L), r = L[k], w = whyOf(id, r.t), row = arr(rec.rows).find((x) => x.t === r.t), [c, t, s] = doOf(o, r), G = gapOf(id), alt = arr(rec.alt).find((x) => arr(x.rows).length), sp = splits().findIndex((x) => x.id === id);
  return `${head}<div class="rc ${L.length > 7 ? 'wide' : ''}"><section class="cv"><div id="rcv"></div>
  <div class="wh1" id="pick"><div><h2>${esc(r.n)}</h2><small>추천 ${n1(r.rec)}%${r.now == null ? '' : `, 지금 ${n1(r.now)}%`}</small>${RD(w)}</div><p>${esc(row?.fit ? dot(row.fit) : w ? dot(firstLine(w.change)) : '')} ${esc(row?.hit ? dot(row.hit) : '')}</p><div><b class="${c}">${esc(t)}</b><small>${esc(s)}</small>${w ? `<button class="lk" data-rs="${esc(r.t)}">이유와 반대 의견 ›</button>` : ''}</div></div>
  <div class="gapl ${o.r.ok ? '' : 'hot'}"><b>${o.r.ok ? '지금 계좌와 다른 이유' : rec.tentative ? '비중이 아직 확정되지 않았습니다' : o.r.state === '잠정' ? '잠정 추천입니다' : '새로 사지 마세요'}</b><p>${rec.tentative && alt ? `위의 비중은 조건에 걸리지 않을 때입니다. 걸리면 ${esc(weightLine(alt.rows.map((x) => ({ ...x, name: tname(id, x.t) }))))}만 담습니다.` : esc((o.r.state === '잠정' ? '' : G.reason) || o.r.line)}</p>${needCash(a) ? leftBox(a, '남은 현금') : ''}</div></section>
  <section class="side"><div class="chs"><h2>최근에 바뀐 것</h2>${arr(ap.changes).slice(0, 6).map((c) => chg1(c, rec.headline)).join('') || '<p class="sm">아직 바뀐 것이 없습니다.</p>'}</div><div class="nxs"><h2 class="nx2">다음에 바뀔 수 있는 때</h2>${watchRows(id)}<p class="lks"><button class="lk" data-rs="all">함께 보기</button><button class="lk" data-sp="${Math.max(0, sp)}">갈린 의견과 시장</button></p></div></section></div>`;
}
const field = (i) => { const u = UNIT[i.k], v = u ? (String(i.v || '').match(/\d+(?:\.\d+)?/) || [''])[0] : drop(i.v); return `<span class="gv">${u?.pre || ''}${u ? `<input data-an="${i.k}" data-was="${esc(v)}" inputmode="decimal" value="${esc(v)}" aria-label="${esc(i.label)}">${u.u}` : `<textarea class="lng" rows="2" data-an="${i.k}" data-was="${esc(v)}" aria-label="${esc(i.label)}">${esc(v)}</textarea>`}</span>`; };
const haltLine = (ids) => (ids.some((x) => recRows(x).length) ? '값을 바꾸시면 추천을 다시 정할 때까지 매수 안내를 멈춥니다. 그대로 저장하시면 멈추지 않습니다.' : '');
const shareLine = (id, ks) => { const L = [...new Set(ks.flatMap((k) => sharedBy(id, k)))].filter((x) => x !== id); return L.length ? `${L.map(nmId).join(', ')} 계좌에도 함께 적용합니다.` : ''; };
/* 첫 추천 전: 아직 정하지 않으신 것을 이 자리에서 받는다 */
function ask3(id, un) {
  if (!un.length) { const p = purposeOf(id).items; return `<section class="as3 no"><div><h2>목적은 모두 정하셨습니다</h2><p>밑줄 친 말을 누르면 언제든 고칠 수 있습니다.</p></div>${p.filter((i) => ['products', 'limits', 'wont'].includes(i.k)).map((i) => `<button data-goal="${i.k}"><small>${esc(i.label)}</small><b>${esc(drop(i.v))}</b></button>`).join('')}</section>`; }
  return `<section class="as3" style="--n:${un.length}"><div><h2>노란 곳 ${un.length > 1 ? `${['', '', '두', '세', '네'][un.length] || un.length} 가지를` : '하나를'} 확인해 주세요</h2><p>말씀이 없어 이렇게 잡아 두었습니다. 맞으면 그대로 저장해 주세요. ${esc(shareLine(id, un.map((i) => i.k)))} ${haltLine([...new Set(un.flatMap((i) => sharedBy(id, i.k)))])}</p></div>${un.map((i) => `<label><small>${esc(i.label)}</small><b>${esc(UNIT[i.k]?.q || `${i.label}를 이렇게 할까요`)}</b>${field(i)}<em class="er" role="alert"></em></label>`).join('')}<button class="gs" data-save="${esc(id)}" data-all="1">저장</button></section>`;
}
function goalBox(k) {
  const id = U.ra, p = purposeOf(id), i = p.items.find((x) => x.k === k), L = sharedBy(id, k).filter((x) => x !== id);
  return `<div class="dh"><h2>${esc(nmId(id))}의 목적</h2><button data-close="1">닫기</button></div><p>고치시면 다음 판단부터 이 목적으로 추천을 다시 정합니다.</p>
  <label class="gi on"><span>${esc(i.label)}</span>${field(i)}<small>${i.asked ? esc(i.src?.text ? `${md(i.src.date)}에 “${i.src.text}”라고 말씀하셨습니다.` : '') : '아직 말씀이 없어 이렇게 잡아 두었습니다.'}</small><em class="er" role="alert"></em></label>
  ${L.length ? `<div class="shr2"><small>함께 고칠 계좌</small>${L.map((x) => `<label><input type="checkbox" data-with="${esc(x)}" checked> ${esc(nmId(x))}</label>`).join('')}</div>` : ''}${haltLine([id, ...L]) ? `<p class="hl">${haltLine([id, ...L])}</p>` : ''}<button class="gs" data-save="${esc(id)}">저장</button>
  <h3>나머지 목적</h3>${p.items.filter((x) => x.k !== k).map((x) => `<button class="qq" data-goal="${esc(x.k)}"><small>${esc(x.label)}${x.asked ? '' : ' · 확인 전'}</small>${esc(x.v)}</button>`).join('')}`;
}
/* 줄 하나로 그린다. 가로줄이 추천, 위는 더 담은 것, 아래는 덜 담은 것. 견줄 수 없으면 높이가 비중 */
function recChart(c) {
  if (!c.ro) { c.ro = new ResizeObserver(() => { if (c.isConnected && c.sz !== `${c.clientWidth},${c.clientHeight}`) recChart(c); }); c.ro.observe(c); }
  const m = innerWidth <= 760; if (!m) c.style.height = '';
  const id = U.ra, CR = chartRows(AP(id), C.nameK), L = CR.L, one = CR.k !== 'both', val = (r) => (CR.k === 'now' ? r.now : r.rec), k = CR.k === 'now' ? -1 : pickOf(id, L), n = L.length || 1, d = L.map((r) => (one ? val(r) : r.now - r.rec)); let o = '';
  const cap0 = CR.k === 'now' ? (CR.part ? '지금 담은 종목끼리의 비중' : '지금 담은 비중') : AP(id)?.rec?.tentative ? '조건에 걸리지 않을 때의 추천 비중' : '추천 비중';
  const lab = (r) => `${esc(r.n)}, ${r.rec == null ? '' : `추천 ${n1(r.rec)}%`}${r.now == null ? '' : ` 지금 ${n1(r.now)}%`}`, name = (r) => `<div class="nm1">${esc(r.n)}</div><div class="wt1">${n1(val(r))}<i>%</i></div>`, cls = (i) => (i === k ? ' on' : ''), dash = 'background:repeating-linear-gradient(90deg,#15171a 0 8px,transparent 8px 16px)';
  if (!m) {
    const W = c.clientWidth, H = c.clientHeight, cw = W / n, two = !m && L.some((r) => r.n.length * (H < 330 ? 15 : 17) > cw), T = (H < 330 ? 62 : 78) + (two ? 20 : 0), fitS = (s) => { const up = Math.max(...d.map((x) => (one ? x * s + T : x > 0.05 ? x * s + 26 : T))), dn = one ? 4 : Math.max(...d.map((x) => (x > 0.05 ? T : x < -0.05 ? -x * s + 30 : 26))); return [up, dn, up + dn]; };
    let s = 60; while (s > 0.3 && fitS(s)[2] > H - (one ? 26 : 44)) s -= 0.3; const [up, , all] = fitS(s), y0 = one ? H - 4 : Math.round(22 + (H - 44 - all) / 2 + up);
    if (k >= 0) L.forEach((r, i) => { o += `<button class="hit${cls(i)}" style="left:${cw * (i + 0.5)}px;width:${cw - 6}px" data-pk="${i}" aria-pressed="${i === k}" aria-label="${lab(r)}"></button>`; });
    o += `<div class="mid" style="top:${y0 - 1}px;${CR.k === 'now' ? dash : ''}"></div>`;
    L.forEach((r, i) => { const x = cw * (i + 0.5), h = Math.abs(d[i]) * s, B = (t, y, k2) => `<div class="it ${k2}" style="left:${x}px;width:${cw}px;top:${y}px">${t}</div>`, now = `지금 <b>${n1(r.now)}%</b>`, bar = (y) => `<div class="st" style="left:${x}px;top:${y}px;height:${h}px"></div>`;
      if (one) o += bar(y0 - h) + B(name(r), y0 - h - 6, 'ab'); else if (d[i] > 0.05) o += bar(y0 - h) + B(now, y0 - h - 2, 'nw2 ab') + B(name(r), y0 + 9, ''); else o += B(name(r), y0 - 7, 'ab') + (d[i] < -0.05 ? bar(y0) + B(now, y0 + h + 3, 'nw2') : B('지금도 같음', y0 + 6, 'nw2')); });
    o += one ? `<div class="up1" style="top:0">${cap0}</div>` : `<div class="up1" style="top:0">${d.some((x) => x > 0.05) ? '추천보다 많이 담음 ↑' : '가로줄이 추천 비중입니다'}</div>${d.some((x) => x < -0.05) ? '<div class="up1" style="bottom:2px">추천보다 적게 담음 ↓</div>' : ''}`;
  } else {
    const rh = 70, W = c.clientWidth, MX = Math.max(3, ...d.map(Math.abs)), y = (i) => 34 + rh * (i + 0.5); c.style.height = `${34 + rh * n}px`;
    if (one) { L.forEach((r, i) => { o += `${k >= 0 ? `<button class="hit${cls(i)}" style="top:${y(i)}px" data-pk="${i}" aria-pressed="${i === k}" aria-label="${lab(r)}"></button>` : ''}<div class="it l" style="top:${y(i) - 10}px;left:0"><span class="nm1">${esc(r.n)}</span></div><div class="it l" style="top:${y(i) - 10}px;right:0"><span class="wt1">${n1(val(r))}<i>%</i></span></div><div class="st h" style="top:${y(i) + 14}px;left:0;width:${val(r) / MX * W}px"></div>`; }); o += `<div class="up1" style="top:4px">${cap0}</div>`; }
    else { const s = (W / 2 - 92) / MX; o += `<div class="mid v" style="left:${W / 2 - 1}px"></div><div class="up1" style="top:0">◀ 적게 담음</div><div class="up1" style="top:0;left:auto;right:0">많이 담음 ▶</div><div class="up1 c" style="top:0">추천</div>`;
      L.forEach((r, i) => { const h = Math.abs(d[i]) * s, less = d[i] <= 0.05; o += `<button class="hit${cls(i)}" style="top:${y(i)}px" data-pk="${i}" aria-pressed="${i === k}" aria-label="${lab(r)}"></button><div class="it l" style="top:${y(i)}px;${less ? `left:${W / 2 + 14}px` : `right:${W / 2 + 14}px;text-align:right`}">${name(r)}</div>${Math.abs(d[i]) > 0.05 ? `<div class="st h" style="top:${y(i)}px;width:${h}px;${less ? `right:${W / 2}px` : `left:${W / 2}px`}"></div>` : ''}<div class="it l nw2" style="top:${y(i)}px;${less ? `right:${W / 2 + h + 9}px;text-align:right` : `left:${W / 2 + h + 9}px`}">지금<b>${n1(r.now)}%</b></div>`; }); }
  }
  c.innerHTML = o; c.sz = `${c.clientWidth},${c.clientHeight}`;
}
/* ---- 이유 */
const AG = { '답이 됨': 2, '절반만 답이 됨': 1, '답이 약함': 0 };
const pairs = (L) => `<section class="ob"><header><small>이런 반대가 있습니다</small><small>이렇게 답합니다</small></header>${arr(L).map((x) => `<div><p><b>${esc(x.q)}</b></p><p>${esc(x.a)}</p><em class="rt g${AG[x.ok] ?? 1}n">${esc(x.ok)}</em></div>`).join('') || '<div><p>적어 둔 반대가 없습니다.</p><p></p><em></em></div>'}</section>`;
function rlist() {
  const id = U.ra, row = (r) => { const w = whyOf(id, r.t); return `<button data-rs="${esc(r.t)}" aria-pressed="${U.rs === r.t}"><b>${esc(bare(r.name))}</b><small>추천 ${n1(r.w)}%</small>${RD(w)}</button>`; };
  return `<nav class="list rl2" aria-label="이유 고르기"><button class="bk" data-ra="${esc(id)}"><b>‹ ${esc(nmId(id))} 추천</b></button>${recRows(id).length ? `<button data-rs="all" aria-pressed="${U.rs === 'all'}"><b>함께 보기</b><small>합쳐서 보면</small></button>${recRows(id).map(row).join('')}` : ''}<button data-sp="0" aria-pressed="${U.rs === 'split'}"><b>갈린 의견과 시장</b><small>의견이 갈린 곳 ${splits().length}건</small></button></nav>`;
}
const BIG = /(?:약 )?\d[\d,]*(?:\.\d+)?(?:~\d[\d,.]*)?\s?(?:%포인트|%|배|조|억|만|건|명|곳|대|달러|원)/;
const cell = (q, g, t, wide) => { const L = lines(t), b = (L[0] || '').match(BIG); return `<section class="${wide ? 'w2' : ''}"><h3>${q}${RT(g)}</h3>${b ? `<p class="fig">${esc(b[0])}</p>` : ''}<h2>${esc(drop(L[0]))}</h2><p>${esc(L.slice(1).join(' '))}</p></section>`; };
function reason() {
  const id = U.ra, t = U.rs, rec = AP(id)?.rec, r = recRows(id).find((x) => x.t === t), w = whyOf(id, t), o = ord(aOf(id));
  if (stopped(id)) return `<div class="ah rb0"><div><p>${esc(nmId(id))}</p><h1>${AGAIN}</h1></div></div><div class="fit"><p><b>지금 상태</b>${esc(o.r.line)}</p><p>이유와 반대 의견은 추천이 다시 정해지면 여기에 나옵니다.</p></div>`;
  if (t === 'all') return together(id, rec, o);
  if (!r || !w) return `<div class="ah rb0"><div><h1>이유를 불러오지 못했습니다</h1></div></div>`;
  const [e, p] = nowPair(w), g = w.grade || {}, n = GK.filter((k) => g[k] === '강함').length, W = arr(AP(id)?.watch).filter((x) => x.t === t && x.date);
  return `<div class="ah rb0"><div><p>${esc(nmId(id))} · ${esc(r.name)} 추천 ${n1(r.w)}%${isDay(rec.date) ? ` · ${md(rec.date)} 판단` : ''}${rec.conf ? `, 확신 ${esc(rec.conf)}%` : ''}</p><h1>${esc(firstLine(w.change))}</h1></div><div class="tot">${RD(w)}<p>넷 가운데 ${n ? `<b>${n}가지</b>가 강합니다` : '강한 것이 없습니다'}</p></div></div>
  <div class="fit"><p><b>${esc(nmId(id))}에 맞는 이유</b>${esc(r.fit || rec.fit?.line || '')}</p>${o.r.ok ? '' : `<p><b>지금 상태</b>${esc(o.r.line)}</p>`}</div>
  <div class="ch4">${cell(GQ[0], g.변화, w.change)}${cell(GQ[1], g.해자, w.moat)}${p ? cell(GQ[2], g.실적, e) + cell(GQ[3], g.주가, p) : cell(`${GQ[2]}, ${GQ[3]}`, g.실적, e, 1)}</div>
  <div class="ag">${pairs(w.anti)}<section><small>왜 ${n1(r.w)}%인가</small><p>${esc(w.size || '')}</p>${r.hit ? `<p>${esc(r.hit)}</p>` : ''}</section><section><small>틀렸다고 볼 신호</small><p>${esc(w.sell || '')}</p>${W.length ? `<p class="nx">다음 확인 <b>${md(W[0].date)} ${W[0].kind === '실적' ? '실적 발표' : esc(W[0].what)}</b></p>` : ''}</section></div>`;
}
function together(id, rec, o) {
  const R = recRows(id), M0 = Math.max(...R.map((r) => r.w), 1);
  return `<div class="ah rb0"><div><p>${esc(nmId(id))} · ${R.length}종목${isDay(rec.date) ? ` · ${md(rec.date)} 판단` : ''}${rec.conf ? `, 확신 ${esc(rec.conf)}%` : ''}</p><h1>${esc(drop(rec.headline) || '추천 종목을 함께 봅니다')}</h1></div></div>
  <div class="fit"><p><b>목적에 맞는지</b>${esc(rec.fit?.line || '')}</p>${o.r.ok ? '' : `<p><b>지금 상태</b>${esc(o.r.line)}</p>`}</div>
  <div class="al5"><section><h3>추천 비중과 네 가지 이유의 세기</h3>${R.map((r) => { const w = whyOf(id, r.t); return `<button data-rs="${esc(r.t)}"><span><b>${esc(r.name)}</b><small>${esc(w ? firstLine(w.change) : '')}</small></span><span class="tk0"><i style="left:0;width:${r.w / M0 * 100}%"></i></span><em><strong>${n1(r.w)}%</strong></em>${RD(w)}</button>`; }).join('')}<p class="sm">네모 넷은 차례로 ${GK.join(', ')}입니다. 까만 네모가 강함, 반만 찬 것이 보통, 빈 것이 약함입니다.</p></section></div><div class="ag a1">${pairs(rec.why?.all)}</div>`;
}
/* ---- 갈린 의견과 시장 */
const noSplit = () => (A().some((a) => stopped(a.id)) ? AGAIN : '갈린 의견이 없습니다');
function splits() {
  if (M.splits) return M.splits; const seen = new Map();
  for (const a of A()) for (const x of splitsFrom(AP(a.id)?.rec, BOOK.data?.judgments?.[a.id]?.latest, S0())) { const k = [x.who, x.on, x.say, x.ours].join('|'), y = seen.get(k); if (y) { if (!y.names.includes(nm(a))) y.names.push(nm(a)); } else seen.set(k, { ...x, id: a.id, names: [nm(a)] }); }
  return (M.splits = [...seen.values()]);
}
function splitView() {
  const L = splits(), x = L[Math.min(U.split, L.length - 1)], s = C.stance, d = dirOf(), T = ['수비', '중립', '공격'], w = s?.why || {}, cut = (t) => esc(lines(t)[0] || '');
  return `<section class="reg"><div><p>시장 판단${s?.day ? ` · ${md(s.day)} 종가까지` : ''}</p><h1>${d ? `${esc(d.d)}입니다. ${esc(s.phase || '')}` : '시장 판단을 읽지 못했습니다'}</h1></div>${d ? `<div class="scale"><div>${T.map((t) => `<span class="${d.d.includes(t) ? 'on' : ''}">${t}</span>`).join('')}</div><p>${d.ok ? `${md(d.u)}까지 봅니다` : '기한이 지나 새 판단을 기다립니다'}</p></div><ul>${[['기업 이익', w.fund], ['투자 심리', w.senti], ['금리와 경기', w.macro]].map(([k, t]) => (t ? `<li><b>${k}</b>${cut(t)}</li>` : '')).join('')}</ul>` : ''}</section>
  <div class="two wy"><section class="sl"><h2>의견이 갈린 곳</h2>${L.map((y, i) => `<button data-split="${i}" aria-pressed="${y === x}"><span><b>${esc(y.on)}</b><small>${esc(y.names.join(', '))} · ${esc(y.who)}</small></span></button>`).join('') || `<p>${noSplit()}.</p>`}<details class="mw nots"><summary>하지 않을 일 ${arr(S0().not).length}가지</summary>${nots()}</details></section>
  <section class="sd">${x ? `<p>${esc(x.names.join(', '))} · ${esc(x.on)}</p><div class="sides"><div class="y"><small>이렇게 정했습니다</small><h2>${esc(x.ours)}</h2></div><div class="n"><small>${esc(x.who)}의 의견</small><h2>${esc(x.say)}</h2>${x.blind ? '<p>계좌를 모르고 종목만 본 의견입니다.</p>' : ''}</div></div><h3>반대한 근거</h3><p>${esc(x.why)}</p><h3>채택하지 않은 이유</h3><p>${esc(x.not_taken)}</p>${s?.why?.all ? `<details class="mw"><summary>시장을 이렇게 본 이유</summary><p>${esc(s.why.all)}</p></details>` : ''}${arr(s?.invalid_if).length ? `<details class="mw"><summary>시장 판단을 바꾸는 신호 ${arr(s.invalid_if).length}가지</summary>${arr(s.invalid_if).map((y) => `<p>${esc(y.text || y)}</p>`).join('')}</details>` : ''}` : ''}<div class="nots m"><h2 class="nn">하지 않을 일</h2>${nots()}</div>${x || !A().some((a) => stopped(a.id)) ? `<button class="lk" data-full="${esc(x?.id || 'all')}">판단 전문 보기 ›</button>` : ''}</section></div>`;
}
const nots = () => arr(S0().not).map(([a, b]) => `<p class="nt"><b>${esc(a)}</b><small>${esc(b || '')}</small></p>`).join('');
const whyView = () => `<div class="ac">${U.rs ? rlist() : ralist()}<div class="body">${U.rs === 'split' ? splitView() : U.rs ? reason() : recommend()}</div></div>`;

/* ------------------------------------------------------------------ 성적 */
const PF = (id) => AP(id)?.perf || null;
const ready = (p) => !!p && p.state !== '시작 전' && arr(p.days).length > 1 && arr(p.rec).length > 1;
/** 판정 글. 앞섬과 나음은 엔진이 정한 ahead만 쓰고, 화면에서 견주어 만들지 않는다 */
export function perfSay(p) {
  if (!ready(p)) return p?.start ? { h: `${md(p.start)} 종가부터 추천과 비교합니다`, t: '지난 수익률을 끌어와 추천 성적으로 세지 않습니다.' } : { h: '첫 추천이 나오면 비교하기 시작합니다', t: '지난 수익률을 끌어와 추천 성적으로 세지 않습니다.' };
  const mine = arr(p.mine).length > 1, d = mine ? last(p.rec) - last(p.mine) : null, pt = d == null ? '' : `${Math.abs(d).toFixed(1)}%포인트`, L = p.ready?.long ? `${+p.ready.long.slice(0, 4)}년 ${md(p.ready.long)}` : '1년 뒤', note = p.note || '';
  if (!mine) return { h: '내 계좌의 수익률을 아직 계산하지 못했습니다', t: p.mine_why || p.ahead_why || '' };
  if (p.ahead === '추천이 나음') return { h: `추천을 따랐으면 ${pt} 더 벌었습니다`, t: `우연으로 보기 어려운 차이입니다. ${note}` };
  if (p.ahead === '내가 나음') return { h: `내 선택이 추천보다 ${pt} 더 벌었습니다`, t: `우연으로 보기 어려운 차이입니다. ${note}` };
  if (p.ahead === '추천이 앞섬' || p.ahead === '내가 앞섬') return { h: `지금은 ${p.ahead === '추천이 앞섬' ? '추천' : '내 선택'}이 ${pt} 앞섭니다`, t: p.n >= p.long ? '우연으로 보기 어려운 차이입니다. 다만 중간에 더 크게 내린 적이 있어 나았다고 하지는 않습니다.' : `우연으로 보기 어려운 차이입니다. 누가 나은지는 ${L}부터 말씀드립니다.` };
  if (p.ahead === '비슷함') return { h: '추천과 내 선택이 비슷합니다', t: `${pt} 차이는 우연히도 벌어질 수 있는 폭입니다.${p.n >= p.long ? '' : ` 누가 나은지는 ${L}부터 말씀드립니다.`}` };
  if (p.state === '같이 가는 중') return { h: '추천대로 담아 차이가 거의 없습니다', t: p.ahead_why || '' };
  return { h: `아직 모릅니다. ${p.n}거래일 기록입니다`, t: `${p.ahead_why || ''}${p.n < p.need && p.ready?.short ? ` ${md(p.ready.short)}부터 누가 앞서는지 봅니다.` : ''}` };
}
const pseg = () => `<div class="seg" role="group" aria-label="무엇과 비교할까"><button aria-pressed="true">추천과 내 계좌</button><button data-go="port" aria-pressed="false">모델 포트 넷</button></div>`;
const plist = () => listNav([`<button data-pa="all" aria-pressed="${U.pa === 'all'}"><b>모두</b><small>한눈에 보기</small></button>`, ...A().map((a) => { const p = PF(a.id); return `<button data-pa="${esc(a.id)}" aria-pressed="${U.pa === a.id}"><b>${esc(nm(a))}</b><small>${esc(!ready(p) ? (p?.start ? `${dd(p.start)}부터 잽니다` : '첫 추천 전') : /앞섬|나음|비슷함/.test(p.ahead) ? p.ahead : p.state)}</small></button>`; })]);
function lineChart(w, h, p) {
  const L = [[p.rec, 'p', '추천대로'], [p.mine, 'm', '내 계좌'], [p.spy, 's', 'S&P500']].filter((l) => arr(l[0]).length > 1).map(([v, c, n]) => [v.map((y) => y - 100), c, n]), n = p.days.length - 1, all = L.flatMap((l) => l[0]), hi = Math.max(...all) + 0.6, lo = Math.min(...all) - 0.6, R = w < 500 ? 144 : 140;
  const X = (i) => 50 + i * (w - 50 - R) / n, Y = (v) => 12 + (hi - v) / (hi - lo) * (h - 46), ends = L.map(([v, c, k]) => ({ y: Y(last(v)), c, n: k, v: last(v) })).sort((a, b) => a.y - b.y); ends.forEach((e, i) => { if (i && e.y - ends[i - 1].y < 22) e.y = ends[i - 1].y + 22; });
  const st = [0.5, 1, 2, 5, 10, 20, 50].find((s) => (hi - lo) / s <= 7) || 100, g = []; for (let v = Math.ceil(lo / st) * st; v < hi; v += st) g.push(+v.toFixed(2));
  const k = Math.max(1, Math.round(n / (w < 500 ? 3 : 5))), tx = p.days.map((d, i) => (i % k === 0 && n - i > k / 2 && (!i || X(i) - X(0) > 76) ? `<text x="${X(i)}" y="${h - 8}" text-anchor="${i ? 'middle' : 'start'}">${n > 200 && i ? `${+d.slice(5, 7)}월` : `${+d.slice(5, 7)}월 ${+d.slice(8)}일`}</text>` : '')).join('');
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${L.map(([v, , t]) => `${t} ${sg(last(v))}%`).join(', ')}">${g.map((v) => `<line x1="50" x2="${X(n)}" y1="${Y(v)}" y2="${Y(v)}" class="${v ? 'g' : 'z'}"/><text x="42" y="${Y(v) + 5}" text-anchor="end">${v < 0 ? '−' : ''}${Math.abs(v)}%</text>`).join('')}${tx}${L.map(([v, c]) => `<polyline class="l ${c}" points="${v.map((y, i) => `${X(i).toFixed(1)},${Y(y).toFixed(1)}`).join(' ')}"/><circle class="${c}" r="4" cx="${X(n)}" cy="${Y(last(v))}"/>`).join('')}${ends.map((e) => `<text class="e ${e.c}" x="${X(n) + 10}" y="${e.y + 5}">${e.n} ${sg(e.v)}%</text>`).join('')}</svg>`;
}
const fuzz = (id, a, b) => `<defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1">${[[0, 0], [0.18, 0.34], [0.5, b], [0.82, 0.34], [1, 0]].map(([o, q]) => `<stop offset="${o}" stop-color="#8f969d" stop-opacity="${q}"/>`).join('')}</linearGradient></defs>`;
const hair = (j) => 0.8 + 0.2 * Math.abs(Math.sin(j * 12.9) * Math.cos(j * 4.7));
/* 추천에서 내 계좌를 뺀 차이. 번진 폭은 엔진이 준 band를 날수의 제곱근으로 펼친 것, 선은 band와 같은 단위(로그 %) */
function gapChart(w, h, p) {
  const d = p.rec.map((y, i) => 100 * Math.log((y / p.rec[0]) / (p.mine[i] / p.mine[0]))), n = d.length - 1, b = p.band?.mine, z = n < p.need ? p.need : Math.max(p.long, n), at = (i) => (b == null ? 0 : b * Math.sqrt(i / Math.max(1, n))), top = Math.max(at(z), ...d.map(Math.abs), 0.5) * 1.12, R = 124, X = (i) => 14 + i * (w - 14 - R) / z, Y = (v) => h / 2 - v / top * (h / 2 - 6); let fz = '';
  if (b != null) for (let q = X(0), j = 0; q < X(z); q += 3, j++) { const e = at((q - X(0)) / (X(z) - X(0)) * z) * hair(j); if (e) fz += `<rect x="${q.toFixed(1)}" y="${Y(e).toFixed(1)}" width="3.2" height="${(Y(-e) - Y(e)).toFixed(1)}" fill="url(#fz)"/>`; }
  const edge = (k) => [...Array(32).keys()].map((i) => `${X(i * z / 31).toFixed(1)},${Y(k * at(i * z / 31)).toFixed(1)}`).join(' '), ex = X(n);
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="추천에서 내 계좌를 뺀 차이">${fuzz('fz', 0, 0.8)}${fz}${b == null ? '' : `<polyline class="eg" points="${edge(1)}"/><polyline class="eg" points="${edge(-1)}"/>`}<line x1="14" x2="${X(z)}" y1="${Y(0)}" y2="${Y(0)}" class="z"/><polyline class="l d" points="${d.map((y, i) => `${X(i).toFixed(1)},${Y(y).toFixed(1)}`).join(' ')}"/><circle class="d" r="4.5" cx="${ex}" cy="${Y(last(d))}"/>${ex > X(z) * 0.72 ? '' : `<text x="${ex + 11}" y="${Math.min(h - 8, Math.max(16, Y(last(d)) + (last(d) >= 0 ? -8 : 18)))}" class="e d">${n}일째</text>`}<text x="${X(z) + 12}" y="18">추천이 앞섬 ↑</text><text x="${X(z) + 12}" y="${h / 2 + 5}" class="e">${n < p.need ? '석 달 뒤 확인' : n < p.long ? '1년 뒤 판정' : '지금'}</text><text x="${X(z) + 12}" y="${h - 8}">내가 앞섬 ↓</text></svg>`;
}
const emptyChart = (start) => { const m = innerWidth <= 760, [w, h, L, R] = m ? [360, 190, 34, 236] : [1120, 300, 120, 850], y = h / 2, k = h * 0.4; let o = ''; for (let q = L, j = 0; q < R; q += 3, j++) { const e = k * Math.sqrt((q - L) / (R - L)) * hair(j); o += `<rect x="${q}" y="${y - e}" width="3.2" height="${2 * e}" fill="url(#fy)"/>`; }
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="함께 출발해 1년 뒤에 판정">${fuzz('fy', 0, 0.7)}${o}<line x1="${L}" x2="${R}" y1="${y}" y2="${y}" class="z"/><circle cx="${L}" cy="${y}" r="${m ? 6 : 9}" class="m"/><text x="${m ? 4 : L}" y="${y + (m ? 28 : 40)}" text-anchor="${m ? 'start' : 'middle'}" class="e">${start ? dd(start) : '사는 날'}</text><text x="${m ? 4 : L}" y="${y + (m ? 47 : 64)}" text-anchor="${m ? 'start' : 'middle'}">함께 출발</text><text x="${R + 14}" y="${m ? 28 : 46}">추천이 나았음</text><text x="${R + 14}" y="${y + 5}" class="e">1년 뒤 판정</text><text x="${R + 14}" y="${h - (m ? 18 : 34)}">내 선택이 나았음</text></svg>`; };
const gp = (n, v, MX, at) => `<${at ? `button data-pa="${esc(at)}"` : 'div'} class="gp"><span>${esc(n)}</span><div><i class="${v < 0 ? 'l m1' : 'r p1'}" style="width:${Math.abs(v) / MX * 48}%"></i></div><b>${sg(v)}</b></${at ? 'button' : 'div'}>`;
const wrapP = (k, s, b) => `<div class="ac">${plist()}<div class="body"><section class="ph pq"><div><p>${esc(k)}</p><h1>${esc(s.h)}</h1><p>${esc(s.t)}</p></div>${pseg()}</section>${b}</div></div>`;
const notYet = (p) => `<div class="yc">${emptyChart(p?.start)}</div><div class="yet">${[['추천대로', p?.how || '추천을 정한 날의 종가에 산 것으로 셉니다. 그날 3% 넘게 오른 종목은 다음 거래일로 미룹니다.', 'p'], ['내 계좌', '실제로 산 종목과 남은 현금을 그대로 잽니다. 추천과 다르게 사셔도 됩니다.', 'm'], ['S&P500', p?.spy_is || '같은 날 같은 돈으로 지수만 샀을 때입니다.', 's']].map(([n, t, c]) => `<div class="${c}"><i></i><h2>${n}</h2><p>${esc(t)}</p></div>`).join('')}</div><p class="rule">${p?.cut ? `${esc(p.cut)} ` : ''}시작한 뒤에는 시작일도, 지난 추천도 고치지 않습니다. 석 달이 지나면 누가 앞서는지, 1년이 차면 누가 나은지 말씀드립니다.</p>`;
function perfView() {
  const id = U.pa, a = aOf(id), g = gateOf(PA(), NOW());
  if (!a) {
    const L = A().map((x) => [x, PF(x.id)]).filter(([, p]) => ready(p) && arr(p.mine).length > 1), st = A().map((x) => PF(x.id)).filter((p) => p?.start && !ready(p)).sort((x, y) => (x.start < y.start ? -1 : 1))[0];
    if (!L.length) return wrapP(`${A().length}개 계좌 모두`, g.k === 'prep' ? { h: g.line.replace(/\.$/, ''), t: '' } : perfSay(st), notYet(st));
    const D = L.map(([x, p]) => [x, last(p.rec) - last(p.mine), p]), MX = Math.max(...D.map((x) => Math.abs(x[1])), 0.1), k = (r) => D.filter((x) => r.test(x[2].ahead || '')).length, rec = k(/^추천이/), me = k(/^내가/);
    return wrapP(`${A().length}개 계좌 가운데 ${L.length}개를 재고 있습니다`, { h: rec || me ? `추천이 앞선 계좌 ${rec}개, 내가 앞선 계좌 ${me}개입니다` : '누가 앞서는지 가린 계좌가 아직 없습니다', t: '계좌마다 시작한 날과 돈의 크기가 달라 하나로 합쳐 판정하지 않습니다. 누르면 자세히 봅니다.' }, `<div class="two pf"><section><h2>추천에서 내 계좌를 뺀 차이, %포인트</h2><p class="lr"><span>내가 앞섬</span><span>추천이 앞섬</span></p>${D.map(([x, v]) => gp(nm(x), v, MX, x.id)).join('')}</section><section class="side"><h2>계좌마다 지금 말할 수 있는 것</h2>${D.map(([x, , p]) => `<div class="cg"><h3>${esc(nm(x))}</h3><p class="wy1">${esc(perfSay(p).h)}. ${esc(p.n)}거래일</p></div>`).join('')}</section></div>`);
  }
  const p = PF(id), s = perfSay(p); if (!ready(p)) return wrapP(nm(a), s, notYet(p));
  const B = [['추천대로', p.rec, 'p', p.won100?.rec, p.dd?.rec], ['내 계좌', p.mine, 'm', p.won100?.mine, p.dd?.mine], ['S&P500', p.spy, 's', p.won100?.spy, p.dd?.spy]].filter((b) => arr(b[1]).length > 1), won = B.map((b) => (b[3] ?? last(b[1]) * 1e4) - 1e6), MX = Math.max(...won.map(Math.abs), 1), G = arr(p.by).filter((x) => Math.abs(x.diff) >= 0.05).slice(0, 8), GM = Math.max(...G.map((x) => Math.abs(x.diff)), 0.05), mine = arr(p.mine).length > 1, d = mine ? last(p.rec) - last(p.mine) : 0;
  const keep = arr(p.keep), sideOf = { 없음: '담지 않음' }, ap = arr(p.apart).slice(0, 5), md0 = Object.entries(p.model || {}).slice(0, 8);
  return wrapP(`${nm(a)} · ${md(p.days[0])}부터 ${p.n}거래일`, s, `<div class="two pf"><section><div id="ch"></div>${p.cut ? `<p class="cal"><b>${esc(p.cut)}</b></p>` : ''}${mine ? `<h3 class="gh">추천에서 내 계좌를 뺀 차이</h3><div id="dc"></div><p class="cal">${p.band?.mine == null ? '우연히 벌어질 수 있는 폭은 스무 거래일이 지나면 그립니다.' : '번진 폭은 하루 차이가 흔들린 크기에 날수의 제곱근을 곱해 넓힌 값이고, 가장 좁아도 3%입니다. 선이 번진 곳 밖으로 나가야 우연으로 보지 않습니다.'} ${esc(p.flows || '')}</p>` : ''}</section>
  <section class="side"><h2>100만 원을 넣었다면 ${won.every((x) => x >= 0) ? '번 돈' : '남은 손익'}</h2><div class="mil">${B.map(([k, , c], i) => `<p class="${c}"><span>${k}</span><i ${won[i] < 0 ? 'class="neg"' : ''} style="width:${Math.max(1, Math.abs(won[i]) / MX * 100)}%"></i><b>${won[i] < 0 ? '−' : ''}${N(Math.round(Math.abs(won[i]) / 100) * 100)}원</b></p>`).join('')}</div><p class="dd"><span>가장 크게 내렸을 때</span>${B.map((b) => (b[4] == null ? '' : `<b class="${b[2]}">${b[0].replace('추천대로', '추천')} ${sg(b[4])}%</b>`)).join('')}</p>${keep.length > 1 ? `<p class="sm">첫 추천 전에 담은 것을 그대로 두었다면 ${sg(last(keep) - 100)}%입니다.</p>` : ''}
  ${G.length ? `<h2>차이를 만든 종목</h2><p class="lr"><span>내가 앞섬</span><span>추천이 앞섬</span></p>${G.map((x) => gp(bare(x.name), x.diff, GM)).join('')}<p class="su"><span>모두 더하면, %포인트</span><b>${sg(d)}</b></p>` : `<h2>차이를 만든 종목</h2><p>아직 종목별 차이가 없습니다.</p>`}
  ${ap.length ? `<details class="mw"><summary>추천과 다르게 담은 때</summary>${ap.map((x) => `<p class="ap1"><b>${esc(bare(x.name))}</b> ${md(x.from)}${x.to ? `~${md(x.to)}` : '부터'} 추천보다 ${esc(sideOf[x.side] || x.side)}${x.avg == null ? '' : ` 평균 ${n1(Math.abs(x.avg))}%포인트`}</p>`).join('')}</details>` : ''}${md0.length ? `<details class="mw"><summary>추천대로 샀다면 지금 비중</summary><p>${md0.map(([t, w]) => `${esc(t === CASH ? t : tname(id, t))} ${n1(w)}%`).join(', ')}</p></details>` : ''}<details class="mw"><summary>세는 방법</summary><p>${esc([p.fx, p.div, p.cost].filter(Boolean).join(' '))}</p></details></section></div>`);
}

/* ------------------------------------------------------------------ 그리기와 누르기 */
const VIEW = { today: todayView, acc: accView, why: whyView, perf: perfView };
const quiet = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const morph = (f) => (document.startViewTransition && !quiet() ? document.startViewTransition(f) : f());
const el = (s) => box.querySelector(s);
function grow() { const p = el('#pick'), h = el('#rcv .hit.on'); if (!p || !h || quiet()) return; const a = h.getBoundingClientRect(), b = p.getBoundingClientRect(), x = `${a.left + a.width / 2 - b.left}px 0`; p.animate([{ transformOrigin: x, transform: `translateY(-40px) scale(${Math.max(0.2, a.width / b.width)},.5)`, opacity: 0 }, { transformOrigin: x, transform: 'none', opacity: 1 }], { duration: 350, easing: 'cubic-bezier(.2,.8,.2,1)' }); }
function size() { if (!box?.isConnected) return; const r = el('#rcv'); if (r) recChart(r); const c = el('#ch'), p = PF(U.pa); if (c && p) { c.innerHTML = ''; c.innerHTML = lineChart(c.clientWidth, Math.max(240, c.clientHeight), p); const g = el('#dc'); if (g) { g.innerHTML = ''; g.innerHTML = gapChart(g.clientWidth, g.clientHeight || 120, p); } } }
function paint(top) {
  if (!box?.isConnected) return; M = {};
  const y = box.scrollTop, wy = scrollY, foc = document.activeElement; if (box.contains(foc) && /INPUT/.test(foc.tagName) && !top) { size(); return; } /* 적는 중에는 다시 그리지 않는다 */
  box.className = U.tab; box.classList.toggle('buying', A().some((a) => buyingNow(ord(a), NOW())));
  box.innerHTML = `${VIEW[U.tab]().replace(/%(?=[가-힣])/g, '%\u2060')}<aside id="drawer" ${U.drawer ? '' : 'hidden'}>${U.drawer ? goalBox(U.drawer) : ''}</aside>`;
  U.sig = gateSig(); size(); if (top) { box.scrollTop = 0; scrollTo(0, 0); } else { box.scrollTop = y; scrollTo(0, wy); }
  if (U.tab !== 'today') box.querySelector('.list [aria-pressed=true]')?.scrollIntoView({ block: 'nearest', inline: 'center' });
}
/** app.js가 부른다. fresh면 맨 위로 */
export function renderPb(main, tab, ctx, fresh = false) {
  C = ctx; U.tab = tab; if (!aOf(U.ra)) U.ra = aOf(U.acc)?.id || A()[0]?.id || null; if (U.acc !== 'all' && !aOf(U.acc)) U.acc = 'all'; if (U.pa !== 'all' && !aOf(U.pa)) U.pa = 'all';
  if (!box || !main.contains(box)) { main.innerHTML = '<div id="pb"></div>'; box = main.firstChild; box.addEventListener('click', onClick); box.addEventListener('change', onChange); fresh = true; }
  if (!A().length) { box.className = 'today'; box.innerHTML = '<div class="nod"><h1>아직 등록한 계좌가 없습니다</h1><p>증권사 앱의 보유 화면을 찍어 올리면 이 자리에 계좌가 나옵니다.</p><button class="more" data-go="upload">화면 사진 올리기</button></div>'; return; }
  paint(fresh);
}
if (typeof addEventListener === 'function' && typeof document !== 'undefined') { addEventListener('resize', size); setInterval(recheck, 3e4); document.fonts?.ready.then(size); }
/* 화면을 열어 둔 동안에도 30초마다 다시 따진다. 자료가 늦거나 장이 끝나면 적던 중이라도 바로 감춘다 */
const gateSig = () => JSON.stringify([kday(NOW()), sayToday(A(), BOOK.data, NOW()), A().map((a) => { const o = orderOf(a, BOOK.data, NOW()); return [o.r.k, o.r.line, o.show, o.open, buyingNow(o, NOW())]; })]);
export function recheck() { if (!C || !box?.isConnected || !A().length) return false; const s = gateSig(); if (s === U.sig) return false; document.activeElement?.blur?.(); paint(); return true; }
let busy = false;
async function send(body, say, after) { if (busy) return false; busy = true; try { await C.post(body); if (say) C.toast(say); after?.(); return true; } catch (e) { C.toast(`저장하지 못했습니다. ${e.message}`); return false; } finally { busy = false; document.activeElement?.blur?.(); paint(); } }
const fillBody = (id, ch) => { const o = ord(aOf(id)); return { op: 'fill', account: id, rec: o.r.rec.id, ...o.fill, ...ch, done: { ...o.fill.done, ...(ch.done || {}) } }; };
async function saveAnswers(id, scopeEl, all) {
  const L = [...scopeEl.querySelectorAll('[data-an]')]; let bad = 0; const out = [];
  for (const x of L) { const r = answerOf(x.dataset.an, x.value), l = x.closest('label'); l.querySelector('.er').textContent = r.bad || ''; l.classList.toggle('bad', !!r.bad); if (r.bad && !bad++) x.focus(); if (r.v && x.value.trim() === x.dataset.was) r.v = purposeOf(id).items.find((i) => i.k === x.dataset.an)?.v || r.v; /* 그대로 맞다고 하신 답은 적어 둔 글자 그대로 */ if (r.v && (all || x.value.trim() !== x.dataset.was || purposeOf(id).items.find((i) => i.k === x.dataset.an)?.asked === false)) out.push([x.dataset.an, r.v]); }
  if (bad) return; if (!out.length) { U.drawer = null; document.activeElement?.blur?.(); return paint(); }
  const withs = [...scopeEl.querySelectorAll('[data-with]')], pick = withs.length ? [id, ...withs.filter((x) => x.checked).map((x) => x.dataset.with)] : null, B = out.map(([k, v]) => ({ op: 'answer', k, v, text: `${purposeOf(id).items.find((i) => i.k === k)?.label || k}: ${v}`, accounts: pick || sharedBy(id, k) }));
  const halt = B.some((b) => b.accounts.some((x) => recRows(x).length && purposeOf(x).items.find((i) => i.k === b.k)?.v !== b.v));
  for (const b of B) if (!(await send(b))) return; U.drawer = null; C.toast(halt ? '저장했습니다. 추천을 다시 정할 때까지 매수 안내를 멈춥니다' : '저장했습니다. 다음 판단부터 반영합니다'); paint();
}
async function saveLeft(id) {
  const x = el(`[data-left="${CSS.escape(id)}"]`), v = x.value.replace(/[,\s]/g, ''), er = x.closest('.lft').querySelector('.er');
  if (!/^\d+(\.\d+)?$/.test(v)) { er.textContent = '숫자만 적어 주세요'; x.focus(); return; } er.textContent = ''; x.value = '';
  await send({ account: id, kind: 'delta', source: 'message', trades: [], cash: { [x.dataset.cur]: +v } }, '남은 현금을 저장했습니다. 다음 계산부터 반영합니다');
}
function onChange(e) { M = {}; const d = e.target.dataset; if (d.fill) { const n = Math.min(+d.max, +e.target.value.replace(/\D/g, '') || 0), id = U.acc; U.edit = -1; if (ord(aOf(id)).open) send(fillBody(id, { done: { [d.fill]: n } })); } }
function onClick(e) {
  const b = e.target.closest('button,[data-sel]'); if (!b || b.disabled) return; M = {}; const d = b.dataset, id = U.acc;
  if (d.close) { U.drawer = null; return paint(); }
  if (d.goal) { U.drawer = d.goal; document.activeElement?.blur?.(); paint(); el('#drawer .gi input')?.focus(); return; }
  if (d.save) return saveAnswers(d.save, b.parentElement, !!d.all);
  if (d.saveleft) return saveLeft(d.saveleft);
  if (d.fl) return send(fillBody(id, { [d.fl]: !d.off }));
  if (d.edit) { U.edit = +d.edit; paint(); el('[data-fill]')?.focus(); return; }
  if (d.done) { const o = ord(aOf(id)); if (NOW() < o.from || !o.show) return; U.sel = Math.max(0, o.plan.rows.findIndex((r) => r.t === d.done)); return send(fillBody(id, { done: { [d.done]: (o.fill.done[d.done] || 0) >= +d.n ? 0 : +d.n } })); }
  if (d.full) return C.full(d.full);
  if (d.go) return C.go(d.go);
  if (e.target.closest('input,label')) return;
  U.drawer = null;
  if (d.sel) { U.sel = +d.sel; return paint(); }
  if (d.sd) { U.sd = +d.sd; return paint(); }
  if (d.part) { U.part = d.part; return paint(1); }
  if (d.split) { U.split = +d.split; paint(); if (innerWidth <= 760) el('.sd').scrollIntoView({ behavior: quiet() ? 'auto' : 'smooth' }); return; }
  if (d.pk) { const L = chartRows(AP(U.ra), C.nameK).L, i = +d.pk; if (pickOf(U.ra, L) === i && whyOf(U.ra, L[i].t) && L[i].rec > 0) { U.rs = L[i].t; return morph(() => paint(1)); } U.pk[U.ra] = i; paint(); return grow(); }
  const to = (tab) => (U.tab === tab ? paint(1) : C.go(tab, 1));
  if (d.acc) { U.acc = d.acc; U.part = 'do'; U.sel = 0; U.edit = -1; if (d.acc !== 'all') U.ra = U.pa = d.acc; return to('acc'); }
  if (d.pa) { U.pa = d.pa; if (d.pa !== 'all') U.ra = U.acc = d.pa; return to('perf'); }
  if (d.rs) { if (d.of) U.ra = d.of; U.rs = d.rs; return U.tab === 'why' ? morph(() => paint(1)) : to('why'); }
  if (d.sp) { U.split = +d.sp; U.rs = 'split'; return to('why'); }
  if (d.ra) { U.ra = U.acc = U.pa = d.ra; U.rs = null; return to('why'); }
}
