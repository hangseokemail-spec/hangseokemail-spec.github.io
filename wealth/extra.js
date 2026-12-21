/* 자산관리사 — 성적표 · 모델 포트 성과 · 실적·결정 달력 · 매수 전 1분 점검(주수 계산기·다음 납입 자리) · 위기 재현
   (석스님 12/11 10:54 일감 1~4·6). 숫자는 서버 장부 거울(BOOK.data.perf·cal — core/wealth/perf.py)만 읽고, 위기 재현은 Stock stressTest 그대로.
   보유·비중은 화면 안에서만 계산한다(어디에도 보내지 않음). 줄 중간 // 주석 금지(지침). */
import { BOOK } from './book.js?v=20261222e';
import { fmtPct, esc } from '../stock/js/ui/format.js';
import { stressTest } from '../stock/js/core/holdings.js';
import { loadPx } from '../stock/js/core/data.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const sgn = (x, d = 1) => (x == null || !isFinite(x) ? '–' : `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(x).toFixed(d)}%`);
const dcls = (x) => (x > 0 ? 'up' : x < 0 ? 'down' : '');
const P = () => BOOK.data?.perf || {};
const DIRK = { '공격 강화': 'atk', '방어 보강': 'def', 'MDD 낮추기': 'mdd', '편집장 포트': 'editor', 바벨: 'barbell', 공격: 'atk2', 방어: 'def2', 노후: 'ret', 올라운드: 'allround' };
const PNAME = { all: '나(모아보기)', SPY: 'S&P 500', QQQ: '나스닥100', picks: '추천 포트' };
/* 최신 판에 있는 방향의 모델 포트만(12/11 — 바벨처럼 빠진 방향의 blank-… 성적은 숨김) */
const liveK = () => { const j = BOOK.data?.judgments?.all?.latest; const ds = [...arr(j?.picks), ...arr(j?.model_ports)].map((x) => DIRK[x.direction || x.title]).filter(Boolean); return ds.length ? new Set(ds) : null; };
const keepBlank = (k) => { const L = liveK(); return !L || [...L].some((d) => k.endsWith(`-${d}`)); };
const pname = (k) => PNAME[k] || (k.startsWith('blank-') ? `백지 ${Object.keys(DIRK).find((d) => k.endsWith(`-${DIRK[d]}`)) || ''}` : k.startsWith('path-') ? `당신 길 ${Object.keys(DIRK).find((d) => k.endsWith(`-${DIRK[d]}`)) || ''}` : /^a\d+$/.test(k) ? '이 계좌' : k);

/* ------------------------------------------------------------------ 1. 성적표 */
export function perfStrip(sc) {
  const s = P().score;
  if (!s) return '<p class="cap perfline">성적표: 서버가 장 마감 뒤(07:50) 첫 기록을 쓰면 여기에 "이번 달 나 · S&P · 추천 포트"가 떠요.</p>';
  const mine = sc !== 'all' && s.periods?.[sc] ? s.periods[sc] : null;
  const line = mine ? `이번 달 이 계좌 ${sgn(mine['1m']?.pct)} · S&P ${sgn(s.month?.spy)} · ${esc(s.month?.model_label || '추천 포트')} ${sgn(s.month?.model)}` : esc(s.line || '');
  return `<button type="button" class="perfline" id="perfBtn" aria-expanded="false"><b>성적표</b> ${line} <span class="cap">›</span></button><div id="perfBox" hidden></div>`;
}
function curveSvg(curves) {
  const keys = ['all', 'SPY', 'picks'].filter((k) => arr(curves?.[k]).length);
  const blank = Object.keys(curves || {}).filter((k) => k.startsWith('blank-all-') && keepBlank(k));
  if (!keys.includes('picks') && blank.length) keys.push(blank[0]);
  const pts = keys.flatMap((k) => curves[k]);
  if (pts.length < 2) return '<p class="cap">선은 기록이 이틀 넘게 쌓이면 그려져요.</p>';
  const days = [...new Set(pts.map((p) => p[0]))].sort();
  const ys = pts.map((p) => p[1]).concat([0]);
  const lo = Math.min(...ys), hi = Math.max(...ys), W = 320, H = 120, pad = 6;
  const x = (d) => pad + (days.indexOf(d) / Math.max(1, days.length - 1)) * (W - pad * 2);
  const y = (v) => H - pad - ((v - lo) / Math.max(0.01, hi - lo)) * (H - pad * 2);
  const COL = ['#e6194b', '#1f5fe0', '#2e9e3e', '#111111'];   /* 12/16 비교 선 색 차이 크게 */
  return `<svg viewBox="0 0 ${W} ${H}" class="perfsvg" role="img" aria-label="시작 뒤 누적 수익률 선"><line x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}" stroke="var(--line)" stroke-dasharray="3 3"/>${keys.map((k, i) => `<polyline fill="none" stroke="${COL[i]}" stroke-width="2" points="${curves[k].map((p) => `${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(' ')}"/>`).join('')}</svg>
    <p class="cap">${keys.map((k, i) => `<span style="color:${COL[i]}">━</span> ${esc(pname(k))} ${sgn(curves[k].at(-1)[1])}`).join(' · ')}</p>`;
}
function perfFull(sc) {
  const s = P().score || {}, m = P().model || {};
  const scopes = [sc !== 'all' && s.periods?.[sc] ? sc : 'all', 'SPY', 'QQQ', 'picks', ...Object.keys(s.periods || {}).filter((k) => k.startsWith('blank-all-') && keepBlank(k))].filter((k, i, a) => s.periods?.[k] && a.indexOf(k) === i);
  const PK = [['1w', '1주'], ['1m', '1달'], ['3m', '3달'], ['ytd', '올해'], ['all', '시작 뒤']];
  const D = s.decisions || {};
  return `<section class="card"><h2>성적표 — 내가 시장을 이기나</h2><p class="cap">보유 기준 일간 수익률(전날 보유 × 오늘 가격 — 넣고 뺀 돈은 수익 아님)을 이어 붙인 시간가중 누적. 시작 ${esc(s.start || '–')} · 미국장 ${esc(s.asof_us || '–')}까지.</p>
    ${curveSvg(s.curves)}
    <div class="scroll"><table class="stack"><thead><tr><th>비교</th>${PK.map(([, n]) => `<th class="r">${n}</th>`).join('')}</tr></thead><tbody>${scopes.map((k) => `<tr><td data-l="비교"><b>${esc(pname(k))}</b></td>${PK.map(([p, n]) => { const v = s.periods[k]?.[p]; return `<td data-l="${n}" class="r num ${dcls(v?.pct)}">${sgn(v?.pct)}${v?.short ? '<span class="cap">*</span>' : ''}</td>`; }).join('')}</tr>`).join('')}</tbody></table></div>
    <p class="cap">* 기록이 그 기간보다 짧아 있는 만큼만. 모델 포트는 추천이 나온 뒤 처음 끝나는 미국장 종가에 샀다고 보고(수수료 0·배당 재투자) 서버가 매일 적어요.</p>
    <h3>결정 채점(트리거가 울린 뒤 계좌가 어떻게 바뀌었는지로 자동)</h3>${arr(D.recent).filter((r) => Object.keys(r.h || {}).length).length ? `<ul class="list">${D.recent.filter((r) => Object.keys(r.h || {}).length).map((r) => `<li>${esc(r.date || '')} ${r.did ? '했음' : r.other ? '다른 것을 함' : '그대로'} — 1주 ${sgn(r.h['5'])}${r.h['21'] != null ? ` · 1달 ${sgn(r.h['21'])}` : ''}</li>`).join('')}</ul>` : `<p class="sub">기록 ${D.n || 0}건 — 1주가 지나면 '했을 때 vs 안 했을 때' 차이가 떠요.</p>`}
    ${s.scoreboard_line ? `<p class="sub">${esc(s.scoreboard_line)}</p>` : ''}
    ${arr(m.pending).length ? `<h3>추천만, 아직 안 삼</h3><ul class="list">${m.pending.map((p) => `<li>${esc(p.ticker || p.port || '')} <span class="cap">${esc(p.state || '')}${p.conclusion ? ` · ${esc(p.conclusion)}` : ''}</span></li>`).join('')}</ul>` : ''}</section>`;
}
export function bindPerf(box, sc) {
  const b = $('#perfBtn', box), x = $('#perfBox', box);
  if (!b || !x) return;
  b.onclick = () => { const on = x.hidden; x.hidden = !on; b.setAttribute('aria-expanded', on); if (on && !x.innerHTML) x.innerHTML = perfFull(sc); };
}

/* ------------------------------------------------------------------ 2. 모델 포트 성과 줄 */
export function pickPerf(ticker) {
  const m = P().model;
  if (!m || !ticker) return '';
  const l = arr(m.lines).filter((x) => x.ticker === ticker).at(-1);
  if (l) return `<p class="cap perfpick">${esc(l.line)}${l.sold ? ' · 판 것으로 기록' : ''}</p>`;
  const p = arr(m.pending).find((x) => x.ticker === ticker);
  return p ? `<p class="cap perfpick">추천만, 아직 안 삼 — 트리거가 울리면 그날 종가로 모델 포트에 담아요</p>` : '';
}
export function portPerf(direction, scope = 'all') {
  const k = DIRK[direction];
  const pt = P().model?.ports?.[`blank-${scope}-${k}`] || P().model?.ports?.[`blank-all-${k}`];
  const v = pt?.periods?.all?.pct;
  return pt ? `${sgn(v)}<span class="cap"> ${esc(pt.start || '')}~</span>` : '–';
}

/* ------------------------------------------------------------------ 3. 실적·결정 달력 */
const KST_TODAY = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
const addD = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
const HOUR = { bmo: '장 전(한국 밤)', amc: '장 뒤(한국 다음 날 아침)', dmh: '장중' };
const KIND = { earn: '실적', macro: '큰 날', trigger: '다시 볼 날' };
const money = (v) => (v == null ? '–' : `${Math.round(v / 1e8).toLocaleString('ko-KR')}억 달러`);
function d1Card(e, nameOf) {
  const t = arr(e.triggers);
  return `<div class="d1"><b>내일 ${esc(nameOf(e.ticker))} 실적</b> <span class="cap">${esc(HOUR[e.hour] || '')}</span>
    <p class="sub">이 숫자 2개만: 매출 예상 <b class="num">${esc(money(e.est?.rev))}</b> · 주당순이익(EPS) 예상 <b class="num">${e.est?.eps ?? '–'}</b> — 위면 계획대로, 아래면 아래 할 일.</p>
    ${t.length ? `<ul class="list">${t.map((x) => `<li>${esc(x.cond || '')} → <b>${esc(x.action || '')}</b></li>`).join('')}</ul>` : '<p class="cap">걸어 둔 트리거 없음 — 숫자만 보고 판단 탭으로.</p>'}</div>`;
}
/* 12/18 석스님 행동 요령 협의체 — 위쪽 날짜 칩: 같은 회사는 한 칩(가장 이른 날 + '외 N일'), 짧은 이름, 지난 실적은 뺌 */
/* 앞머리 거래소 표시(KRX:)만 떼고 맨 앞 종목 — 'MU 실적(한국 07:00)'의 ':'에 속지 않게. 못 뽑으면 원래 글(한글 대상끼리 한 칩으로 합쳐지지 않게) */
export const tickOf = (k) => (String(k || '').match(/^\s*(?:[A-Za-z]{2,8}:\s*)?([A-Za-z0-9.^-]+)/) || [0, String(k || '')])[1];
export function shortName(k, nameOf) {
  const t = tickOf(k), n = String(nameOf(t) || t).replace(/(,\s*|\s+)(Inc\.?|Corp(oration)?\.?|Co\.?|Ltd\.?|plc|N\.V\.|Holdings?|Incorporated)\s*$/i, '').trim();
  return /^[A-Za-z]/.test(n) && n.length > 10 && /^[A-Z.]{1,6}$/.test(t) ? t : n;
}
/* 미국 날짜 실적이 한국 시각으로 지났나 — 장 전(bmo)은 그날 23:30, 장 뒤·모름은 다음 날 07:00 KST */
export const earnPast = (e, now = Date.now()) => e.kind === 'earn' && now > Date.parse(`${e.date}T${e.hour === 'bmo' ? '23:30' : '07:00'}:00+09:00`) + (e.hour === 'bmo' ? 0 : 864e5);
export function calNear(events, t0, t14) {
  const out = [], at = {}, days = {};   // days = 회사마다 서로 다른 날짜(같은 날 여러 건은 하루로)
  for (const e of arr(events)) {
    if (e.date > t14 || (e.kind !== 'earn' && e.date < t0) || earnPast(e)) continue;
    const k = e.ticker ? `t:${tickOf(e.ticker)}` : `m:${e.title}`;
    if (k in at) { const o = out[at[k]]; if (e.kind === 'earn' && o.kind !== 'earn') Object.assign(o, { kind: 'earn', date: e.date, hour: e.hour }); days[k].add(e.date); o.more = days[k].size - 1; continue; }
    at[k] = out.length; days[k] = new Set([e.date]); out.push({ ...e, ticker: e.ticker ? tickOf(e.ticker) : e.ticker, more: 0 });
  }
  return out.sort((a, b) => a.date.localeCompare(b.date));
}
export function calStrip(sc, { nameOf }) {
  const c = BOOK.data?.cal;
  if (!c || !arr(c.events).length) return '<p class="cap">다가오는 일: 서버 달력(07:50)이 첫 장을 쓰면 실적·FOMC·CPI·다시 볼 날이 여기에 떠요.</p>';
  const t0 = KST_TODAY(), t14 = addD(t0, 14), tom = addD(t0, 1);
  const near = calNear(c.events, t0, t14);
  const d1 = c.events.filter((e) => e.kind === 'earn' && !earnPast(e) && (e.date === tom || (e.date === t0 && e.hour === 'amc')));
  const chip = (e) => `<span class="calchip ${e.kind}"><b class="num">${esc(e.date.slice(5).replace('-', '/'))}</b> ${esc(e.ticker ? shortName(e.ticker, nameOf) : '')} ${esc(e.kind === 'macro' ? e.title : KIND[e.kind])}${e.more ? ` <span class="cap">외 ${e.more}일</span>` : ''}</span>`;
  const byDay = {};
  for (const e of c.events) (byDay[e.date] ||= []).push(e);
  return `<section class="card calband"><div class="spread"><h2>다가오는 일 <span class="cap">14일</span></h2><button type="button" class="btn small" id="calBtn" aria-expanded="false">달력 보기</button></div>
    ${d1.map((e) => d1Card(e, nameOf)).join('')}
    <div class="calrow">${near.length ? near.map(chip).join('') : '<span class="cap">14일 안에 없음</span>'}</div>
    <div id="calBox" hidden><ul class="list">${Object.entries(byDay).map(([d, es]) => `<li><b class="num">${esc(d)}</b> ${es.map((e) => `${esc(e.ticker ? shortName(e.ticker, nameOf) : '')} ${esc(e.kind === 'earn' ? `실적 ${HOUR[e.hour] || ''}` : e.kind === 'macro' ? e.title : `다시 볼 날 — ${e.action || ''}`)}`).join(' · ')}</li>`).join('')}</ul><p class="cap">${esc(c.note || '')}</p></div></section>`;
}
export function bindCal(box) {
  const b = $('#calBtn', box), x = $('#calBox', box);
  if (b && x) b.onclick = () => { x.hidden = !x.hidden; b.setAttribute('aria-expanded', !x.hidden); b.textContent = x.hidden ? '달력 보기' : '접기'; };
}
export const earnSoon = (k, days = 7) => { const t0 = KST_TODAY(), t1 = addD(t0, days); return arr(BOOK.data?.cal?.events).find((e) => e.kind === 'earn' && e.ticker === k && e.date >= t0 && e.date <= t1) || null; };

/* ------------------------------------------------------------------ 4. 매수 전 1분 점검 + 주수 계산기 + 다음 납입 자리 */
export const chkBtn = (k) => (k ? `<button type="button" class="btn small" data-chk="${esc(k)}">사기 전 점검</button>` : '');
async function lastPx(k, rows) {
  const r = rows.find((x) => x.key === k && x.price);
  if (r) return { px: r.price, cur: r.cur };
  try { const p = await loadPx(k); return { px: p.close[p.close.length - 1], cur: /^\d{6}$/.test(k) ? 'KRW' : 'USD' }; } catch { return { px: null, cur: /^\d{6}$/.test(k) ? 'KRW' : 'USD' }; }
}
let POOL = null;
async function pool150() {
  if (POOL) return POOL;
  const g = async (u) => { try { const r = await fetch(u, { cache: 'no-cache' }); return r.ok ? r.json() : null; } catch { return null; } };
  const [a, b] = await Promise.all([g('/top100/data/top100.json'), g('/top100/data/ext150.json')]);
  const S = new Set([...arr(a?.rows), ...arr(b?.rows)].map((r) => r.t).filter(Boolean));
  if (S.size) POOL = S;
  return S;
}
/* ETF 속까지: 거울 etf_look(장부 wealth/etf_look.json — ETF별 공개 구성 종목)와 이 화면의 보유 비중을 합친 기업별 실제 노출.
   rows = [{key,weight,isCash,name}] → { m:{기업키:{n,w}}, approx:어림 ETF가 섞였는지, rest:구성 종목 표 밖 몫, has:속을 본 ETF 수 } (자료 없으면 null) */
export function lookThrough(rows) {
  const L = BOOK.data?.etf_look?.etfs;
  if (!L || !Object.keys(L).length) return null;
  const m = {}; let approx = false, rest = 0, has = 0;
  const add = (k, n, w) => { (m[k] = m[k] || { n, w: 0 }).w += w; if (n && !m[k].n) m[k].n = n; };
  for (const r of rows) {
    if (r.isCash || !(r.weight > 0)) continue;
    const e = L[r.key];
    if (e && arr(e.rows).length) {
      has++; if (e.kind === '대용') approx = true;
      for (const x of e.rows) add(x.k, x.n, r.weight * x.w / 100);
      const cov = e.covered > 100 ? 100 : e.covered; rest += r.weight * Math.max(0, 100 - cov) / 100;
    } else add(r.key, r.name, r.weight);
  }
  return has ? { m, approx, rest, has } : null;
}
function checks(k, ctx, pool) {
  const held = ctx.rows.filter((r) => !r.isCash), has = held.find((r) => r.key === k);
  const n = held.length + (has ? 0 : 1);
  const look = lookThrough(held), deep = look && look.m[k] && look.m[k].w > 0 ? look.m[k] : null;
  const trg = arr(BOOK.data?.triggers).filter((t) => String(t.target || '').split(':').pop() === k && (!t.state || t.state === '대기'));
  const inZone = trg.some((t) => t.side === 'buy' && (t.measure?.dist_pct ?? t.distance) != null && (t.measure?.dist_pct ?? t.distance) <= 0);
  const e = earnSoon(k);
  const beta = ctx.judgment?.risk?.beta_now;
  const out = [
    ctx.scope === 'all' ? ['mid', `종목 수: 8종목 상한은 계좌마다 — 위 '개별 계좌'에서 넣을 계좌를 고르면 정확히 세요`] : [n <= 8 ? 'ok' : 'warn', `종목 수: 넣으면 ${n}종목${n > 8 ? ` — 8 넘음, 빼야 할 후보: ${held.slice().sort((a, b) => a.weight - b.weight).slice(0, 2).map((r) => ctx.nameOf(r.key)).join('·')}` : ' (8 안)'}`],
    [has || deep ? 'mid' : 'ok', (has ? `겹침: 이미 ${fmtPct(has.weight, 1)} 들고 있음` : '겹침: 개별로는 안 들고 있음') + (deep ? ` · ETF 속까지 합치면 ${fmtPct(deep.w, 1)}${look.approx ? '(일부는 지수 대용 어림)' : ''}` : look ? ' · ETF 속에는 없음' : '')],
    [beta == null ? 'mid' : beta > 1.25 ? 'warn' : 'ok', beta == null ? '베타: 판단 자료에 아직 없음' : `베타: 지금 포트 ${beta}${beta > 1.25 ? ' — 이미 공격적' : ''}`],
    [trg.length ? (inZone ? 'ok' : 'mid') : 'mid', trg.length ? (inZone ? '트리거: 사는 구간 안' : '트리거: 걸어 둔 구간 밖 — 기다리는 편') : '트리거: 걸어 둔 것 없음'],
    [e ? 'warn' : 'ok', e ? `실적: ${e.date} 발표(7일 안) — 숫자 본 뒤가 안전` : '실적: 7일 안에 없음'],
    !pool.size ? ['mid', '추천 풀: 목록을 못 읽음'] : [pool.has(k) ? 'ok' : 'mid', pool.has(k) ? '추천 풀: 150위 안' : '추천 풀: 150위 밖(또는 ETF) — 보고서 근거 약함'],
  ];
  const bad = out.filter((x) => x[0] === 'warn').length, mid = out.filter((x) => x[0] === 'mid').length;
  const verdict = bad ? ['warn', '빨강 — 지금은 멈춤'] : mid >= 3 ? ['mid', '노랑 — 절반만 한 번에(전부 또는 절반)'] : ['ok', '초록 — 계획대로'];
  return { out, verdict };
}
function calcHtml(k, pxInfo) {
  return `<h3>주수 계산기</h3><form class="calc" id="calcF"><div class="row"><label class="f">금액<input name="amt" inputmode="decimal" placeholder="예: 3000000" autocomplete="off"></label><label class="f">또는 비중 %<input name="w" inputmode="decimal" placeholder="예: 5" autocomplete="off"></label></div>
    <p class="sub" id="calcOut">지금 값 ${pxInfo.px == null ? '–' : `${pxInfo.cur === 'USD' ? '$' : ''}${(+pxInfo.px).toLocaleString('ko-KR', { maximumFractionDigits: 2 })}${pxInfo.cur === 'KRW' ? '원' : ''}`} — 금액이나 비중을 넣으면 몇 주인지.</p></form>`;
}
function calcRun(f, k, pxInfo, ctx) {
  const amt = +String(f.amt.value).replace(/[^\d.]/g, ''), w = +String(f.w.value).replace(/[^\d.]/g, '');
  const fx = ctx.fx || 1400, tot = ctx.total || 0;
  const krw = amt || (w && tot ? tot * w / 100 : 0);
  if (!krw || !pxInfo.px) return '금액(원)이나 비중 %를 넣어 주세요.';
  const unitKrw = pxInfo.cur === 'USD' ? pxInfo.px * fx : pxInfo.px;
  const q = Math.floor(krw / unitKrw), fee = q * unitKrw * (pxInfo.cur === 'USD' ? 0.0025 : 0.00015);
  const h = ctx.rows.find((r) => r.key === k && r.avg);
  const gain = h && pxInfo.px ? (pxInfo.px - h.avg) * Math.min(q, h.qty) * (pxInfo.cur === 'USD' ? fx : 1) : null;
  const tax = pxInfo.cur === 'USD' && gain != null ? Math.max(0, gain - 2.5e6) * 0.22 : null;
  return `<b class="num">${q.toLocaleString('ko-KR')}주</b> ≈ ${Math.round(q * unitKrw).toLocaleString('ko-KR')}원${pxInfo.cur === 'USD' ? ` (환율 ${Math.round(fx).toLocaleString('ko-KR')}원, 보는 날)` : ''} · 수수료 어림 ${Math.round(fee).toLocaleString('ko-KR')}원${tax != null ? `<br>팔 때(같은 주수): 차익 ${Math.round(gain).toLocaleString('ko-KR')}원 → 양도세 어림 ${Math.round(tax).toLocaleString('ko-KR')}원(250만 원 공제 뒤 22%, 한 해 다른 손익과 합산 전)` : ''}`;
}
function nextPay(ctx) {
  const paths = arr(ctx.judgment?.paths);
  if (!paths.length) return '<h3>다음 납입 자리</h3><p class="sub">판단의 \'당신 길\'(목표 비중)이 나오면 넣을 돈을 어디에 몇 주 넣을지 계산해요.</p>';
  return `<h3>다음 납입 자리</h3><form id="payF" class="row"><select name="p" aria-label="목표 길">${paths.map((p, i) => `<option value="${i}">${esc(p.direction || `길 ${i + 1}`)}</option>`).join('')}</select><input name="amt" inputmode="decimal" placeholder="넣을 돈(원)" aria-label="넣을 돈" style="flex:1"><button class="btn small gold" type="submit">계산</button></form><div id="payOut" class="sub"></div>`;
}
async function payRun(f, ctx) {
  const p = arr(ctx.judgment?.paths)[+f.p.value] || {}, W = p.weights_after || {}, add = +String(f.amt.value).replace(/[^\d.]/g, '');
  if (!add) return '넣을 돈을 적어 주세요.';
  const fx = ctx.fx || 1400, val = {};
  for (const r of ctx.rows) if (!r.isCash) val[r.key] = (val[r.key] || 0) + r.value;
  const tot = Object.values(val).reduce((a, b) => a + b, 0) + add, sw = Object.values(W).reduce((a, b) => a + +b, 0) || 100;
  const gap = Object.entries(W).map(([k, w]) => [k, Math.max(0, tot * (+w / sw) - (val[k] || 0))]).filter(([, g]) => g > 0);
  const gs = gap.reduce((a, [, g]) => a + g, 0) || 1;
  const lines = [];
  for (const [k, g] of gap.sort((a, b) => b[1] - a[1])) {
    const money = add * g / gs, pi = await lastPx(k, ctx.rows), u = pi.px ? (pi.cur === 'USD' ? pi.px * fx : pi.px) : null;
    lines.push(`<li><b>${esc(ctx.nameOf(k))}</b> ${Math.round(money).toLocaleString('ko-KR')}원${u ? ` ≈ <b class="num">${Math.floor(money / u)}주</b>` : ''}</li>`);
  }
  return lines.length ? `<ul class="list">${lines.join('')}</ul><p class="cap">팔지 않고 새 돈만으로 '${esc(p.direction || '')}' 비중에 가까워지게 — 모자란 몫 비율대로.</p>` : '이미 목표 비중보다 많이 들고 있어요 — 새 돈은 지수 몫에.';
}
export function bindCheck(box, ctx) {
  $$('[data-chk]', box).forEach((b) => b.onclick = async () => {
    const k = b.dataset.chk;
    const sh = document.createElement('div');
    sh.className = 'sheet';
    sh.innerHTML = `<div class="sheet-in" role="dialog" aria-label="사기 전 점검"><div class="spread"><b>${esc(ctx.nameOf(k))} — 사기 전 1분 점검</b><button type="button" class="btn small" data-close>닫기</button></div><p class="sub">점검 중…</p></div>`;
    document.body.appendChild(sh);
    const close = () => sh.remove();
    sh.onclick = (e) => { if (e.target === sh) close(); };
    $('[data-close]', sh).onclick = close;
    const [pool, pi] = await Promise.all([pool150(), lastPx(k, ctx.rows)]);
    const { out, verdict } = checks(k, ctx, pool);
    $('.sheet-in', sh).innerHTML = `<div class="spread"><b>${esc(ctx.nameOf(k))} — 사기 전 1분 점검</b><button type="button" class="btn small" data-close>닫기</button></div>
      <p class="head"><span class="pill big ${verdict[0]}">${esc(verdict[1])}</span></p>
      <ul class="chk">${out.map(([c, t]) => `<li class="${c}"><span class="lamp" aria-hidden="true"></span>${esc(t)}</li>`).join('')}</ul>
      ${calcHtml(k, pi)}${nextPay(ctx)}`;
    $('[data-close]', sh).onclick = close;
    const f = $('#calcF', sh);
    f.oninput = () => { $('#calcOut', sh).innerHTML = calcRun(f, k, pi, ctx); };
    f.onsubmit = (e) => e.preventDefault();
    const pf = $('#payF', sh);
    if (pf) pf.onsubmit = async (e) => { e.preventDefault(); $('#payOut', sh).innerHTML = await payRun(pf, ctx); };
  });
}

/* ------------------------------------------------------------------ 6. 위기 재현 */
export function bindCrisis(box, ctx) {
  const el = $('.light:nth-child(4)', box);
  if (!el) return;
  el.classList.add('tap'); el.tabIndex = 0; el.setAttribute('role', 'button'); el.title = '눌러서 위기 재현';
  const open = async () => {
    const sh = document.createElement('div');
    sh.className = 'sheet';
    sh.innerHTML = '<div class="sheet-in" role="dialog" aria-label="위기 재현"><div class="spread"><b>위기 재현 — 그때가 다시 오면</b><button type="button" class="btn small" data-close>닫기</button></div><p class="sub">계산 중…</p></div>';
    document.body.appendChild(sh);
    const close = () => sh.remove();
    sh.onclick = (e) => { if (e.target === sh) close(); };
    $('[data-close]', sh).onclick = close;
    const tot = ctx.rows.reduce((a, r) => a + r.value, 0) || 1;
    const sets = [['지금 계좌', ctx.rows.map((r) => ({ key: r.isCash ? `CASH_${r.cur}` : r.key, w: r.value / tot }))]];
    for (const m of arr(ctx.judgment?.model_ports)) { const s = arr(m.holdings).reduce((a, h) => a + +h.weight, 0) || 100; sets.push([`백지 ${m.direction}`, arr(m.holdings).map((h) => ({ key: h.ticker, w: +h.weight / s }))]); }
    const res = [];
    for (const [nm, w] of sets) { try { res.push([nm, await stressTest(w)]); } catch { res.push([nm, null]); } }
    const names = (res.find((r) => r[1])?.[1] || []).map((s) => s.name);
    $('.sheet-in', sh).innerHTML = `<div class="spread"><b>위기 재현 — 그때가 다시 오면</b><button type="button" class="btn small" data-close>닫기</button></div>
      <div class="scroll"><table class="stack"><thead><tr><th>포트</th>${names.map((n) => `<th class="r">${esc(n)}</th>`).join('')}</tr></thead><tbody>${res.map(([nm, r]) => `<tr><td data-l="포트"><b>${esc(nm)}</b></td>${names.map((n) => { const x = arr(r).find((s) => s.name === n); return `<td data-l="${esc(n)}" class="r num ${dcls(x?.ret)}">${x?.ret == null ? '–' : sgn(x.ret * 100)}${x?.covered != null && x.covered < 0.95 ? `<span class="cap"> (${Math.round(x.covered * 100)}%만)</span>` : ''}</td>`; }).join('')}</tr>`).join('')}</tbody></table></div>
      <p class="cap">Seok's Stock 위기 재현 그대로 — 그 구간 각 자산의 실제 총수익률(원화 기준, 상장 전이면 대용 지수). 괄호 = 계산에 들어간 비중.</p>`;
    $('[data-close]', sh).onclick = close;
  };
  el.onclick = open;
  el.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } };
}
