/* 자산관리사 추천 탭 — 추천 수익률 비교(석스님 12/14 17:35 "추천 앱들 수익률 비교 … s&p500, 나스닥100과도 … 각자 버튼 … 다 넣거나 일부만").
   자료는 서버 wealth-perf(core/wealth/perf.py compare_doc)가 장부 거울에 넣은 perf.model.compare — 12/15부터 panels.js가 live.js liveDoc으로 오늘 점(지금 값)을 얹어 넘긴다.
   계산(기간 기준일·다시 0%·SPY·QQQ 대비)은 여기 순수 함수로, 시험은 core/wealth/test_compare.mjs. 다른 모듈을 import하지 않는다(book.js 두 벌 막기).
   줄 중간 // 주석 금지(지침). */

const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const sgn = (x, d = 1) => (x == null || !isFinite(x) ? '–' : `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(x).toFixed(d)}%`);
const dcls = (x) => (x > 0 ? 'up' : x < 0 ? 'down' : '');

/* perf.py PERIODS와 같은 정의 — 1주 5거래일·1달 21·3달 63·올해(1/1부터)·추천 뒤(각 추천 체결일부터) */
export const PERIODS = [['since', '추천 뒤'], ['1w', '1주'], ['1m', '1달'], ['3m', '3달'], ['ytd', '올해']];
const NDAYS = { '1w': 5, '1m': 21, '3m': 63 };
export const BENCH = ['SPY', 'QQQ'];
const KEY = 'wealth.cmp.v1';

/* 기간의 기준일(그날 종가 = 0%). 'since'는 항목마다 달라 null */
export function periodBase(dates, key) {
  const D = arr(dates);
  if (!D.length || key === 'since') return null;
  if (key === 'ytd') {
    const y = `${D.at(-1).slice(0, 4)}-01-01`;
    const before = D.filter((d) => d < y);
    return before.length ? before.at(-1) : D[0];
  }
  const n = NDAYS[key];
  return D[Math.max(0, D.length - 1 - n)];
}
/* 항목의 날짜 → 지수(시작 = 100) */
const IDX = new WeakMap();
const idxOf = (doc, d) => { let m = IDX.get(doc); if (!m) { m = new Map(arr(doc.dates).map((x, i) => [x, i])); IDX.set(doc, m); } return m.has(d) ? m.get(d) : -1; };
export function valAt(doc, it, d) {
  const i = idxOf(doc, d) - it.i0;
  return i >= 0 && i < it.v.length ? it.v[i] : null;
}
/* 항목 하나의 [from, to] 수익률(%) — from이 항목 시작보다 앞이면 시작부터(short) */
export function itemRet(doc, it, key) {
  const base = periodBase(doc.dates, key);
  const from = base == null || base < it.start ? it.start : base;
  const to = it.asof && it.asof < doc.asof ? it.asof : doc.asof;
  const a = from <= to ? valAt(doc, it, from) : null, b = valAt(doc, it, to);
  return { from, to, pct: a && b ? (b / a - 1) * 100 : null, short: base != null && base < it.start };
}
/* 같은 창의 비교선 수익률 — 비교선 종가가 그 창 끝까지 안 왔으면(앞 값 채움) 비움 */
export function benchRet(doc, id, from, to) {
  const b = arr(doc.items).find((x) => x.id === id);
  if (!b || (b.asof && b.asof < to)) return null;
  const s = from < b.start ? b.start : from;
  if (s > to) return null;
  const x = valAt(doc, b, s), y = valAt(doc, b, to);
  return x && y ? (y / x - 1) * 100 : null;
}
/* 표 — 켜진 항목마다 기간 수익률과 SPY·QQQ 대비 차이(같은 창) */
export function table(doc, sel, key) {
  const on = new Set(sel);
  return arr(doc.items).filter((it) => on.has(it.id)).map((it) => {
    const r = itemRet(doc, it, key);
    if (it.kind === 'bench') {
      const from = key === 'since' ? chartBase(doc, sel, key) : r.from;
      const to = it.asof && it.asof < doc.asof ? it.asof : doc.asof;
      const x = valAt(doc, it, from), y = valAt(doc, it, to);
      return { id: it.id, name: it.name, kind: it.kind, from, to, pct: x && y && from <= to ? (y / x - 1) * 100 : null, short: false, vsSPY: null, vsQQQ: null, stale: to < doc.asof };
    }
    const spy = benchRet(doc, 'SPY', r.from, r.to), qqq = benchRet(doc, 'QQQ', r.from, r.to);
    return { id: it.id, name: it.name, kind: it.kind, from: r.from, to: r.to, pct: r.pct, short: r.short, spy, qqq,
      vsSPY: r.pct != null && spy != null ? r.pct - spy : null, vsQQQ: r.pct != null && qqq != null ? r.pct - qqq : null, stale: !!(it.asof && it.asof < doc.asof) };
  });
}
/* 그림의 왼쪽 끝 — '추천 뒤'면 켜진 추천 중 가장 이른 체결일(없으면 전체 추천 중), 아니면 기간 기준일 */
export function chartBase(doc, sel, key) {
  const b = periodBase(doc.dates, key);
  if (b) return b;
  const on = new Set(sel);
  const st = arr(doc.items).filter((x) => x.kind !== 'bench');
  const pick = st.filter((x) => on.has(x.id));
  const s = (pick.length ? pick : st).map((x) => x.start).sort();
  return s[0] || arr(doc.dates)[0] || null;
}
/* 선 — 켜진 항목마다 [날짜, 누적 %], 각자 max(왼쪽 끝, 시작)에서 0% */
export function lines(doc, sel, key) {
  const D = arr(doc.dates), b0 = chartBase(doc, sel, key), on = new Set(sel);
  return arr(doc.items).filter((it) => on.has(it.id)).map((it) => {
    const from = b0 && b0 > it.start ? b0 : it.start;
    const base = valAt(doc, it, from);
    const pts = D.filter((d) => d >= from && d <= (it.asof || doc.asof)).map((d) => { const v = valAt(doc, it, d); return [d, base && v != null ? (v / base - 1) * 100 : null]; }).filter((p) => p[1] != null);
    return { id: it.id, name: it.name, kind: it.kind, pts };
  }).filter((l) => l.pts.length);
}

/* 켜고 끄기 — 기본은 모델 포트 전부 + SPY·QQQ, 개별 종목은 꺼 둠. 처음 보는 항목은 기본값을 따름 */
export const isDefaultOn = (it) => it.kind !== 'stock';
export function defaultSel(doc) { return arr(doc.items).filter(isDefaultOn).map((x) => x.id); }
export function toggle(sel, id) { return sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id]; }
export function allOn(doc) { return arr(doc.items).map((x) => x.id); }
export function allOff() { return []; }
export function mergeSaved(doc, saved) {
  if (!saved || !Array.isArray(saved.sel)) return defaultSel(doc);
  const known = new Set(arr(saved.known));
  return arr(doc.items).filter((it) => (known.has(it.id) ? saved.sel.includes(it.id) : isDefaultOn(it))).map((x) => x.id);
}
/* 묵은 종가 — 서버가 만들 때 이미 묵었거나(fresh=false), 다음 미국장 마감이 지났는데 아직 그대로 */
export function isStale(doc, now = Date.now()) {
  if (!doc) return false;
  if (doc.fresh === false) return true;
  const n = doc.next_close ? Date.parse(doc.next_close) : NaN;
  return isFinite(n) && now > n + 30 * 60e3;
}

/* 12/16 01:43 석스님 "색이 비슷해서 눈에 잘 안들어와 … 색을 선택하게 … 색 차이 많이 나게 10가지 … 무채색도"
   — 서로 멀리 떨어진 10색(무채색 검정·회색 포함). 켜진 항목 순서대로 겹치지 않게 자동으로 주고, 석스님이 고른 색은 기기에 기억(먼저 씀). */
export const PAL10 = [
  ['#e6194b', '빨강'], ['#1f5fe0', '파랑'], ['#2e9e3e', '초록'], ['#f58231', '주황'], ['#8b2fc9', '보라'],
  ['#00a8c6', '하늘'], ['#e83e8c', '분홍'], ['#8a5a1f', '갈색'], ['#111111', '검정'], ['#9a9a9a', '회색'],
];
const BDASH = { SPY: '6 4', QQQ: '2 3' };
const BDEF = { SPY: '#9a9a9a', QQQ: '#111111' };
const CKEY = 'wealth.cmp.color.v1';
const loadCol = () => { try { return JSON.parse(localStorage.getItem(CKEY) || '{}') || {}; } catch (e) { return {}; } };
const saveCol = (m) => { try { localStorage.setItem(CKEY, JSON.stringify(m)); } catch (e) { /* 저장 못 해도 이번 화면엔 적용 */ } };
let CUR = new Map();
/* 켜진 항목(sel 순서)에 색 나눠 주기: 고른 색 먼저, 지수는 회색·검정, 나머지는 아직 안 쓴 색부터 */
export function assignColors(ids, picked = {}) {
  const out = new Map(), used = new Set();
  for (const id of ids) if (picked[id]) { out.set(id, picked[id]); used.add(picked[id]); }
  for (const id of ids) if (!out.has(id) && BDEF[id] && !used.has(BDEF[id])) { out.set(id, BDEF[id]); used.add(BDEF[id]); }
  const free = PAL10.map((c) => c[0]).filter((c) => !used.has(c) && !Object.values(BDEF).includes(c)).concat(Object.values(BDEF).filter((c) => !used.has(c)));
  let k = 0;
  for (const id of ids) if (!out.has(id)) { out.set(id, free[k % free.length] || PAL10[k % 10][0]); k++; }
  return out;
}
export function colorOf(id) {
  if (CUR.has(id)) return CUR.get(id);
  if (BDEF[id]) return BDEF[id];
  let h = 0; for (const ch of String(id)) h = (h * 31 + ch.codePointAt(0)) >>> 0;
  return PAL10[h % 8][0];
}
const BCOL = { SPY: { d: BDASH.SPY }, QQQ: { d: BDASH.QQQ } };

function load() { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { return null; } }
function save(doc, sel, per) { try { localStorage.setItem(KEY, JSON.stringify({ sel, per, known: arr(doc.items).map((x) => x.id) })); } catch (e) { /* 저장 못 해도 화면은 그대로 */ } }

const md = (d) => (d ? `${+d.slice(5, 7)}/${+d.slice(8, 10)}` : '–');
function svg(doc, L) {
  const pts = L.flatMap((l) => l.pts);
  if (!pts.length) return '<p class="cap">켜진 항목이 없어요 — 위 단추를 눌러 고르세요.</p>';
  const days = [...new Set(pts.map((p) => p[0]))].sort();
  if (days.length < 2) return `<p class="cap">아직 하루치(${esc(md(days[0]))})만 있어요 — 거래일이 하루 더 지나면 선이 그려져요.</p>`;
  let lo = 0, hi = 0; for (const p of pts) { if (p[1] < lo) lo = p[1]; if (p[1] > hi) hi = p[1]; } if (hi - lo < 1) { hi += 0.5; lo -= 0.5; }
  const W = 960, H = 300, l = 52, r = 12, t = 12, b = 26;
  const di = new Map(days.map((d, i) => [d, i]));
  const x = (d) => l + (di.get(d) / (days.length - 1)) * (W - l - r);
  const y = (v) => t + (1 - (v - lo) / (hi - lo)) * (H - t - b);
  const ticks = [hi, (hi + lo) / 2, lo, 0].filter((v, i, a) => a.indexOf(v) === i);
  const xt = days.length > 2 ? [days[0], days[Math.floor((days.length - 1) / 2)], days.at(-1)] : [days[0], days.at(-1)];
  return `<svg viewBox="0 0 ${W} ${H}" class="cmpsvg" role="img" aria-label="추천 수익률 비교 누적 선">
    ${ticks.map((v) => `<line x1="${l}" x2="${W - r}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}" stroke="var(--line)"${v === 0 ? '' : ' stroke-dasharray="2 4"'}/><text x="${l - 6}" y="${(y(v) + 4).toFixed(1)}" text-anchor="end" class="ax">${esc(sgn(v))}</text>`).join('')}
    ${xt.map((d, i) => `<text x="${x(d).toFixed(1)}" y="${H - 6}" text-anchor="${i === 0 ? 'start' : i === xt.length - 1 ? 'end' : 'middle'}" class="ax">${esc(md(d))}</text>`).join('')}
    ${L.map((ln) => { const bc = BCOL[ln.id]; return `<polyline fill="none" stroke="${colorOf(ln.id)}" stroke-width="${bc ? 2.2 : 2.8}"${bc ? ` stroke-dasharray="${bc.d}"` : ''} stroke-linejoin="round" points="${ln.pts.map((p) => `${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(' ')}"><title>${esc(ln.name)} ${esc(sgn(ln.pts.at(-1)[1]))}</title></polyline>`; }).join('')}
  </svg>`;
}
function chip(it, on) {
  const bc = BCOL[it.id];
  return `<button type="button" class="chip cmpc${on ? ' on' : ''}" data-cmp="${esc(it.id)}" aria-pressed="${on}"><i style="${bc ? `border-top:3px dashed ${colorOf(it.id)};background:none` : `background:${colorOf(it.id)}`}"></i>${esc(it.name)}</button>`;
}
export function compareHtml(doc, st, now = Date.now()) {
  if (!doc) return '<section class="card" id="cmpBox"><h2>추천 수익률 비교</h2><p class="sub">서버가 장 마감 뒤(07:50) 첫 비교를 쓰면 여기에 추천끼리·S&amp;P500·나스닥100 선이 떠요.</p></section>';
  if (!arr(doc.items).length) return `<section class="card" id="cmpBox"><h2>추천 수익률 비교</h2><p class="sub">아직 비교할 항목이 없어요(기준일 ${esc(doc.asof || '–')}).</p>${arr(doc.missing).length ? `<p class="cap">빠진 것: ${doc.missing.map((m) => `${esc(m.name)}(${esc(m.why)})`).join(' · ')}</p>` : ''}</section>`;
  const sel = st.sel, per = st.per, stale = isStale(doc, now);
  const on = new Set(sel), picked = loadCol();
  CUR = assignColors([...sel, ...arr(doc.items).map((x) => x.id).filter((id) => !on.has(id))].slice(0, 200), picked);
  const G = [['port', '추천 포트'], ['bench', '비교 지수'], ['stock', '추천 종목']];
  const rows = table(doc, sel, per), L = lines(doc, sel, per);
  const stl = stale ? ' <small class="stl">종가 갱신 전</small>' : '';
  const cell = (v, extra = '') => `<td class="r num ${dcls(v)}">${sgn(v)}${v != null ? stl : ''}${extra}</td>`;
  const lv = doc.live, hmOf = (sec) => (sec ? new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(sec * 1000)) : '');
  const head = lv ? `지금 값 ${esc(md(lv.day))} ${esc(hmOf(lv.at))} <span class="pill ok">실시간</span> · 바탕 ${esc(md(lv.base))} 종가` : `기준일 ${esc(doc.asof || '–')} 미국장 종가${stale ? ' <span class="pill warn">종가 갱신 전</span>' : ''}`;
  return `<section class="card cmp" id="cmpBox"><div class="spread"><h2>추천 수익률 비교</h2><span class="cap">${head}</span></div>
    <div class="cmpper" role="group" aria-label="기간">${PERIODS.map(([k, n]) => `<button type="button" class="chip${per === k ? ' on' : ''}" data-per="${k}" aria-pressed="${per === k}">${n}</button>`).join('')}</div>
    ${G.map(([k, n]) => { const I = arr(doc.items).filter((x) => x.kind === k); return I.length ? `<div class="cmpg"><span class="cap">${n}</span>${I.map((it) => chip(it, on.has(it.id))).join('')}</div>` : ''; }).join('')}
    <div class="cmpg"><button type="button" class="chip" data-cmpall="1">전부</button><button type="button" class="chip" data-cmpall="0">모두 끄기</button></div>
    ${sel.length ? `<details class="cmpcol"><summary>선 색 고르기</summary>${arr(doc.items).filter((it) => on.has(it.id)).map((it) => `<div class="colrow"><span class="nm"><i style="background:${colorOf(it.id)}"></i>${esc(it.name)}</span>${PAL10.map(([c, nm]) => `<button type="button" class="swb${colorOf(it.id) === c ? ' on' : ''}" data-setcol="${esc(it.id)}|${c}" style="background:${c}" aria-label="${esc(it.name)} ${nm}" title="${nm}"></button>`).join('')}</div>`).join('')}<button type="button" class="chip" data-colreset="1">자동 색으로</button><p class="cap">고른 색은 이 기기에 기억해요. 안 고른 줄은 켜진 순서대로 서로 다른 색을 자동으로 받아요.</p></details>` : ''}
    ${svg(doc, L)}
    ${rows.length ? `<div class="scroll"><table class="stack cmpt"><thead><tr><th>항목</th><th>시작</th><th class="r">수익률</th><th class="r">SPY 대비</th><th class="r">QQQ 대비</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td data-l="항목"><i class="sw" style="${BCOL[r.id] ? `border-top:3px dashed ${colorOf(r.id)};background:none` : `background:${colorOf(r.id)}`}"></i><b>${esc(r.name)}</b>${r.stale ? ` <span class="cap">(${lv ? '지금 값 없음 — 마지막 종가' : '종가 갱신 전'})</span>` : ''}</td><td data-l="시작" class="num">${esc(md(r.from))}${r.short ? '<span class="cap">*</span>' : ''}</td>${cell(r.pct)}${r.kind === 'bench' ? '<td class="r num cap">–</td><td class="r num cap">–</td>' : cell(r.vsSPY, '<span class="cap">p</span>') + cell(r.vsQQQ, '<span class="cap">p</span>')}</tr>`).join('')}
    </tbody></table></div>` : ''}
    <p class="cap">추천마다 처음 끝난 미국장 종가에 샀다고 보고(수수료 0·배당 재투자) 그날을 0%로, SPY·QQQ도 같은 날부터 다시 잰 값이에요. 대비는 %p.${lv ? ' 맨 끝 점은 서버 종가 위에 지금 값(1분마다)을 얹은 것 — 장 마감 뒤 서버가 종가로 굳혀요.' : ''} * 추천이 그 기간보다 늦게 나와 체결일부터.${per === 'since' ? ' 비교 지수 줄은 켜진 추천 중 가장 이른 날부터.' : ''} 서버 ${esc(String(doc.made || '').slice(5, 16).replace('T', ' '))} 계산.</p>
    ${arr(doc.missing).length ? `<p class="cap">빠진 것: ${doc.missing.map((m) => `${esc(m.name)}(${esc(m.why)})`).join(' · ')}</p>` : ''}
  </section>`;
}
export function compareState(doc) {
  const s = load();
  const per = PERIODS.some(([k]) => k === s?.per) ? s.per : 'since';
  return { sel: doc ? mergeSaved(doc, s) : [], per };
}
export function bindCompare(box, doc, st0) {
  const el = box.querySelector('#cmpBox');
  if (!el || !doc || !arr(doc.items).length) return;
  let st = st0 || compareState(doc);
  el._redraw = (d2) => { if (d2 && arr(d2.items).length) { doc = d2; draw(); } };   /* 12/15 지금 값이 새로 오면 고른 칩·기간 그대로 다시 그림 */
  const draw = () => {
    save(doc, st.sel, st.per);
    const tmp = document.createElement('div');
    tmp.innerHTML = compareHtml(doc, st);
    const n = tmp.firstElementChild;
    el.replaceWith(n);
    bindCompare(box, doc, st);
  };
  el.querySelectorAll('[data-cmp]').forEach((b) => { b.onclick = () => { st = { ...st, sel: toggle(st.sel, b.dataset.cmp) }; draw(); }; });
  el.querySelectorAll('[data-per]').forEach((b) => { b.onclick = () => { st = { ...st, per: b.dataset.per }; draw(); }; });
  el.querySelectorAll('[data-setcol]').forEach((b) => { b.onclick = () => { const [id, c] = b.dataset.setcol.split('|'); const m = loadCol(); for (const k of Object.keys(m)) if (m[k] === c && k !== id) delete m[k]; m[id] = c; saveCol(m); const op = el.querySelector('.cmpcol')?.open; draw(); if (op) box.querySelector('#cmpBox .cmpcol')?.setAttribute('open', ''); }; });
  el.querySelectorAll('[data-colreset]').forEach((b) => { b.onclick = () => { saveCol({}); draw(); }; });
  el.querySelectorAll('[data-cmpall]').forEach((b) => { b.onclick = () => { st = { ...st, sel: b.dataset.cmpall === '1' ? allOn(doc) : allOff() }; draw(); }; });
}
