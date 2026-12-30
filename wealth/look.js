/* 자산관리사 다섯 화면의 문 — app.js가 부르는 곳은 renderLook 하나다. 그리기 look/view.js, 자료 look/data.js, 셈 look/calc.js, 모양 look/look.css.
   그림자 뿌리에 그려 앱의 다른 모양과 섞이지 않는다. 사라는 안내를 낼지는 pb.js의 orderOf·sayToday·splitsFrom이 정한다. */
import { BOOK, latestEdit } from './book.js?v=20261231f';
import { orderOf, sayToday, splitsFrom } from './pb.js?v=20261231f';
import { loadCos } from './colink.js?v=20261211b';
import { collect, loadPx, loadPorts, loadCosSrc } from './look/data.js?v=7';
import { screen } from './look/view.js?v=20261231f';

const TAB = { today: 'today', acc: 'account', why: 'advice', goal: 'goal', perf: 'score' }, BACK = Object.fromEntries(Object.entries(TAB).map(([a, b]) => [b, a]));
let host = null, S = null, C = null, px = null, ports = null, cos = null, src = null, want = '', at = null; /* at = 보던 계좌. 주문 순서를 보고 돌아와도 그 계좌 그대로 */
const idsOf = () => [...new Set(C.accounts.flatMap((a) => (a.holdings || []).filter((h) => +h.qty).map((h) => h.key)).concat(Object.values(BOOK.data?.look?.acc || {}).flatMap((t) => (t.try?.s || []).map((s) => s.id)), Object.values(BOOK.data?.perf?.acct?.accounts || {}).flatMap((x) => (x.rec?.rows || []).filter((r) => r.w > 0).map((r) => r.t))))];
const feed = () => S.take(collect(C, BOOK.data, px, ports, Date.now(), src), px, cos);
const again = () => { if (S && host?.isConnected) { feed(); S.tick(); } };
/* 시세·모델 포트·기업 이름표는 화면을 먼저 그린 뒤에 받는다 */
function fetchMore() {
  const ids = idsOf(), k = ids.slice().sort().join();
  if (k !== want) { want = k; loadPx(ids).then((p) => { px = p; if (!p) want = ''; again(); }).catch(() => { want = ''; }); }
  if (!ports) loadPorts().then((p) => { ports = p; again(); });
  if (!src) loadCosSrc().then((s) => { src = s; again(); });
  if (!cos) loadCos().then((m) => { if (m) { cos = new Set(m.values()); again(); } });
}
const css = (u) => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL(u, import.meta.url).href; return l; };
export function renderLook(main, tab, ctx, fresh) {
  C = ctx;
  if (!host || !main.contains(host)) {
    main.textContent = ''; host = document.createElement('div'); host.id = 'look'; host.dataset.textfit = 'off'; main.append(host);
    const r = host.attachShadow({ mode: 'open' }), l = css('look/look.css?v=20261231f'), w = document.createElement('div');
    w.className = 'app'; w.id = 'pb'; w.innerHTML = '<main id="main"></main>'; const d = document.createElement('dialog'); d.id = 'src'; r.append(l, w, d);
    S = screen(r, { edit: body => C.edit(body), latestEdit, search: q => C.search(q), rowsOf: id => C.rowsOf(id),
      go: (t) => C.go(BACK[t]), order: (id) => { at = id || S.st.a; C.old('order', id); }, reason: (id) => { at = id; C.old('reason', id); }, orderOf: (a) => orderOf(a, BOOK.data, Date.now()), say: () => sayToday(C.accounts, BOOK.data, Date.now()),
      splits: (a) => splitsFrom(BOOK.data?.perf?.acct?.accounts?.[a.id]?.rec, BOOK.data?.judgments?.[a.id]?.latest, BOOK.data?.screen), now: () => Date.now(), hidden: () => C.hidden(), hide: (v) => C.hide(v) });
    feed(); w.style.visibility = 'hidden'; const on = () => { w.style.visibility = ''; S.fit(); }; l.onload = on; l.onerror = on;
    S.show(TAB[tab], at);
  } else { feed(); if (fresh) S.show(TAB[tab]); else S.tick(); }
  fetchMore();
}
/* 고치기를 바로 연다. id가 없으면 보던 계좌 */
export function openEdit(id) { S?.edit(id); }
export const editing = () => !!S?.busy();
