/* 석스 자산관리사 — 첫 화면 셋: 추천 · 내 계좌 · 물어보기(2026-12-22 석스님 승인).
   글은 장부 wealth/screen.json(BOOK.data.screen), 비중·수익률은 app.js가 넘긴 보유에서만 읽는다 — 이 파일에 종목·숫자를 적지 않는다.
   안전 규칙: 정리한 뒤 새 판단이 나왔거나(newer) 보유가 바뀌었거나(moved) 정리의 기한이 지났으면(late) '할 일 없음'이라고 말하지 않는다.
   줄 중간 주석은 쓰지 않는다(블록 주석만). */
import { esc } from '../stock/js/ui/format.js';
import { BOOK, splitsOf, splitHtml } from './book.js?v=20261231f';
import { answerCard } from './panels.js?v=20261231f';

const $ = (s, r = document) => r.querySelector(s);
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const txt = (x) => (x == null ? '' : typeof x === 'object' ? x.what || x.text || x.action || x.line || '' : String(x));
const OFF = 'data-textfit="off"';
const DAY = 864e5;
const kst = (t = Date.now()) => new Date(+new Date(t) + 9 * 36e5).toISOString().slice(0, 10);
const md = (d) => { const m = String(d || '').match(/^\d{4}-(\d{2})-(\d{2})/); return m ? `${+m[1]}월 ${+m[2]}일` : ''; };
const QUIET = /^(대기|보류|대세 대기|해제|만료|대체됨|닫음)$/;
const OLD_DAYS = 5;

/** 계좌 하나의 지금 상태 — 정리(screen.json)를 그대로 써도 되는지 여기서만 정한다 */
export function accState(a, S = BOOK.data?.screen, J = BOOK.data?.judgments, now = Date.now()) {
  const s = S?.accounts?.[a.id], latest = J?.[a.id]?.latest || null;
  const ld = String(latest?.id || '').match(/\/(\d{4})(\d{2})(\d{2})-/);
  const date = ld ? `${ld[1]}-${ld[2]}-${ld[3]}` : s?.date || '';
  const old = date ? Math.round((new Date(kst(now)) - new Date(date)) / DAY) : null;
  const base = { date, old, who: s?.who || '' };
  const same = !!s && (!latest?.id || latest.id === s.jid) && (s.fp ? s.fp === a.fp : s.empty === true && a.fp === '' && Array.isArray(a.holdings) && !a.holdings.length); /* 모두 판 계좌는 지문이 비어 있다 — 정리에 empty를 적은 때만 */
  if (same && !(now < new Date(S?.until || 0))) return { ...base, kind: 'late', tag: '정리 전', line: '새 정리가 나올 때까지 기다려 주세요.', now: '새 정리를 기다리고 있습니다. 그때까지 사고팔지 마세요.', next: [], no: arr(s.no) };
  if (same) return { ...base, kind: 'ok', tag: s.tag, line: s.line, now: s.now, next: arr(s.next), no: arr(s.no) };
  if (latest?.fp && latest.fp === a.fp) return { ...base, kind: 'newer', tag: '새 판단', line: '새 판단이 나왔습니다. 눌러서 보세요.', now: latest.headline || '새 판단이 나왔습니다.', next: arr(latest.do_now).map(txt).filter(Boolean), no: arr(latest.dont).map(txt).filter(Boolean) };
  return { ...base, kind: 'moved', tag: '다시 판단', line: '보유 내역이 바뀌었습니다. 새 판단을 기다려 주세요.', now: '보유 내역이 바뀌어 새 판단을 기다리고 있습니다.', next: [], no: ['새 판단이 나오기 전에는 지난 판단대로 사고팔지 않습니다.'] };
}
/** 맨 위 결론 — 조건이 찬 것(확인 중) > 기한 지난 정리 > 새로 정리할 계좌 > 할 일 없음 */
export function sayOfScreen(states, S = BOOK.data?.screen, trigs = BOOK.data?.triggers, now = Date.now()) {
  const met = arr(S?.wait).some((w) => { const k = arr(w.c).map((c) => c[0]); return k.length && k.includes('y') && !k.includes('n'); }); /* 아직인 조건이 하나도 없으면 '조건을 채운 것은 없다'고 말하지 않는다 */
  if ((met && now < new Date(S?.until || 0)) || arr(trigs).some((t) => !QUIET.test(String(t.state || t.status || '대기')))) return { cls: 'check', k: '확인 중', h: ['조건을 채운 것이 있어', '확인하고 있습니다.'], p: '확인이 끝나기 전에는 사고팔지 마세요.' };
  if (!(now < new Date(S?.until || 0))) return { cls: 'check', k: '다시 정리하는 중', h: ['새 정리가 나올 때까지', '사고팔지 마세요.'], p: `${S?.after || ''} 아래는 ${md(S?.at)}에 정리한 내용입니다.`.trim() };
  if (states.some((s) => s.kind !== 'ok')) return { cls: 'check', k: '확인할 계좌가 있음', h: ['판단이 바뀌는 계좌가', '있습니다.'], p: '아래에서 표시가 붙은 계좌를 먼저 봐 주세요.' };
  return { cls: '', k: '매매할 일 없음', h: ['지금 사거나 팔', '조건을 채운 것은 없습니다.'], p: S.next || '' };
}
function datesLine(states) {
  const m = {}; for (const s of states) if (s.date) m[s.date] = (m[s.date] || 0) + 1;
  return Object.keys(m).sort().reverse().map((d) => `${md(d)} ${m[d]}개`).join(', ');
}

const axisOf = (S, r) => (r.isCash ? 7 : S.axis?.[r.key] ?? 6);
const axName = (S, i) => (i === 7 ? '현금' : S.axes[i]);
const mixOf = (S, rows) => rows.reduce((m, r) => { m[axisOf(S, r)] += r.weight * 100; return m; }, Array(8).fill(0));
const bar = (S, m) => `<span class="td-bar" role="img" aria-label="${esc(m.map((v, i) => (v >= 0.05 ? `${axName(S, i)} ${v.toFixed(1)}%` : '')).filter(Boolean).join(', '))}">${m.map((v, i) => (v >= 0.05 ? `<i style="flex:${v.toFixed(2)};background:var(--x${i})"></i>` : '')).join('')}</span>`;
const leg = (S, L) => `<p class="td-leg" ${OFF}>${L.map((i) => `<span style="--c:var(--x${i})">${esc(axName(S, i))}</span>`).join('')}</p>`;
const tagc = (t) => `<span class="td-tagc${t === '조심' || t === '괜찮음' ? '' : ' td-w'}" ${OFF}>${esc(t || '')}</span>`;
const MK = { y: ['●', '맞음'], n: ['○', '아직'], q: ['?', '확인 중'] };
const chk = (L) => `<ul class="td-chk" ${OFF}>${arr(L).map(([k, t, v]) => { const m = MK[k] || MK.q; return `<li ${OFF}><span class="td-m td-${MK[k] ? k : 'q'}" role="img" aria-label="${m[1]}">${m[0]}</span><span>${esc(t)}</span><span class="td-v">${esc(v || '')}</span></li>`; }).join('')}</ul>`;
const cap = (t) => `<p class="td-cap" ${OFF}>${t}</p>`;
const dateTag = (s) => (s.date ? `<span class="td-date${s.old >= OLD_DAYS ? ' td-w' : ''}">${md(s.date)} 판단${s.old >= OLD_DAYS ? ` · ${s.old}일 전` : ''}</span>` : '<span class="td-date td-w">판단 없음</span>');
const none = (t) => `<div class="td"><div class="td-box"><h2>${esc(t)}</h2>${cap('메뉴의 판단 전문에서 지난 판단을 볼 수 있습니다.')}</div></div>`;

/** 첫 화면에는 아스트라의 반대와 추천 포트의 갈린 의견을, 나머지는 몇 건인지만 — 전부는 내 계좌에 */
export function frontSplits(accounts, B = BOOK.data) {
  const all = accounts.flatMap((a) => splitsOf(B?.judgments?.[a.id]?.latest, B?.screen).map((x) => ({ ...x, on: `${B?.screen?.accounts?.[a.id]?.name || a.name} · ${x.on}` })));
  const top = []; /* 여러 계좌에 같은 의견이면 계좌 이름만 모아 한 번 보인다 */
  for (const x of all.filter((y) => /아스트라/.test(y.who))) {
    const [n, ...o] = x.on.split(' · '), on = o.join(' · '), same = top.find((y) => y.on === on && y.who === x.who && y.ours === x.ours && y.say === x.say && y.why === x.why);
    if (same) same.names.push(n); else top.push({ ...x, on, names: [n] });
  }
  const dup = all.filter((y) => /아스트라/.test(y.who)).length;
  return { top: [...top.map(({ names, ...x }) => ({ ...x, on: `${names.join('·')} · ${x.on}` })), ...arr(B?.port_split).map((x) => ({ ...x, on: `추천 ${x.port} 포트 · ${x.on}` }))], rest: all.length - dup };
}
export function recScreen({ accounts, rowsOf }) {
  const S = BOOK.data?.screen; if (!S) return none('아직 정리된 추천이 없습니다.');
  const st = accounts.map((a) => accState(a)), mixes = accounts.map((a) => mixOf(S, rowsOf(a.id))), say = sayOfScreen(st), sp = frontSplits(accounts);
  const used = [...Array(8).keys()].filter((i) => mixes.some((m) => m[i] >= 0.05));
  const late = !(Date.now() < new Date(S.until || 0));
  return `<div class="td"><div class="td-rec"><div class="td-grid"><div class="td-col"><div class="td-say${say.cls ? ` td-${say.cls}` : ''}"><small ${OFF}>${esc(say.k)}</small><h1 ${OFF}>${say.h.map((x) => `<span>${esc(x)}</span>`).join(' ')}</h1><p>${esc(say.p)}</p></div>
    <div class="td-box td-grow td-flex"><h2>계좌별로</h2>${cap(`판단한 날: ${esc(datesLine(st))}`)}${leg(S, used)}<div class="td-tiles td-grow">${accounts.map((a, i) => `<button type="button" class="td-tile" data-acc="${esc(a.id)}" ${OFF}><span class="td-t"><b>${esc(S.accounts?.[a.id]?.name || a.name)}</b>${tagc(st[i].tag)}</span>${bar(S, mixes[i])}<span class="td-line">${esc(st[i].line)}</span>${dateTag(st[i])}</button>`).join('')}</div></div></div>
    <div class="td-col">${S.look ? `<div class="td-box td-lookb"><div class="td-t"><span class="td-tagc td-w" ${OFF}>봐 주세요</span><h2>${esc(S.look.a)} ${esc(S.look.h)}</h2></div>${cap(esc(S.look.p))}</div>` : ''}
    <div class="td-box td-grow td-flex"><h2>조건을 기다리는 것</h2><p class="td-cap td-mk" ${OFF}><span>● 맞음</span><span>○ 아직</span><span>? 확인 중</span><span>${late ? '지난 정리 · ' : ''}${esc(S.asof || '')}</span></p><ul class="td-wait td-eq td-grow">${arr(S.wait).map((w) => `<li><div class="td-t"><b>${esc(w.n)}</b><span class="td-cap" ${OFF}>${esc(w.a)}</span></div>${chk(late ? arr(w.c).map(([, t, v]) => ['q', t, v]) : w.c)}</li>`).join('')}</ul></div></div></div>
    ${arr(S.not).length ? `<div class="td-box td-nots"><h2>하지 않는 것</h2><ul class="td-not td-eq">${S.not.map(([a, b]) => `<li><b>${esc(a)}</b>${cap(esc(b))}</li>`).join('')}</ul></div>` : ''}
    ${sp.top.length ? `<div class="td-box td-nots"><h2>의견이 갈린 곳</h2><ul class="sps">${splitHtml(sp.top)}</ul>${sp.rest ? cap(`다른 위원의 반대 의견 ${sp.rest}건은 내 계좌에서 볼 수 있습니다.`) : ''}</div>` : ''}
    ${S.vote ? `<div class="td-box td-slim td-nots"><details><summary>위원들 의견 보기</summary><div class="td-vote">${arr(S.vote.r).map(([a, b]) => `<b>${esc(a)}</b><span>${esc(b.replace(/<\/?b>/g, ''))}</span>`).join('')}</div>${cap(esc(S.vote.when))}</details></div>` : ''}</div></div>`;
}

/** 새로 살 계좌 — 살 종목·주식 수와 사는 날 순서. 숫자는 모두 장부 screen.json의 accounts.<id>.plan에서 온다 */
const num = (v) => Number(v).toLocaleString('en-US');
export function planHtml(p, S) {
  const M = Math.max(...p.rows.map((r) => r.w), 1);
  return `<div class="td-box td-plan"><h2>${esc(p.title)}</h2>
    <ul class="td-own" ${OFF}><li class="td-hd"><span>종목</span><span class="td-tr"></span><span class="td-r">비중</span><span class="td-r">주식 수</span></li>${p.rows.map((r) => `<li><span>${esc(S.names?.[r.t] || r.t)}<small class="money">${r.cap ? `지정가 ${Number(r.cap).toLocaleString('en-US', { minimumFractionDigits: 2 })}달러까지` : `${num(Math.round(r.usd))}달러`}</small></span><span class="td-tr"><i style="width:${(r.w * 100 / M).toFixed(1)}%;background:var(--gtext)"></i></span><b class="td-r">${r.w.toFixed(1)}%</b><b class="td-r">${num(r.n)}주</b></li>`).join('')}</ul>
    ${p.add ? `<p class="td-left" ${OFF}><span>모두 산 뒤</span><span>${esc(p.add)}</span></p>` : ''}<p class="td-left" ${OFF}><span>${esc(p.leftLabel || '사고 남는 돈')}</span><b class="money">${num(Math.round(p.left))}달러</b></p>${cap(esc(p.note))}</div>
    <div class="td-box"><h2>${esc(p.stepTitle)}</h2><ol class="td-steps" ${OFF}>${arr(p.steps).map(([t, x]) => `<li><b>${esc(t)}</b><span>${esc(x)}</span></li>`).join('')}</ol>`;
}
/** 살 종목마다 사는 이유 — 장부 screen.json의 why(28일에 살 종목이 있는 계좌에서만). 네 칸 등급 → 변화·해자·지금·비중 → 반대와 답 → 파는 때 */
export function whyHtml(p, Y, S) {
  const anti = (L) => `<ul class="td-anti">${arr(L).map((x) => `<li><b>${esc(x.q)}</b><em class="${/약함/.test(x.ok) ? 'td-w' : ''}" ${OFF}>${esc(x.ok)}</em><span>${esc(x.a)}</span></li>`).join('')}</ul>`;
  const one = (r) => { const w = Y.tickers?.[r.t]; if (!w) return '';
    return `<section class="td-why"><h3 ${OFF}><span>${esc(S.names?.[r.t] || r.t)}</span><b>${esc(w.w)}%</b></h3><p class="td-grade" ${OFF}>${Object.entries(w.grade).map(([k, v]) => `<span class="td-g${{ 강함: 3, 보통: 2 }[v] || 1}">${esc(k)} <b>${esc(v)}</b></span>`).join('')}</p>
      <dl>${[['어떤 변화인가', w.change], ['왜 이 회사인가', w.moat], ['왜 지금인가', w.now], [`왜 ${w.w}%인가`, w.size]].map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join('')}</dl>
      <h4>반대 의견과 답</h4>${anti(w.anti)}<dl><dt>파는 때</dt><dd>${esc(w.sell)}</dd></dl></section>`; };
  return `<div class="td-whys">${p.rows.map(one).join('')}<section class="td-why"><h3><span>계좌 전체에 대한 반대</span></h3>${anti(Y.all)}</section></div>`;
}
let cur = null;
export const pickAcc = (id) => { cur = id; };
/** 계좌별 판단 — 틀(고르는 줄, 결론, 상자 둘)과 세로 길이는 duel.js의 비교 화면들과 같다. id를 주면 고른 계좌를 바꾸지 않고 그 계좌를 그린다(길이 재기용) */
export function mineScreen({ accounts, rowsOf }, id = null) {
  const S = BOOK.data?.screen; if (!S) return none('아직 정리된 판단이 없습니다.');
  const a = accounts.find((x) => x.id === (id || cur)) || accounts[0]; if (!a) return none('아직 계좌가 없습니다.');
  if (!id) cur = a.id;
  const s = accState(a), rows = rowsOf(a.id), m = mixOf(S, rows), M = Math.max(40, Math.ceil(Math.max(0, ...rows.map((r) => r.weight * 100)) / 10) * 10);
  const nm = (x) => S.accounts?.[x.id]?.name || x.name, sp = splitsOf(BOOK.data?.judgments?.[a.id]?.latest);
  const plan = s.kind === 'ok' && !(a.holdings || []).length ? S.accounts?.[a.id]?.plan : null; /* 기한이 지났거나 새 판단이 나오면 옛 주식 수를 보이지 않는다 */
  const todo = (L) => (L.length ? `<ul class="td-dot">${L.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : '<p>정해진 것이 없습니다.</p>');
  return `<div class="td"><div class="du"><div class="td-pick" role="group" aria-label="계좌">${accounts.map((x) => `<button type="button" data-acc="${esc(x.id)}" aria-pressed="${x.id === a.id}" ${OFF}><b>${esc(nm(x))}</b>${tagc(accState(x).tag)}</button>`).join('')}</div>
    <div class="td-say du-say"><div><small ${OFF}>${[nm(a), s.who].filter(Boolean).map(esc).join(' · ')} · ${dateTag(s)}</small><h1 ${OFF}>${esc(s.now)}</h1></div></div>
    <div class="du-body du-chg">${plan ? planHtml(plan, S) : `<div class="td-box"><h2>보유 종목</h2>
    <ul class="td-own" ${OFF}><li class="td-hd"><span>종목</span><span class="td-tr"></span><span class="td-r">비중</span><span class="td-r">수익률</span></li>${rows.map((r) => `<li><span>${esc(S.names?.[r.key] || r.name)}</span><span class="td-tr"><i style="width:${Math.min(100, r.weight * 1e4 / M).toFixed(1)}%;background:var(--x${axisOf(S, r)})"></i></span><b class="td-r">${(r.weight * 100).toFixed(1)}%</b><span class="td-r ${r.plPct > 0 ? 'td-up' : r.plPct < 0 ? 'td-dn' : ''}">${r.plPct == null ? '–' : `${r.plPct > 0 ? '+' : r.plPct < 0 ? '−' : ''}${Math.abs(r.plPct * 100).toFixed(1)}%`}</span></li>`).join('')}</ul>${cap(`막대가 꽉 차면 ${M}%입니다.<span id="pxAt"></span>`)}</div>
    <div class="td-box"><h2>나눠 담은 곳</h2><div class="td-mix" ${OFF}>${bar(S, m)}<ul>${m.map((v, i) => [v, i]).filter(([v]) => v >= 0.05).sort((x, y) => y[0] - x[0]).map(([v, i]) => `<li style="--c:var(--x${i})"><span>${esc(axName(S, i))}</span><b class="td-r">${v.toFixed(1)}%</b></li>`).join('')}</ul></div>`}
    <div class="td-do" ${plan ? OFF : ''}><div><h3>다음에 할 일</h3>${todo(s.next)}</div><div><h3>하지 않을 일</h3>${todo(s.no)}</div></div>
    ${plan ? '' : cap('다음에 할 일은 조건이 채워지고 확인이 끝난 뒤에 따로 말씀드립니다. 지금 사고팔라는 뜻이 아닙니다.')}</div></div>
    <div class="td-box du-foot${sp.length ? '' : ' du-one'}">${plan && S.why?.tickers ? `<details name="du-foot"><summary>왜 이 종목을 사나 · 이유와 반대, 파는 때</summary>${whyHtml(plan, S.why, S)}</details>` : ''}${sp.length ? `<details name="du-foot"><summary>의견이 갈린 곳 ${sp.length}건 · ${esc([...new Set(sp.map((x) => x.who))].join(', '))}</summary><ul class="sps" ${OFF}>${splitHtml(sp)}</ul></details>` : ''}<button type="button" class="td-more" data-full="${esc(a.id)}">금액과 판단 전문 보기</button></div></div></div>`;
}

/* ------------------------------------------------------------------ 물어보기 */
const G = ['전체', '시장·매크로', '개별종목', '내 포트·규칙'], SEC = ['반도체·AI칩', '빅테크·플랫폼', '소프트웨어', '네트워크·보안', '그 밖'];
const A = { g: 0, s: -1, sel: null, find: '' };
/** 정리한 질문(screen.qa)에 아직 정리 안 된 새 질문을 앞에 붙인다 */
export function askItems(qa, S = BOOK.data?.screen) {
  const known = new Set(arr(S?.qa).flatMap((q) => q.ids || []));
  const t = (x) => { const v = +new Date(x.at); return isNaN(v) ? 0 : v; };
  const fresh = arr(qa).filter((q) => !known.has(q.id)).sort((a, b) => t(b) - t(a)).map((q) => ({
    id: q.id, raw: q, q: q.q || '', a: q.answer ? q.answer.line || q.answer.conclusion || '' : q.status === '대기' ? '답할 차례를 기다리고 있습니다.' : '답을 준비하고 있습니다.', d: t(q) ? kst(t(q)).slice(5).replace('-', '/') : '',
    g: /증시|시장|지수|금리|물가|매크로|환율|데드캣|반등/.test(q.q) ? 1 : /규칙|계좌|포트|비중 조정|기준/.test(q.q) ? 3 : 2, s: [4], fresh: true }));
  return [...fresh, ...arr(S?.qa).map((q) => ({ ...q, id: q.ids?.[0], raws: arr(q.ids).map((i) => arr(qa).find((x) => x.id === i)).filter(Boolean) }))];
}
const hit = (Q) => { const f = A.find.trim().toLowerCase(); return Q.filter((q) => (!A.g || q.g === A.g) && (A.g !== 2 || A.s < 0 || arr(q.s).includes(A.s)) && (!f || `${q.q} ${q.a} ${arr(q.th).flat().join(' ')}`.toLowerCase().includes(f))); };
const listHtml = (Q) => hit(Q).map((q) => `<li><button type="button" ${OFF} data-q="${esc(q.id)}" aria-pressed="${q.id === A.sel}"><b>${esc(q.q)}</b><span class="td-d">${q.old ? '<span class="td-tag td-w">지난 답</span>' : q.fresh ? '<span class="td-tag">새 질문</span>' : ''}<span>${esc(q.d)}</span></span><span class="td-r">${esc(q.a)}${q.th ? ` · 이어진 질문 ${q.th.length}개` : ''}</span></button></li>`).join('') || '<li class="td-empty">찾는 질문이 없습니다. 묶음을 전체로 바꿔 보세요.</li>';
const barHtml = (Q) => G.map((x, i) => `<button type="button" data-g="${i}" aria-pressed="${i === A.g}">${x}<br><small>${i ? Q.filter((q) => q.g === i).length : Q.length}개</small></button>`).join('');
const chipHtml = (Q) => { const L = Q.filter((q) => q.g === 2); return `<button type="button" data-s="-1" aria-pressed="${A.s < 0}">전체 종목 ${L.length}</button>${SEC.map((x, i) => `<button type="button" data-s="${i}" aria-pressed="${i === A.s}">${x} ${L.filter((q) => arr(q.s).includes(i)).length}</button>`).join('')}`; };
function ansHtml(q) {
  if (!q) return '<p>질문을 고르면 답이 여기에 나옵니다.</p>';
  const tags = `<p class="td-tags" ${OFF}>${[G[q.g], ...arr(q.s).map((x) => SEC[x])].filter((x, i) => i === 0 || !q.fresh).map((x) => `<span class="td-tag">${esc(x)}</span>`).join('')}</p>`;
  if (q.fresh) return `${tags}<h2>${esc(q.q)}</h2><div class="td-raw">${answerCard(q.raw)}</div>`;
  return `${tags}<h2>${esc(q.q)}</h2>${cap(`${q.d.replace('/', '월 ')}일에 드린 답입니다.`)}${q.old ? `<p class="td-band">지난 답입니다. ${esc(q.old)}</p>` : ''}<p class="td-verd" ${OFF}>${esc(q.a)}</p><h3>이유</h3><ul class="td-dot">${arr(q.r).map((x) => `<li>${esc(x)}</li>`).join('')}</ul><h3>${q.old ? '지금은' : '답이 바뀌는 때'}</h3><p>${esc(q.n)}</p>${q.th ? `<h3>이어서 물으신 것</h3>${q.th.map(([x, y]) => `<details class="td-th"><summary>${esc(x)}</summary><p>${esc(y)}</p></details>`).join('')}` : ''}${q.raws.length ? `<details class="td-th"><summary>그때 답 전부 보기</summary><div class="td-raw">${q.raws.map((r) => `<p><b>${esc(r.q)}</b></p>${answerCard(r)}`).join('')}</div></details>` : ''}${cap('지금 할 일은 추천 화면이 기준입니다.')}`;
}
/* 12/30 07:10 석스님 "질문에 내가 선택하게 해줘. 단일, 협의체 뭐 이런 류의 버튼" — 고른 것은 다음에도 그대로 */
const MODES = [['one', '빠른 답'], ['council', '여럿이 의논']];
export const askMode = () => { try { return localStorage.getItem('wealth.askMode') === 'one' ? 'one' : 'council'; } catch { return 'council'; } };
let DESK = null; /* {online, server} 지금 답할 길과 컴퓨터가 꺼졌을 때 답할 AI(서버 /api/wealth/desk/state) */
const modeSay = () => { const one = askMode() === 'one';
  if (DESK && !DESK.online) return DESK.server ? `컴퓨터가 꺼져 서버의 ${DESK.server}${one ? '가' : ' 둘이'} 답합니다.` : '컴퓨터가 꺼졌고 서버의 AI도 막혀 있습니다. 물어보시면 풀리는 대로 답합니다.';
  return one ? 'AI 하나가 답해 더 빨리 끝납니다.' : '오퍼스, 아스트라, 네온이 따로 보고 하나로 모읍니다. 더 오래 걸립니다.'; };
const modeHtml = () => `<div class="td-mode" id="tdM" role="group" aria-label="답하는 방식">${MODES.map(([k, n]) => `<button type="button" data-m="${k}" aria-pressed="${k === askMode()}">${n}</button>`).join('')}</div><p class="td-cap" id="tdMs" aria-live="polite">${modeSay()}</p>`;
export function askScreen(qa) {
  const Q = askItems(qa), wide = innerWidth > 900;
  if (!Q.some((q) => q.id === A.sel)) A.sel = wide || Q[0]?.fresh ? Q[0]?.id ?? null : null;
  return `<div class="td"><div class="td-qa"><div class="td-box"><form class="td-ask" id="askF"><input name="t" maxlength="2000" autocomplete="off" aria-label="질문" placeholder="예: 이 종목 지금 더 사도 될까?"><button class="td-go" type="submit">묻기</button></form>${modeHtml()}<div class="td-tabs3" id="tdG" ${OFF}>${barHtml(Q)}</div><div class="td-chips" id="tdS" ${OFF}${A.g === 2 ? '' : ' hidden'}>${chipHtml(Q)}</div><input class="td-find" id="tdF" type="search" value="${esc(A.find)}" aria-label="지난 질문 찾기" placeholder="지난 질문 찾기 (종목이나 낱말)"><ul class="td-list" id="tdQ">${listHtml(Q)}</ul></div><article class="td-box td-ans" id="tdA" aria-live="polite">${ansHtml(Q.find((q) => q.id === A.sel))}</article></div></div>`;
}
export const showAsk = (id) => { A.sel = id; A.g = 0; A.s = -1; A.find = ''; };
export function bindAsk(box, qa) {
  const Q = askItems(qa);
  const list = () => { $('#tdQ', box).innerHTML = listHtml(Q); };
  const ans = () => { $('#tdA', box).innerHTML = ansHtml(Q.find((q) => q.id === A.sel)); };
  const redo = () => { $('#tdG', box).innerHTML = barHtml(Q); $('#tdS', box).hidden = A.g !== 2; $('#tdS', box).innerHTML = chipHtml(Q); const L = hit(Q); if (innerWidth > 900 && L.length && !L.some((q) => q.id === A.sel)) { A.sel = L[0].id; ans(); } list(); };
  $('.td-qa', box).addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
    if (d.m) { try { localStorage.setItem('wealth.askMode', d.m); } catch { /* 저장이 막힌 창 */ } for (const x of box.querySelectorAll('#tdM button')) x.setAttribute('aria-pressed', x.dataset.m === d.m); $('#tdMs', box).textContent = modeSay(); }
    else if (d.g) { A.g = +d.g; A.s = -1; redo(); } else if (d.s) { A.s = +d.s; redo(); }
    else if (d.q) { A.sel = d.q; const y = $('#tdQ', box).scrollTop; list(); $('#tdQ', box).scrollTop = y; ans(); $('#tdA', box).scrollTop = 0; if (innerWidth <= 900) $('#tdA', box).scrollIntoView({ behavior: 'smooth' }); }
  });
  if (!DESK || Date.now() - DESK.t > 6e4) { DESK = { ...(DESK || { online: true }), t: Date.now() };
    fetch('/api/wealth/desk/state', { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).then((j) => { if (!j) return; DESK = { online: !!j.online, server: j.server || '', t: Date.now() }; const el = $('#tdMs'); if (el) el.textContent = modeSay(); }).catch(() => {}); }
  $('#tdF', box).oninput = (e) => { A.find = e.target.value; redo(); };
}
