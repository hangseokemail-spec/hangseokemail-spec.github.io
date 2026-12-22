/* 석스 자산관리사 — 추천 포트에서 바뀐 것(2026-12-23 석스님 "추천 종목 변경되면 알림으로 볼 수 있게").
   자료는 공개 파일 셋: core/wealth/ports/track.json(체결이 끝난 변경만) · council.json(점검한 날) · words.json(쉬운 말·한국말 이름).
   방금 정해져 아직 종가를 기다리는 변경은 장부 거울의 perf.duel.next에서 받아 '바꾸기로 함'으로 바로 보인다(12/23 석스님 "즉시성이 중요"). 자료를 못 읽거나 오래됐으면 '바뀐 것 없음'이라고 말하지 않는다. */
import { esc } from '../stock/js/ui/format.js';

const PORTS = ['공격', '방어', '노후', '올라운드'];
const GOAL = { 공격: '크게 벌기', 방어: '내릴 때 덜 빠지기', 노후: '불안하지 않게 불리기', 올라운드: '시장만큼 벌고 덜 빠지기' };
const OFF = 'data-textfit="off"';
const KEY = 'wealth.portnews.seen';
const STALE_DAYS = 5;
const DAY = 864e5;
const arr = (x) => (Array.isArray(x) ? x : []);
const md = (d) => { const m = String(d || '').match(/^\d{4}-(\d{2})-(\d{2})/); return m ? `${+m[1]}월 ${+m[2]}일` : ''; };
const pct = (v) => `${+(+v).toFixed(1)}%`;
/** 받침에 맞춰 토씨를 고른다. 영문은 마지막 글자를 읽는 소리로(엘·엠·엔·알만 받침) */
export const josa = (w, a, b) => { const z = String(w).slice(-1), c = z.charCodeAt(0) - 0xac00; return `${w}${(c >= 0 && c < 11172 ? c % 28 : /[lmnr]/i.test(z)) ? a : b}`; };

/** 바뀐 것 하나하나 — 새것부터. track.asof 뒤 날짜와 값이 빠진 줄은 버린다 */
export function newsOf(track, words = {}, next = []) {
  const nm = (t) => words.names?.[t] || t, out = [];
  const say = (port, from) => words.say?.[`${port}|${String(from || '').replace(/\.json$/, '')}`] || {};
  const put = (port, c, soon) => {
    const w = say(port, c.from), rows = arr(c.moves).filter((m) => m?.t && isFinite(m.a) && isFinite(m.b) && m.a !== m.b).map((m) => ({ ...m, n: nm(m.t), why: w.moves?.[m.t] || m.why || '' }));
    if (!rows.length) return;
    const g = (f) => rows.filter(f).map((r) => r.n).join('·');
    const ins = g((r) => !r.a), outs = g((r) => !r.b), up = g((r) => r.a && r.b > r.a), dn = g((r) => r.b && r.b < r.a);
    const auto = ins || outs ? [outs && `${josa(outs, '이', '가')} 빠지고`, ins && `${josa(ins, '이', '가')} 들어왔습니다`].filter(Boolean).join(' ').replace(/빠지고$/, '빠졌습니다') : [dn && `${josa(dn, '을', '를')} 줄이고`, up && `${josa(up, '을', '를')} 늘렸습니다`].filter(Boolean).join(' ').replace(/줄이고$/, '줄였습니다');
    out.push({ id: `${port}|${c.from || c.d}`, port, d: c.d, at: c.at || '', soon, kind: 'change', head: soon ? auto.replace(/들어왔습니다$/, '들어옵니다').replace(/빠졌습니다$/, '빠집니다').replace(/늘렸습니다$/, '늘립니다').replace(/줄였습니다$/, '줄입니다') : w.head || auto, why: w.why || c.why || '', risk: w.risk || '', check: w.check || '', ev: w.ev || null, rows });
  };
  for (const port of PORTS) for (const c of arr(track?.ports?.[port]?.changes)) {
    if (!c?.d || c.d > track.asof) continue;
    const id = `${port}|${c.d}|${c.kind}`, w = {};
    if (c.kind === 'start') { out.push({ id, port, d: c.d, kind: 'start', head: '처음 구성으로 시작했습니다', why: w.why || '', rows: Object.entries(c.w || {}).map(([t, b]) => ({ t, n: nm(t), a: 0, b })).sort((x, y) => y.b - x.b) }); continue; }
    if (c.kind === 'rebalance') { out.push({ id, port, d: c.d, kind: 'back', head: '처음 정한 비중으로 되돌렸습니다', why: w.why || '분기 첫 거래일에 많이 오르거나 내린 종목의 비중을 처음 정한 만큼으로 맞췄습니다. 종목은 그대로입니다.', rows: [] }); continue; }
    put(port, c, false);
  }
  for (const c of arr(next)) if (PORTS.includes(c?.port) && !out.some((x) => x.id === `${c.port}|${c.from}`)) put(c.port, c, true);
  return out.sort((a, b) => !!b.soon - !!a.soon || (a.d < b.d ? 1 : a.d > b.d ? -1 : (a.kind === 'start') - (b.kind === 'start') || PORTS.indexOf(a.port) - PORTS.indexOf(b.port)));
}
/** 지금 구성 — 마지막으로 체결된 비중 */
export function nowOf(track, port, words = {}, upto = track?.asof) {
  let w = {};
  for (const c of arr(track?.ports?.[port]?.changes)) { if (c.d > track.asof || c.d > upto) continue; if (c.kind === 'start') w = { ...c.w }; else if (c.kind === 'change') for (const m of arr(c.moves)) { if (m.b) w[m.t] = m.b; else delete w[m.t]; } }
  return Object.entries(w).map(([t, v]) => ({ t, n: words.names?.[t] || t, v })).sort((a, b) => b.v - a.v);
}
const store = () => { try { return globalThis.localStorage || null; } catch { return null; } };
export function seenSet(st = store()) { try { return new Set(JSON.parse(st?.getItem(KEY) || '[]')); } catch { return new Set(); } }
export function markSeen(ids, st = store()) { const s = seenSet(st); for (const i of ids) s.add(i); try { st?.setItem(KEY, JSON.stringify([...s].slice(-200))); } catch { /* 저장이 막힌 기기 — 다음에도 새 소식으로 보일 뿐 */ } }
/** 아직 안 본 변경 — 처음 구성은 소식으로 세지 않는다 */
export const freshOf = (news, seen = seenSet()) => news.filter((n) => n.kind !== 'start' && !seen.has(n.id));
export const staleOf = (track, now = Date.now()) => !track?.asof || (now - Date.parse(`${track.asof}T21:00:00Z`)) / DAY > STALE_DAYS;

let D = null;
/** 자료 셋을 받는다. track을 못 받으면 D.err — 옛것을 새것처럼 보이지 않게 */
export async function loadNews(next = [], get = (f) => fetch(`../core/wealth/ports/${f}.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))) {
  const [t, c, w] = await Promise.allSettled(['track', 'council', 'words'].map(get));
  const words = w.value || {};
  D = t.status === 'fulfilled' && t.value?.ports ? { track: t.value, council: c.value || null, words, next: arr(next), news: newsOf(t.value, words, next) } : { err: true, news: [], words };
  return D;
}
/** 거울을 다시 받을 때마다 부른다 — 새로 정해진 변경이 있으면 true */
export function setNext(next) {
  if (!D || D.err) return false;
  const old = D.news.map((n) => n.id + n.soon).join();
  D.next = arr(next); D.news = newsOf(D.track, D.words, D.next);
  return D.news.map((n) => n.id + n.soon).join() !== old;
}
export const newsData = () => D;
export const newsCount = () => (D && !D.err ? freshOf(D.news).length : 0);

/** 아직 종가를 기다리는 변경은 '바꾸기로 함', 끝난 것은 '바뀜' */
const when = (n) => (n.soon ? `바꾸기로 함 · ${n.d ? `${md(n.d)} ` : '다음 '}미국 종가부터 적용` : `${md(n.d)} 미국 종가${n.kind === 'start' ? '로 시작' : '로 바뀜'}`);
const tag = (t, w) => `<span class="td-tagc${w ? ' td-w' : ''}" ${OFF}>${esc(t)}</span>`;
/** 추천 화면 맨 위 한 줄 */
export function newsStrip() {
  if (!D) return '';
  const fresh = freshOf(D.news), last = D.news.find((n) => n.kind !== 'start');
  const n = fresh[0] || last;
  const say = D.err || staleOf(D.track) ? ['확인 못 함', '추천 포트의 최근 변경을 지금은 확인하지 못했습니다.', ''] : !n ? ['그대로', '추천 포트는 시작한 뒤 바뀐 것이 없습니다.', ''] : [fresh.length ? '새 소식' : '본 소식', `${n.port} 포트: ${n.head}`, `${when(n)}${n.check ? ' · 아스트라 검증 중' : ''}${fresh.length > 1 ? ` · 새 소식 ${fresh.length}개` : ''}`];
  return `<button type="button" class="pn-strip${fresh.length ? ' pn-new' : ''}" data-portnews ${OFF}>${tag(say[0], fresh.length || D.err)}<b>${esc(say[1])}</b><span class="td-cap">${esc(say[2])}</span><span class="pn-go">추천 포트 보기</span></button>`;
}

let sel = null, shown = new Set();
const satNext = (now = Date.now()) => { const k = new Date(now + 9 * 36e5), n = (6 - k.getUTCDay() + 7) % 7; return new Date(+k + (n || (k.getUTCHours() >= 11 ? 7 : 0)) * DAY).toISOString().slice(0, 10); };
const name = (r) => `<span class="pn-n"><b>${esc(r.n)}</b>${r.n === r.t ? '' : `<small>${esc(r.t)}</small>`}</span>`;
const word = (r) => (!r.a ? '들어옴' : !r.b ? '빠짐' : r.b > r.a ? '늘림' : '줄임');
/** 그날 구성을 막대로 — 바뀐 종목이 위, 앞 비중은 빗금 자리로 겹쳐 보인다 */
function bars(n) {
  const all = nowOf(D.track, n.port, D.words, n.soon ? undefined : n.d), mv = new Map(n.kind === 'change' ? n.rows.map((r) => [r.t, r]) : []);
  const L = [...[...mv.values()].sort((x, y) => Math.abs(y.b - y.a) - Math.abs(x.b - x.a)), ...all.filter((x) => !mv.has(x.t)).map((x) => ({ ...x, a: x.v, b: x.v }))];
  const M = Math.max(...L.flatMap((x) => [x.a, x.b]), 1), w = (v) => `${(v / M * 100).toFixed(1)}%`;
  return `<ul class="pn-bars" ${OFF}>${L.map((x) => { const on = mv.has(x.t), up = x.b > x.a; return `<li class="${on ? `pn-on ${up ? 'pn-up' : 'pn-dn'}` : ''}">${name(x)}<span class="pn-tr"${on ? ` role="img" aria-label="${pct(x.a)}에서 ${pct(x.b)}로"` : ''}>${on && !up ? `<em style="width:${w(x.a)}"></em>` : ''}<i style="width:${w(x.b)}"></i>${on && up ? `<em style="left:${w(x.a)};width:${w(x.b - x.a)}"></em>` : ''}</span><span class="pn-ab">${on ? `<small>${x.a ? pct(x.a) : '0%'} →</small>` : ''}<b>${x.b ? pct(x.b) : '0%'}</b></span>${on ? `<span class="pn-k">${word(x)}</span>` : '<span></span>'}</li>`; }).join('')}</ul>`;
}
/** 근거 숫자 하나를 그림으로 — 0을 가운데 두고 좌우로 */
function evid(ev) {
  const R = arr(ev?.rows).filter((x) => isFinite(x[1])); if (!R.length) return '';
  const M = Math.max(...R.map((x) => Math.abs(x[1])), 1), neg = R.some((x) => x[1] < 0);
  return `<div class="pn-ev"><h3>${esc(ev.h)}</h3><ul ${OFF}>${R.map(([t, v]) => { const u = Math.abs(v) / M * (neg ? 50 : 100); return `<li><span>${esc(D.words.names?.[t] || t)}</span><span class="pn-tr"><i style="width:${Math.max(u, 0.8).toFixed(1)}%;margin-left:${neg ? (v < 0 ? 50 - u : 50).toFixed(1) : 0}%"></i></span><b>${v > 0 ? '+' : v < 0 ? '−' : ''}${pct(Math.abs(v))}</b></li>`; }).join('')}</ul>${ev.p ? `<p>${esc(ev.p)}</p>` : ''}<p class="td-cap" ${OFF}>${esc(ev.src || '')}</p></div>`;
}
function detail(n) {
  if (!n) return '<p>아직 바뀐 것이 없습니다.</p>';
  const R = n.rows.filter((r) => n.kind === 'change' && r.why);
  return `<p class="td-cap" ${OFF}>${esc(n.port)} 포트 · ${esc(when(n))}</p><p class="td-nowl pn-hl" ${OFF}>${esc(n.head)}</p>${n.check ? `<p class="td-band pn-ck"><b>검증 중</b> ${esc(n.check)}</p>` : ''}${bars(n)}
    ${n.why ? `<div class="pn-why"><h3>왜 바꿨나</h3><p>${esc(n.why)}</p></div>` : ''}
    ${evid(n.ev)}
    ${R.length ? `<div class="pn-cards">${R.map((r) => `<div><h3 ${OFF}>${esc(josa(r.n, '을', '를'))} ${{ 들어옴: '넣은', 빠짐: '뺀', 늘림: '늘린', 줄임: '줄인' }[word(r)]} 이유</h3><p ${OFF}>${esc(r.why)}</p></div>`).join('')}</div>` : ''}
    ${n.risk ? `<p class="td-band"><b>이 판단이 틀리는 때</b> ${esc(n.risk)}</p>` : ''}`;
}
/** 구성 띠 — 큰 종목부터, 넷까지 이름을 적는다 */
const mix = (p) => { const L = nowOf(D.track, p, D.words); return `<span class="pn-mix" role="img" aria-label="${esc(L.map((x) => `${x.n} ${pct(x.v)}`).join(', '))}">${L.map((x, i) => `<i style="flex:${x.v};opacity:${Math.max(0.25, 1 - i * 0.11).toFixed(2)}"></i>`).join('')}</span><span class="pn-top">${L.slice(0, 5).map((x) => `<span>${esc(x.n)}</span><b>${pct(x.v)}</b>`).join('')}</span>`; };
export function newsScreen() {
  if (!D || D.err) return `<div class="td"><div class="td-box"><h2>추천 포트</h2><p>${D ? '최근 변경을 지금은 확인하지 못했습니다. 잠시 뒤 다시 열어 주세요.' : '여는 중입니다.'}</p></div></div>`;
  const N = D.news, seen = seenSet();
  if (!shown.size) shown = new Set(freshOf(N, seen).map((n) => n.id));
  if (!N.some((n) => n.id === sel)) sel = (N.find((n) => shown.has(n.id)) || N[0])?.id ?? null;
  const last = arr(D.council?.weeks).slice(-1)[0];
  return `<div class="td"><div class="pn"><div class="td-col">
    <div class="td-box td-grow td-flex"><h2>추천 포트 넷</h2><div class="pn-four td-grow">${PORTS.map((p) => { const c = N.find((n) => n.port === p && n.kind !== 'start'), n = c || N.find((x) => x.port === p), on = N.some((x) => x.port === p && shown.has(x.id)); return n ? `<button type="button" data-n="${esc(n.id)}" aria-pressed="${n.id === sel}" ${OFF}><span class="td-t"><b>${p}</b>${tag(on ? '새 소식' : c ? '바뀜' : '그대로', on)}</span><small>목표: ${GOAL[p]}</small>${mix(p)}<small>${c ? (c.soon ? when(c) : `${md(c.d)}에 바뀜`) : `${md(n.d)}부터 그대로`}</small></button>` : ''; }).join('')}</div></div>
    <div class="td-box"><h2>바뀐 기록</h2><ul class="td-list pn-list">${N.filter((n) => n.kind !== 'start').map((n) => `<li><button type="button" data-n="${esc(n.id)}" aria-pressed="${n.id === sel}" ${OFF}><b>${esc(n.port)}</b><span class="td-d">${shown.has(n.id) ? '<span class="td-tag td-w">새 소식</span>' : ''}<span>${n.soon ? '바꾸기로 함' : md(n.d)}</span></span><span class="td-r">${esc(n.head)}</span></button></li>`).join('') || '<li class="td-empty">시작한 뒤 바뀐 것이 없습니다.</li>'}</ul></div>
    <div class="td-box"><h2>점검하는 날</h2><p>매주 토요일에 네 포트를 모두 점검합니다. 담은 종목에 큰일이 생기면 그날 바로 점검합니다.</p><p class="td-cap pn-when" ${OFF}>${last ? `<span>지난 점검 ${md(last.at)}</span>` : ''}<span>다음 점검 ${md(satNext())}</span></p></div></div>
    <article class="td-box" id="pnA" aria-live="polite">${detail(N.find((n) => n.id === sel))}</article></div>
    ${staleOf(D.track) ? `<p class="td-band">${md(D.track.asof)} 종가까지만 확인했습니다. 그 뒤에 바뀐 것은 아직 여기에 없습니다.</p>` : ''}</div>`;
}
/** 누르기 — 화면에 나온 새 소식은 본 것으로 적는다(이번에 머무는 동안은 '새 소식' 표시를 남긴다) */
export function bindNews(box, redraw, onSeen = () => {}) {
  if (!D || D.err) return;
  const see = () => { const n = D.news.find((x) => x.id === sel); if (n && n.kind !== 'start') { markSeen([n.id]); onSeen(); } };
  see();
  box.querySelectorAll('[data-n]').forEach((b) => { b.onclick = () => { sel = b.dataset.n; const y = scrollY; redraw(); if (innerWidth <= 900) box.querySelector('#pnA')?.scrollIntoView({ behavior: 'smooth' }); else scrollTo(0, y); }; });
}
export const leaveNews = () => { shown = new Set(); sel = null; };
