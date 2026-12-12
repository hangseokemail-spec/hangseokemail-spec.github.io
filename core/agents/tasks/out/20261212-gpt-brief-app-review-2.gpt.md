<!-- 일감 20261212-gpt-brief-app-review-2 · gpt · 모델 codex · 2026-12-12T21:27:17+09:00 → 2026-12-12T21:32:00+09:00 -->
# 브리프 app.js·hot.js 검토 + BB.cut 경쟁 조건

# 석스 브리프 코드 검토

## ① 판단 요약

- **high** — 앞 탭의 요청이 늦게 끝나면 호수·지난 호 선택·공용 `BB.cut`을 덮을 수 있다. 경로마다 번호를 올리고, 비동기 작업이 끝난 뒤 화면과 공용 상태를 쓰기 직전에 확인한다.
- **mid** — 목록 요청이 중복되고 실패한 목록이 세션에 남는다. 잘못된 날짜와 빈 판·기준일을 걸러 내고, 판·스크립트·잠금 화면을 읽다가 실패하면 해당 화면에 알린다.
- **low** — 핫이슈의 빈 요약이 옛 본문을 가리고, 아래쪽 요약에만 있는 숫자가 격자 숫자 선택을 바꾼다. 표시할 문장을 기준으로 숫자 중복을 검사하고, 요약이 비면 옛 본문을 연다.

## ② 적용 패치

### `brief/app.js`

**high** — `Front`·`Brief`·`핫이슈`의 호수·선택 메뉴와 `Front`·`Brief`·`Desk`·`실적`의 `BB.cut`에 같은 경로 확인을 적용한다. 새 경로를 시작할 때 남아 있는 `cut`과 `snapTurn`을 초기화한다. `Desk`는 `loadKR()`까지 끝난 뒤 `cut`을 설정한다. 풍향계는 공유 화면이 준비된 뒤에도 요청한 칸이 여전히 보이는지 확인한다.

**mid** — 지난 호 목록의 진행 중인 요청을 공유하고, 실패하면 다음 호출에서 다시 읽는다. 존재하지 않는 달력 날짜를 거부하고, 날짜가 명시된 `Desk`·`실적`에서 종가 기준일이 없으면 화면을 멈춘다. 활성 경로에서 처리되지 않은 오류는 한국어 안내와 콘솔 기록을 남긴다. 잠금 자료가 없을 때 칸을 숨기는 동작은 원문의 주석에 따른다.

`w1.js`와 Chart·Lens·Port·ETF 모듈은 받은 본문에 구현이 없다. 패치는 오래된 호출의 **진입**과 호출 이후 `app.js`의 작업을 막는다. 이미 진입한 모듈 내부가 `await` 뒤 직접 화면이나 공용 상태를 쓰는지는 확인할 수 없다. `Desk`의 `deskAfter`도 같은 확인이 필요하다.

```diff
diff --git a/brief/app.js b/brief/app.js
--- a/brief/app.js
+++ b/brief/app.js
@@ -8,8 +8,15 @@
 const WIN = {macro: '거시', policy: '정책', geo: '지정학', energy: '에너지', consumer: '소비', bio: '바이오', china: '중국', eujp: '유럽·일본'};
 const VIEWS = ['front', 'hot', 'brief', 'desk', 'earn', 'etf', 'lens', 'flow', 'chart', 'port'];  // 12/12 14:18·14:50 석스님 단순화: 탭마다 한 쪽, 핫이슈·실적·ETF 탭 독립(계획서 core/council/2026-12-12-brief-simplify/final.md)  // 12/11 17:42 석스님: 자산관리사 추천 포트를 Port 탭으로(잠김 — 장부 API)  // 12/9 석스님 25번: Desk를 Brief 옆으로  // 12/8 19:05 석스님 "멋진 말로 탭하나" — Lens(리포트로 세상을 보는 눈)  // 12/8 구성 개편: Models 탭 → Desk, 12:43 석스님 A안: Wind 탭을 풀어 Brief(풍향계)·Flow(심리·유동성)·Desk(미국 증시 현황)·Chart(산업 풍향계)로
 const boards = () => need('desk.js?v=30').then(() => window.BRIEF_BOARDS ? window.BRIEF_BOARDS.load().then(() => window.BRIEF_BOARDS) : null).catch(() => null);
-const wdk = s => { if (!s) return ''; const d = new Date(String(s).slice(0, 10) + 'T12:00:00'); return `${d.getMonth() + 1}월 ${d.getDate()}일(${'일월화수목금토'[d.getDay()]})`; };
+function validDay(s) {
+  if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
+  const d = new Date(s + 'T00:00:00Z');
+  return Number.isFinite(d.getTime()) && d.toISOString().slice(0, 10) === s;
+}
+const dayOf = s => String(s ?? '').slice(0, 10);
+const wdk = s => { const day = dayOf(s); if (!validDay(day)) return ''; const d = new Date(day + 'T00:00:00Z'); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일(${'일월화수목금토'[d.getUTCDay()]})`; };
 const edDate = e => e && (e.edition || e.ed || e.date);
+const readFail = date => failBox(date ? `${sdate(date)} 판을 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.` : '오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.');
 
 /* ---------- 지난 호 목록 ---------- */
 function normIndex(x) {
@@ -16,16 +23,21 @@
   if (!x) return null;
   let list = Array.isArray(x) ? x : x.list || x.editions || x.issues || [];
-  list = list.map(it => typeof it === 'string' ? {edition: it} : Object.assign({}, it, {edition: edDate(it)})).filter(it => it.edition);
-  list.sort((a, b) => a.edition < b.edition ? 1 : -1);
-  return {latest: x.latest || (list[0] || {}).edition, list};
+  if (!Array.isArray(list)) list = [];
+  list = list.map(it => typeof it === 'string' ? {edition: it} : Object.assign({}, it, {edition: edDate(it)})).filter(it => validDay(it.edition));
+  list.sort((a, b) => b.edition.localeCompare(a.edition));
+  const latest = validDay(x.latest) ? x.latest : list[0]?.edition;
+  if (latest && !list.some(it => it.edition === latest)) list.unshift({edition: latest});
+  return {latest, list};
 }
+let indexPending;
 async function loadIndex() {
-  if ('bidx' in D) return D.bidx;
-  D.bidx = normIndex(await get(ED_DIR + 'index.json').catch(() => null));
-  if (!D.bidx || !D.bidx.latest) {  // 목록이 아직 없으면 가판대 카드 파일에서 최신 날짜를 얻는다
+  if (D.bidx?.latest) return D.bidx;
+  if (!indexPending) indexPending = (async () => {
+    const I = normIndex(await get(ED_DIR + 'index.json').catch(() => null));
+    if (I?.latest) return D.bidx = I;
     const h = await get('../core/brief/hub.json').catch(() => null);
-    if (h && (h.date || h.key)) D.bidx = {latest: h.date || h.key, list: [{edition: h.date || h.key, no: h.no}]};
-  }
-  return D.bidx;
+    const latest = [h?.date, h?.key].find(validDay);
+    return latest ? {latest, list: [{edition: latest, no: h.no}]} : null;
+  })().finally(() => { indexPending = null; });
+  return indexPending;
 }
 function archFill(cur) {
   const el = $('#arch'), I = D.bidx; if (!el || !I || !I.list.length) return;
@@ -33,7 +45,7 @@
   el.innerHTML = I.list.map(it => `<option value="${esc(it.edition)}" ${it.edition === cur ? 'selected' : ''}>${it.no ? `제${esc(it.no)}호 · ` : ''}${sdate(it.edition)}</option>`).join('');
 }
-$('#arch').onchange = ev => { const v = (location.hash.replace(/^#/, '').split('/')[0]) || 'front'; location.hash = (['brief', 'lens', 'hot', 'desk', 'earn'].includes(v) ? v + '/' : 'front/') + ev.target.value; scrollTo(0, 0); };   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호
+$('#arch').onchange = ev => { const v = document.querySelector('.view.on')?.id.slice(2); if (!validDay(ev.target.value)) return; location.hash = (['brief', 'lens', 'hot', 'desk', 'earn', 'flow'].includes(v) ? v + '/' : 'front/') + ev.target.value; scrollTo(0, 0); };   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호
 
 /* ---------- 판 읽기 ---------- */
 D.ed = {};
@@ -43,14 +55,18 @@
   if (file) { D.ed._file = D.ed._file || prep(await get(file)); return D.ed._file; }
   if (!date) { const I = await loadIndex(); date = I && I.latest; }
-  if (!date) throw new Error('판 없음');
+  if (!validDay(date)) throw new Error('판 날짜 없음');
   return D.ed[date] = D.ed[date] || prep(await get(ED_DIR + date + '.json'));
 }
 // 글 속에 ⟦…⟧ 토큰이 남은 판(대기판·시험 판)은 로컬 흉내 numfill로 잠근 판 모양을 만든다(계약 2절)
-const prep = e => { if (e && e.gloss) addGloss(e.gloss); return JSON.stringify(e).includes('⟦') ? mockFill(e) : e; };
+const prep = e => {
+  if (!e || typeof e !== 'object' || !validDay(dayOf(edDate(e)))) throw new Error('판 날짜 없음');
+  return JSON.stringify(e).includes('⟦') ? mockFill(e) : e;
+};
 function head(e) {
-  const d = edDate(e), sat = new Date(String(d).slice(0, 10) + 'T12:00:00').getDay() === 6;
+  const d = edDate(e), sat = new Date(dayOf(d) + 'T00:00:00Z').getUTCDay() === 6;
+  const asof = dayOf(e.asof);
   $('#edno').textContent = e.no ? ` 제${e.no}호` : '';
   const rev = (e.revisions || []).slice(-1)[0];
   const pa = String(e.published_at || e.publishedAt || ''), pub = (/T(\d{2}:\d{2})/.exec(pa) || [])[1] || '';
   const test = e.sample || e.rehearsal ? `<p class="bf-test">시험 판 — 문장은 자리 채움이고 숫자는 잠글 때 들어간다${e._mock ? `(숫자 자리 ${e._mock}곳)` : ''}</p>` : '';
-  return `${test}<p class="dateline bf-date"><b>${e.no ? `제${esc(e.no)}호` : ''}${sat ? ' · 토요판' : ''}</b>${e.no || sat ? ' · ' : ''}${wdk(d)} · 미국 ${sdate(e.asof)} 종가까지${pub && (e.late || pub !== '08:30') ? ` · ${esc(pub)} 공개` : ''}${rev ? ` <span class="bf-rev" title="${esc(rev.what || '')}">수정판 ${esc(rev.at || '')}</span>` : ''}</p>`;
+  return `${test}<p class="dateline bf-date"><b>${e.no ? `제${esc(e.no)}호` : ''}${sat ? ' · 토요판' : ''}</b>${e.no || sat ? ' · ' : ''}${wdk(d)} · ${validDay(asof) ? `미국 ${sdate(asof)} 종가까지` : '미국 종가 기준일 없음'}${pub && (e.late || pub !== '08:30') ? ` · ${esc(pub)} 공개` : ''}${rev ? ` <span class="bf-rev" title="${esc(rev.what || '')}">수정판 ${esc(rev.at || '')}</span>` : ''}</p>`;
 }
 const failBox = msg => `<div class="empty">${msg}</div>`;
 
@@ -61,7 +77,7 @@
   const off = h.off_axis ?? !ax.length;
   const chips = (off ? `<span class="bf-chip win">창문${h.window && WIN[h.window] ? ' · ' + WIN[h.window] : ''}</span>` : '') + ax.map(a => `<span class="bf-chip ax-${esc(a)}">${esc(AX[a] || a)}</span>`).join('') + (h.conf != null && h.conf !== '' ? `<span class="bf-chip conf">확신 ${esc(h.conf)}<button class="term bf-i" type="button" data-k="확신" aria-label="확신 뜻">ⓘ</button></span>` : '');
   if (h.conf == null || h.conf === '') console.warn('[브리프] 핫이슈 확신 숫자 빠짐:', h.rank || i + 1, h.title || '');  // 12/9 석스님 5번 — 검사(RUN-judge)에서 막혀야 하는 칸
-  const nr = (h.numrow || []).map(c => typeof c === 'string' ? {label: c, tok: `{{${c}}}`} : c);
+  const nr = (Array.isArray(h.numrow) ? h.numrow : []).filter(Boolean).map(c => typeof c === 'string' ? {label: c, tok: `{{${c}}}`} : c);
   // 12/9 석스님 2번: 출처(src) 표시는 뺀다 — 자료(판 json)는 그대로
   return `<details class="bf-hot" ${i < 3 ? 'open' : ''}>
     <summary><span class="rk">${esc(h.rank || i + 1)}</span><h3>${esc(h.title || '')}</h3><span class="chips">${chips}</span></summary>
@@ -114,17 +130,19 @@
     ${ax.length ? `<p class="ln">관심 업종 자리 · ${ax.map(a => `${esc(a.label)} ${esc(a.rank)}위${a.review ? ' <b class="dn">점검</b>' : ''}`).join(' · ')} <small>(무리 ${esc(S.groups_n || '')}개 중)</small></p>` : ''}
   </div></div>`;
 }
-async function showFront(date) {
+async function showFront(date, active) {
   const el = $('#v-front');
-  let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
-  D.cur = edDate(e); archFill(D.cur);
+  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
   const F = e.front || {}, N = e.nums || {}, M = F.meaning || {}, H = F.hot || [], S = F.street || [], C = F.contra, wide = innerWidth > 640;
   const axes = M.axes || {}, axList = Array.isArray(axes) ? axes.map(a => [a.axis, a.text]) : Object.entries(axes);
   const fork = M.fork, BB = await boards();
+  if (!active()) return;
+  if (e.gloss) addGloss(e.gloss);
+  D.cur = dayOf(edDate(e)); archFill(D.cur);
   // 12/11 외부 검수(GPT): 표지에 '1/15까지'라고 쓰고 '다음 판에 채점'이라 적었다 — 채점은 만기(check.by)에만, 다음 판은 중간 점검
   const fpred = fork && fork.pid ? [].concat(F.preds || [], (e.brief || {}).preds || []).find(p => p && p.id === fork.pid) : null;
   const fby = fork && (fork.by || (fpred && fpred.check && fpred.check.by));
   // 12/11 석스님 검수(본문·숫자표 숫자 대조): Front 숫자 10칸은 오늘 판도 본문과 같은 기준일(미국 종가일)까지만 — 원자재처럼 밤사이 더 쌓인 계열이 본문 숫자와 엇갈리지 않게
-  if (BB) BB.cut = e && e.asof ? String(e.asof).slice(0, 10) : '';
+  const asof = dayOf(e.asof), cal = BB && validDay(asof);
+  if (cal) BB.cut = asof;
   // 12/12 석스님 단순화: Front = 이번 주 볼 것(맨 위) → 총평(오늘의 의미 그대로 — "10% 이상 줄이지 마", 이 칸만 스크롤).
   // 숫자 10칸은 Desk, 핫이슈·반대로 보면은 핫이슈 탭, 대장 업종은 Desk, 오늘의 논쟁·사건 확률은 뺌, 실적은 실적 탭.
@@ -134,5 +152,5 @@
   const forkHtml = fork && fork.text ? `<div class="fr-fork"><b>내일 갈림길</b><span data-g>${fillNums(fork.text, N)}</span>${fby ? `<span class="by">${fby > String(D.cur || '').slice(0, 10) ? '다음 판부터 중간 점검 · ' : ''}${sdate(fby)} 종가로 채점</span>` : fork.pid ? '<span class="by">만기에 채점</span>' : ''}</div>` : '';
   el.innerHTML = `${head(e)}<div class="fr-wrap">
-    <div class="fr-cal">${BB ? BB.cal(F.cal_look || {}, {compact: true}) : '<p class="note">이번 주 일정을 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>'}</div>
+    <div class="fr-cal">${cal ? BB.cal(F.cal_look || {}, {compact: true}) : '<p class="note">이번 주 일정을 읽지 못했습니다.</p>'}</div>
     <section class="fr-tp" aria-label="총평">
       <div class="fr-tl">
@@ -148,7 +166,7 @@
     v.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); v.click(); } };
     v.onclick = ev => { ev.stopPropagation(); const o = v.classList.contains('open'); el.querySelectorAll('.fr-cal .ev.open').forEach(x => x.classList.remove('open')); if (!o) v.classList.add('open'); }; });
   el.onclick = () => el.querySelectorAll('.fr-cal .ev.open').forEach(x => x.classList.remove('open'));
-  if (!D.threads && el.querySelector('.bf-thr')) get('../core/data/threads.json').then(x => { D.threads = {}; (x.threads || []).forEach(t => D.threads[t.id] = t); el.querySelectorAll('.bf-thr').forEach(s => s.textContent = threadName(s.dataset.thr)); }).catch(() => {});
+  if (!D.threads && el.querySelector('.bf-thr')) get('../core/data/threads.json').then(x => { if (!active()) return; D.threads = {}; (x.threads || []).forEach(t => D.threads[t.id] = t); el.querySelectorAll('.bf-thr').forEach(s => s.textContent = threadName(s.dataset.thr)); }).catch(err => console.warn('[브리프] 흐름 이름을 읽지 못했습니다.', err));
 }
 
 /* ---------- 지난 호 표시 (12/11 외부 검수 2번: 지난 호에 최신 풍향계·맥박이 섞였다) ----------
@@ -156,11 +174,11 @@
    그래서 지난 호에서는 그 판 기준일의 풍향계 점수(wind.json)와 맥박(판 snap.turn, 12/12판부터)을 띠로 먼저 보이고 '지금 데이터'라고 적는다. */
 async function isPast(date) { if (!date) return false; const I = await loadIndex().catch(() => null); return !!(I && I.latest && date < I.latest); }
 async function pastBand(e) {
-  const d = String(e.asof || '').slice(0, 10); let w = null, now = '';
+  const d = dayOf(e.asof); let w = null;
   if (e.snap && e.snap.wind) w = e.snap.wind.w;
-  try { const W = await get('/seoks/data/wind.json'), D0 = W.dates || [], i = D0.lastIndexOf(D0.filter(x => x <= d).pop());
-    if (i >= 0 && w == null) w = (Array.isArray(W.w) ? W.w : [])[i]; now = D0[D0.length - 1] || ''; } catch (err) {}
+  if (w == null || w === '') try { const W = await get('/seoks/data/wind.json'), D0 = W.dates || [], i = D0.lastIndexOf(d);
+    if (i >= 0) w = (Array.isArray(W.w) ? W.w : [])[i]; } catch (err) { console.warn('[브리프] 지난 호 풍향계 점수를 읽지 못했습니다.', err); }
   const t = e.snap && e.snap.turn;
-  return `<p class="bf-past"><b>지난 호를 보는 중</b>${e.no ? `제${esc(e.no)}호 · ` : ''}미국 ${sdate(d)} 종가 기준 판이다. ${w != null ? `그날 풍향계 ${fmt(w, 1)}점. ` : ''}${t ? `맥박(꼭지 점수)은 그 판 값 ${fmt(t.top_score, 0)}점(${esc(t.top_band || '')}). ` : ''}아래 풍향계·사분면·업종·심리·유동성 화면은 그날(미국 ${sdate(d)}) 값이다. ${t ? '' : '이 판에는 맥박 값이 저장돼 있지 않아 비워 뒀다. '}'자세히' 겹창만 풍향계 앱 그대로라 지금 데이터다.</p>`;   // 12/12 19:32 석스님 "지난 호는 그때 당시 값으로"
+  return `<p class="bf-past"><b>지난 호를 보는 중</b>${e.no ? `제${esc(e.no)}호 · ` : ''}미국 ${sdate(d)} 종가 기준 판이다. ${w != null && w !== '' ? `그날 풍향계 ${fmt(w, 1)}점. ` : '그날 풍향계 점수 없음. '}${t && t.top_score != null && t.top_score !== '' ? `그날 맥박 ${fmt(t.top_score, 0)}점${t.top_band ? `(${esc(t.top_band)})` : ''}. ` : '그날 맥박 점수 없음. '}풍향계 앱 화면에는 최신 자료가 나온다.</p>`;   // 12/12 19:32 석스님 "지난 호는 그때 당시 값으로"
 }
 
@@ -176,18 +194,27 @@
   if (bsub === 'wind') windIn($('#slot-brief'), 'wind', 'brief');
   if (bsub === 'ind') windIn($('#slot-ind'), 'ind', 'brief-ind');
 }
-async function showBrief(date, sub) {
+async function showBrief(date, sub, active) {
   const el = $('#v-brief');
   // 12/12 단순화: 증시 풍향계·산업 풍향계·맥박을 한 쪽(w1.js). 실패하면 옛 화면.
-  try { await need('w1.js?v=4'); if (window.BRIEF_W1 && window.BRIEF_W1.brief) { const done = await window.BRIEF_W1.brief(el, date, sub); if (done !== false) return; } } catch (err) { console.warn('[브리프] w1 brief', err); }
-  let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
-  D.cur = edDate(e); archFill(D.cur);
+  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
+  if (!active()) return;
+  const asof = dayOf(e.asof);
+  if (date && !validDay(asof)) { el.innerHTML = failBox('이 판에는 미국 종가 기준일이 없습니다.'); return; }
+  try {
+    await need('w1.js?v=4');
+    if (!active()) return;
+    if (e.gloss) addGloss(e.gloss);
+    if (window.BRIEF_W1 && window.BRIEF_W1.brief) { const done = await window.BRIEF_W1.brief(el, date, sub); if (done !== false) return; }
+  } catch (err) { console.warn('[브리프] w1 brief', err); }
+  if (!active()) return;
   const B = e.brief || {}, R = B.regime || B.phase || {}, N = e.nums || {}, BB = await boards();
-  if (BB) BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';   // 지난 판이면 그림도 그 판 기준일까지(desk.js ser)
   const past = await isPast(date);
+  const PB = date ? await pastBand(e) : '';
+  if (!active()) return;
+  D.cur = dayOf(edDate(e)); archFill(D.cur);
+  if (BB) BB.cut = date ? asof : '';   // 판을 고르면 그림도 그 판 기준일까지(desk.js ser)
   if (BB) BB.snapTurn = past && e.snap && e.snap.turn ? e.snap.turn : null;
-  const PB = past ? await pastBand(e) : '';
   const Y = B.yesterday, sig = B.signals || [], noi = B.noise || [];
   el.innerHTML = `${head(e)}
     <section class="bf-reg nodial">
@@ -211,17 +238,23 @@
     <div id="bf-lock"></div></div>
     <p class="note bf-foot">${['규칙값', '코드판'].includes(B.by) ? '오늘은 판단이 빠져 숫자 칸만 실었다. ' : B.fallback || B.by === '편집장 대체' ? '오늘 판단은 편집장이 대신 정리했다. ' : ''}<b>Brief</b>는 지금 시장이 어디에 있고 무엇이 바뀌면 생각을 고칠지. 오늘 일어난 일과 그 뜻은 <a href="#front">Front</a>, 심리·유동성 지표는 <a href="#flow">Flow</a>, 종목은 <a href="#chart">Chart</a>.</p>`;
   gloss(el); if (BB) { BB.bind(el); BB.secBind(el); }
-  el.querySelectorAll('[data-bs]').forEach(b => b.onclick = () => { history.replaceState(null, '', '#brief/' + b.dataset.bs); briefSub(el, b.dataset.bs); });
+  el.querySelectorAll('[data-bs]').forEach(b => b.onclick = () => { if (!date) history.replaceState(null, '', '#brief/' + b.dataset.bs); briefSub(el, b.dataset.bs); });
   briefSub(el, sub || bsub);
-  if (B.locked_seat) lockSlot(D.cur, B.locked_seat.vault);
+  if (B.locked_seat) lockSlot(D.cur, B.locked_seat.vault, active);
 }
 // 보유 잠금 칸 — 암호문(core/brief/vault/<판>.json)이 있을 때만 단추를 보인다. 없으면 아무것도 그리지 않는다(안내 문구 없음)
-async function lockSlot(ed, path) {
+async function lockSlot(ed, path, active) {
   const box = $('#bf-lock'); if (!box || !ed) return;
-  const v = await get(path ? '../' + String(path).replace(/^\/+/, '') : VAULT_DIR + ed + '.json').catch(() => null);
-  if (!v || !v.ct) return;
-  await need('lock.js?v=1');
-  if (window.BRIEF_LOCK) window.BRIEF_LOCK.mount(box, v);
+  try {
+    const v = await get(path ? '../' + String(path).replace(/^\/+/, '') : VAULT_DIR + ed + '.json');
+    if (!active() || !box.isConnected || !v || !v.ct) return;
+    await need('lock.js?v=1');
+    if (!active() || !box.isConnected) return;
+    if (!window.BRIEF_LOCK) throw new Error('잠금 화면 없음');
+    window.BRIEF_LOCK.mount(box, v);
+  } catch (err) {
+    console.warn('[브리프] 잠금 칸을 열지 못했습니다.', err);
+  }
 }
 
 /* ---------- 늦은 탭: 처음 누를 때 스크립트를 넣는다 ---------- */
@@ -237,8 +270,10 @@
     const word = (window.WIND_ZONE || (x => x))(zone.name || ''), tr = (t && t.turn) || {};
     window.WIND_FACT = `지금 <b>${esc(word)}</b> 구간(${fmt(score)}점${POS3Y(p3) ? ', ' + POS3Y(p3) : ''}) — 과거 3년 이 구간이던 ${fmt(zs.n || 0, 0)}일 뒤 석 달 S&amp;P 500은 평균 <b class="${cls(zs.mean)}">${pct(zs.mean)}</b>, 오른 비율 <b>${fmt(zs.win, 0)}%</b> · 꼭지 점수 ${fmt(tr.top_score)} ${esc(tr.top_band || '')}`;
-  } catch (err) {}
+  } catch (err) { console.warn('[브리프] 풍향계 설명을 읽지 못했습니다.', err); }
 }
+let windRequest = 0;
 async function windIn(slot, t, g) {
   if (!slot) return;
+  const request = ++windRequest, hash = location.hash;
   if (!windHost) { windHost = document.createElement('div'); windHost.className = 'wwrap'; windHost.innerHTML = '<div id="wind-app"></div>'; }
@@ -250,17 +285,23 @@
     await WIND.mount(windHost.querySelector('#wind-app'));
     for (let i = 0; i < 80 && !windHost.querySelector('.wtab.on'); i++) await new Promise(r => setTimeout(r, 100));
-  })().catch(() => { windHost.innerHTML = failBox('풍향계 화면을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.'); });
+  })().catch(err => {
+    console.warn('[브리프] 풍향계 화면을 열지 못했습니다.', err);
+    windHost.innerHTML = failBox('풍향계 화면을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.');
+    windReady = null;
+  });
   await windReady;
+  if (request !== windRequest || hash !== location.hash || !slot.isConnected || !slot.closest('.view.on') || slot.closest('[hidden]')) return;
   const cur = windHost.querySelector('.wtab.on'), b = windHost.querySelector(`.wtab[data-t="${t}"]`);
   if (b && (!cur || cur.dataset.t !== t)) b.click();
 }
 window.windIn = windIn;
-async function showFlow() {
+async function showFlow(date, active) {
   const el = $('#v-flow');
   // 12/12 단순화: 심리·유동성 한 쪽(w1.js). 실패하면 옛 화면.
-  try { await need('w1.js?v=4'); if (window.BRIEF_W1 && window.BRIEF_W1.flow) { const done = await window.BRIEF_W1.flow(el, (location.hash.match(/^#flow\/(\d{4}-\d{2}-\d{2})/) || [])[1]); if (done !== false) return; } } catch (err) { console.warn('[브리프] w1 flow', err); }
-  if (!el.dataset.done) { el.dataset.done = 1;
+  try { await need('w1.js?v=4'); if (!active()) return; if (window.BRIEF_W1 && window.BRIEF_W1.flow) { const done = await window.BRIEF_W1.flow(el, date); if (done !== false) return; } } catch (err) { console.warn('[브리프] w1 flow', err); }
+  if (!active()) return;
+  if (date) { el.innerHTML = failBox('이 판의 심리·유동성 화면을 불러오지 못했습니다.'); return; }
+  if (!el.querySelector('#slot-flow')) {
     el.innerHTML = `<div id="slot-flow" class="bf-wslot"></div>`; }
   const cur = windHost && windHost.querySelector('.wtab.on');
   windIn($('#slot-flow'), cur && ['tc', 'lq'].includes(cur.dataset.t) ? cur.dataset.t : 'tc', 'flow');
@@ -268,51 +309,70 @@
-async function showChart(t) {
+async function showChart(t, active) {
   await need('chart.js?v=14');
-  if (window.BRIEF_CHART) window.BRIEF_CHART.show($('#v-chart'), t); else $('#v-chart').innerHTML = failBox('차트 화면을 불러오지 못했습니다.');
+  if (!active()) return;
+  if (window.BRIEF_CHART) return window.BRIEF_CHART.show($('#v-chart'), t);
+  $('#v-chart').innerHTML = failBox('차트 화면을 불러오지 못했습니다.');
 }
-async function showLens(date) {
+async function showLens(date, active) {
   await need('lens.js?v=15');
-  if (date || D.bidx) { try { await loadIndex(); archFill(date || (D.bidx || {}).latest); } catch (e) {} }   // 지난 호 고르기 칸을 Lens 판에 맞춤
-  if (window.BRIEF_LENS) window.BRIEF_LENS.show($('#v-lens'), date && date !== (D.bidx || {}).latest ? date : undefined); else $('#v-lens').innerHTML = failBox('Lens 화면을 불러오지 못했습니다.');
+  const I = await loadIndex();
+  if (!active()) return;
+  archFill(date || I?.latest);
+  if (window.BRIEF_LENS) return window.BRIEF_LENS.show($('#v-lens'), date && date !== I?.latest ? date : undefined);
+  $('#v-lens').innerHTML = failBox('렌즈 화면을 불러오지 못했습니다.');
 }
-async function showPort() {
+async function showPort(active) {
   await need('port.js?v=12');
-  if (window.BRIEF_PORT) window.BRIEF_PORT.show($('#v-port')); else $('#v-port').innerHTML = failBox('Model Port 화면을 불러오지 못했습니다.');
+  if (!active()) return;
+  if (window.BRIEF_PORT) return window.BRIEF_PORT.show($('#v-port'));
+  $('#v-port').innerHTML = failBox('포트 화면을 불러오지 못했습니다.');
 }
-async function showHot(date) {
+async function showHot(date, active) {
   const el = $('#v-hot');
-  let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
-  D.cur = edDate(e); archFill(D.cur);
+  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
+  if (!active()) return;
   await need('hot.js?v=3');
+  if (!active()) return;
+  if (e.gloss) addGloss(e.gloss);
+  D.cur = dayOf(edDate(e)); archFill(D.cur);
   if (window.BRIEF_HOT) { window.BRIEF_HOT.show(el, e, head(e)); gloss(el); mvBind(el, e.nums || {}, e.asof); } else el.innerHTML = failBox('핫이슈 화면을 불러오지 못했습니다.');
 }
-async function showEarn(date) {
+async function showEarn(date, active) {
   const el = $('#v-earn');
-  let e = null; try { e = await loadEd(date); } catch (err) {}
-  if (date && !e) { el.innerHTML = failBox(`${sdate(date)} 판을 읽지 못했습니다. 지난 호 자료 대신 지금 자료를 보이지 않습니다.`); return; }   // 12/12 GPT 검토
+  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
+  if (!active()) return;
+  const asof = dayOf(e.asof);
+  if (date && !validDay(asof)) { el.innerHTML = failBox('이 판에는 미국 종가 기준일이 없습니다.'); return; }
   const BB = await boards();
+  if (!active()) return;
   if (!BB || !BB.earnPage) { el.innerHTML = failBox('실적 화면을 불러오지 못했습니다.'); return; }
-  BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';
+  if (e.gloss) addGloss(e.gloss);
+  D.cur = dayOf(edDate(e)); archFill(D.cur);
+  BB.cut = date ? asof : '';
   BB.earnPage(el, e); BB.bind(el); gloss(el);
 }
-async function showEtfTab() {
+async function showEtfTab(active) {
   await need('models.js?v=8');
-  if (window.BRIEF_MODELS) window.BRIEF_MODELS.etf(); else $('#v-etf').innerHTML = failBox('Active ETF 화면을 불러오지 못했습니다.');
+  if (!active()) return;
+  if (window.BRIEF_MODELS) return window.BRIEF_MODELS.etf();
+  $('#v-etf').innerHTML = failBox('ETF 화면을 불러오지 못했습니다.');
 }
-async function showDesk(date, sub) {
+async function showDesk(date, sub, active) {
   const el = $('#v-desk-in');
-  let e = null; try { e = await loadEd(date); } catch (err) {}
-  if (date && !e) { el.innerHTML = failBox(`${sdate(date)} 판을 읽지 못했습니다. 지난 호 자료 대신 지금 자료를 보이지 않습니다.`); return; }   // 12/12 GPT 검토
+  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
+  if (!active()) return;
+  const asof = dayOf(e.asof);
+  if (date && !validDay(asof)) { el.innerHTML = failBox('이 판에는 미국 종가 기준일이 없습니다.'); return; }
   const BB = await boards();
+  if (!active()) return;
   if (!BB) { el.innerHTML = failBox('숫자판을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
-  if (BB) BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';   // 지난 판이면 그림도 그 판 기준일까지(desk.js ser)
   if (BB.loadKR) await BB.loadKR();
+  if (!active()) return;
+  if (e.gloss) addGloss(e.gloss);
+  D.cur = dayOf(edDate(e)); archFill(D.cur);
+  BB.cut = date ? asof : '';   // 판을 고르면 그림도 그 판 기준일까지(desk.js ser)
   el.innerHTML = `${BB.desk(e, sub)}`;
   BB.bind(el); gloss(el);
-  if (BB.deskAfter) BB.deskAfter(el, e);
+  if (BB.deskAfter) return BB.deskAfter(el, e);
 }
 
 /* ---------- 탭과 주소: #front(기본) #brief #flow #desk[/sector|etf] #chart[/티커] #port, 지난 판 #front/2026-12-08 (옛 #wind·#models도 받음) ---------- */
-function route() {
+let routeNumber = 0;
+async function route() {
+  const number = ++routeNumber, hash = location.hash;
+  const active = () => number === routeNumber && hash === location.hash;
   pop.classList.remove('on');
@@ -324,15 +384,24 @@
   document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
   const date = /^\d{4}-\d{2}-\d{2}$/.test(a || '') ? a : undefined;
-  if (!date && window.BRIEF_BOARDS) { window.BRIEF_BOARDS.cut = ''; window.BRIEF_BOARDS.snapTurn = null; }   // 지난 판에서 다른 화면으로 오면 자르기 풂
-  if (view === 'front') showFront(date);
-  if (view === 'brief') showBrief(date, date ? undefined : a);
-  if (view === 'lens') showLens(date);
-  if (view === 'flow') showFlow();
-  if (view === 'chart') showChart(a ? decodeURIComponent(a) : '');
-  if (view === 'port') showPort();
-  if (view === 'desk') showDesk(date, date ? undefined : a);
-  if (view === 'hot') showHot(date);
-  if (view === 'earn') showEarn(date);
-  if (view === 'etf') showEtfTab();
+  const target = view === 'desk' ? $('#v-desk-in') : $('#v-' + view);
+  $('#edno').textContent = '';
+  D.cur = date;
+  archFill(date || D.bidx?.latest);
+  if (window.BRIEF_BOARDS) { window.BRIEF_BOARDS.cut = ''; window.BRIEF_BOARDS.snapTurn = null; }
+  if (date && view !== 'chart' && !validDay(date)) { target.innerHTML = failBox('주소의 판 날짜가 올바르지 않습니다.'); return; }
+  try {
+    if (view === 'front') await showFront(date, active);
+    if (view === 'brief') await showBrief(date, date ? undefined : a, active);
+    if (view === 'lens') await showLens(date, active);
+    if (view === 'flow') await showFlow(date, active);
+    if (view === 'chart') await showChart(a ? decodeURIComponent(a) : '', active);
+    if (view === 'port') await showPort(active);
+    if (view === 'desk') await showDesk(date, date ? undefined : a, active);
+    if (view === 'hot') await showHot(date, active);
+    if (view === 'earn') await showEarn(date, active);
+    if (view === 'etf') await showEtfTab(active);
+  } catch (err) {
+    if (!active()) return;
+    console.warn('[브리프] 화면을 불러오지 못했습니다.', view, err);
+    target.innerHTML = failBox('화면을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.');
+  }
 }
@@ -344,3 +413,7 @@
 hdSet(); addEventListener('resize', hdSet);
-loadIndex().then(() => archFill(D.cur)).catch(() => {});
+loadIndex().then(I => {
+  if (!I) console.warn('[브리프] 지난 호 목록을 읽지 못했습니다.');
+  else archFill(D.cur || I.latest);
+}).catch(err => console.warn('[브리프] 지난 호 목록을 읽지 못했습니다.', err));
 route();
```

### `brief/hot.js`

**mid** — `short: {}`와 공백뿐인 `short`는 옛 본문으로 연다. 빈 `hot` 목록에서 상세를 호출해도 멈추도록 한다.

**low** — 실제 격자에 나오는 제목·요약과 반론에 쓰인 토큰만 격자 숫자와 대조한다. 같은 숫자를 피할 후보가 없으면 해당 카드의 큰 숫자 칸을 비운다. 핫이슈를 떠난 뒤에는 열린 상세의 상태도 닫는다.

```diff
diff --git a/brief/hot.js b/brief/hot.js
--- a/brief/hot.js
+++ b/brief/hot.js
@@ -13,14 +13,17 @@
   const toks = s => { const o = []; String(s || '').replace(TOK, (a, k) => { o.push(k); return a; }); return o; };
   const meanStr = m => Array.isArray(m) ? m.filter(Boolean).join('\n\n') : String(m || '');
   const firstSent = s => { const p = meanStr(s).split(/\n\s*\n/)[0].trim(); const m = /^([\s\S]+?[.?!])(\s|$)/.exec(p); return m ? m[1] : p; };
-  const numrowOf = h => (h.numrow || []).map(c => typeof c === 'string' ? {label: c, tok: `{{${c}}}`} : c).filter(c => c && c.tok);
+  const numrowOf = h => (Array.isArray(h.numrow) ? h.numrow : []).map(c => typeof c === 'string' ? {label: c, tok: `{{${c}}}`} : c).filter(c => c && c.tok);
   const txt = x => x == null ? '' : typeof x === 'string' ? x : x.t || x.text || x.line || '';
+  const hasText = x => typeof txt(x) === 'string' && txt(x).trim() !== '';
+  const shortLines = s => [].concat(s.lines || []).filter(hasText);
   const refOf = x => x && typeof x === 'object' ? x.ref || (x.p != null || x.s != null ? {p: x.p, s: x.s} : null) : null;
 
   /* ---------- 격자 칸 만들기 — 새 칸(grid)이 있으면 그대로, 없으면 옛 칸에서 꺼냄 ---------- */
   function cellsOf(H, C) {
     const cells = H.map((h, i) => {
       const g = h.grid || {}, nr = numrowOf(h);
+      const oneAll = meanStr(g.one).trim();
       return {h, i, nr, old: !h.grid,
         title: g.title || h.title || '',
@@ -28,13 +31,16 @@
-        one: g.one ? firstSent(g.one) : firstSent(h.meaning), oneAll: g.one || '',
+        one: firstSent(oneAll || h.meaning), oneAll,
         dir: g.dir || '', by: g.by || g.judge || ''};
     });
     // 같은 숫자 두 번 금지(WORK.md·계획서 3절 '8칸끼리, 아래 띠와도'): 제목·한 문장·반대로 보면 띠에 이미 나온 숫자와 앞 칸 큰 숫자를 피해 numrow 다음 칸으로
     const used = new Set(toks((C && C.text) + ' ' + (C && C.would_show)));
-    cells.forEach(c => { toks(c.title).concat(toks(c.one)).forEach(k => used.add(k)); });
-    cells.forEach(c => {
+    const grid = cells.slice(0, GRID);
+    grid.forEach(c => { toks(c.title).concat(toks(c.one)).forEach(k => used.add(k)); });
+    grid.forEach(c => {
       const k = tokKey(c.big);
       if (k && k !== c.big && used.has(k)) {
         const alt = c.nr.find(x => { const kk = tokKey(x.tok); return kk !== x.tok && !used.has(kk); });
         if (alt) { c.big = alt.tok; c.label = alt.label || ''; }
-        else console.warn('[핫이슈] 큰 숫자 겹침 — 바꿀 칸 없음:', c.h.rank || c.i + 1, k);
+        else {
+          console.warn('[핫이슈] 큰 숫자 겹침 — 바꿀 칸 없음:', c.h.rank || c.i + 1, k);
+          c.big = ''; c.label = '';
+        }
@@ -57,7 +63,7 @@
     return `<div class="${cl}"><span class="hx-big num${dc}">${h}</span>${c.label ? `<span class="hx-bl" data-textfit="off">${esc(c.label)}</span>` : ''}</div>`;
   }
   function cellHtml(c, N) {
-    const s = c.h.short, n = s ? [].concat(s.lines || []).filter(Boolean).length : 0;
+    const s = c.h.short, n = s ? shortLines(s).length : 0;
     const bigH = bigBox(c, N, 'hx-bigw');
     return `<div class="hx-cell" role="button" tabindex="0" data-i="${c.i}" aria-label="${esc((c.h.rank || c.i + 1) + '위 ' + (c.title || '') + ' 자세히')}">
       <div class="hx-row1"><b class="hx-rk">${esc(c.h.rank || c.i + 1)}</b><span class="hx-chips">${chipsOf(c.h)}</span>${c.by ? `<span class="hx-by">판정 ${esc(c.by)}</span>` : ''}<span class="hx-more">${n ? `근거 ${n} · ` : ''}자세히 ›</span></div>
@@ -97,16 +103,17 @@
   }
   function detailHtml(c, N, all) {
     const h = c.h, s = h.short, nav = `<div class="hx-nav"><button type="button" class="hx-pv" aria-label="앞 순위">‹</button><span>${esc(h.rank || c.i + 1)} / ${all}</span><button type="button" class="hx-nx" aria-label="다음 순위">›</button><button type="button" class="hx-x" aria-label="닫기">×</button></div>`;
-    if (!s) return `${nav}<div class="hx-old">${hotItem(h, c.i, N).replace('<details class="bf-hot"', '<details class="bf-hot" open')}</div>`;
+    const L = s ? shortLines(s) : [];
+    if (!s || !(L.length || [s.core, s.caution, s.next].some(hasText))) {
+      return `${nav}<div class="hx-old">${hotItem(h, c.i, N).replace(/<details class="bf-hot"\s*(?:open)?\s*>/, '<details class="bf-hot" open>')}</div>`;
+    }
     let no = 0; const refs = [];
     const mark = x => { const r = refOf(x); if (!r) return ''; refs.push(r); const k = no++; return ` <button type="button" class="hx-ref" data-r="${k}" aria-expanded="false" aria-label="원문 ${k + 1}번">${CIRC(k)}</button>`; };
-    const block = (x, cl, lab) => { const t = txt(x); if (!t) return ''; return `<div class="hx-blk ${cl}">${lab ? `<p class="hx-lab">${lab}</p>` : ''}<p data-g>${fillNums(t, N)}${mark(x)}</p></div>`; };
-    const L = [].concat(s.lines || []).filter(Boolean);
+    const block = (x, cl, lab) => { if (!hasText(x)) return ''; return `<div class="hx-blk ${cl}">${lab ? `<p class="hx-lab">${lab}</p>` : ''}<p data-g>${fillNums(txt(x), N)}${mark(x)}</p></div>`; };
     const html = `${nav}<article class="hx-d">
       <p class="hx-row1"><b class="hx-rk">${esc(h.rank || c.i + 1)}</b><span class="hx-chips">${chipsOf(h)}</span></p>
       <h2 class="hx-dt">${esc(h.title || c.title || '')}</h2>
       ${c.oneAll ? `<p class="hx-lead" data-g>${fillNums(c.oneAll, N)}</p>` : ''}
       ${bigBox(c, N, 'hx-dbig')}
-      ${s.core ? `<p class="hx-core" data-g><strong>${fillNums(txt(s.core), N)}</strong>${mark(s.core)}</p>` : ''}
+      ${hasText(s.core) ? `<p class="hx-core" data-g><strong>${fillNums(txt(s.core), N)}</strong>${mark(s.core)}</p>` : ''}
       ${L.length ? `<ul class="hx-lines">${L.map(x => `<li><span data-g>${fillNums(txt(x), N)}</span>${mark(x)}</li>`).join('')}</ul>` : ''}
@@ -119,7 +126,9 @@
   /* ---------- 그리기 ---------- */
   let ST = null;   // 지금 화면 상태 {el, e, cells, N, cur}
   function open(i) {
-    if (!ST) return; const {el, cells, N} = ST; i = (i + cells.length) % cells.length; ST.cur = i;
+    if (!ST || !ST.el.classList.contains('on') || !ST.cells.length || !Number.isInteger(i)) return;
+    const {el, cells, N} = ST;
+    i = ((i % cells.length) + cells.length) % cells.length; ST.cur = i;
     let m = el.querySelector('.hx-modal');
     if (!m) { m = document.createElement('div'); m.className = 'hx-modal'; m.innerHTML = '<div class="hx-panel" role="dialog" aria-modal="true" tabindex="-1"></div>'; el.appendChild(m);
       m.addEventListener('click', ev => { if (ev.target === m) close(); }); }
@@ -154,7 +163,10 @@
       if (ev.key === 'Escape') { ev.preventDefault(); close(); }
       else if (ev.key === 'ArrowLeft') { ev.preventDefault(); open(ST.cur - 1); }
       else if (ev.key === 'ArrowRight') { ev.preventDefault(); open(ST.cur + 1); } });
-    addEventListener('hashchange', () => document.documentElement.classList.remove('hx-lock'));
+    addEventListener('hashchange', () => {
+      ST?.el.querySelector('.hx-modal.on')?.classList.remove('on');
+      document.documentElement.classList.remove('hx-lock');
+    });
   }
 
   // 한 쪽 틀(넓은 화면 고정 높이): 카드는 글 높이만큼, 띠가 나머지를 가짐. 카드만으로 틀을 넘거나 띠가 최소 높이도 못 받으면 높이를 풀어 아래로 쌓는다(글은 자르지 않음)
@@ -168,7 +180,8 @@
   let rzT = null; addEventListener('resize', () => { clearTimeout(rzT); rzT = setTimeout(() => ST && fitCheck(ST.el), 300); });
   const GRID = 8, MAXN = 12;
   function show(el, e, headHtml) {
-    const F = e.front || {}, N = e.nums || {}, H0 = (F.hot || []).filter(Boolean), C = F.contra;
+    const F = e.front || {}, N = e.nums || {}, C = F.contra;
+    const H0 = Array.isArray(F.hot) ? F.hot.filter(h => h && typeof h === 'object' && !Array.isArray(h)) : [];
     if (H0.length > MAXN) console.warn(`[핫이슈] ${H0.length}건 — 최대 ${MAXN}건만 보임`);
     const H = H0.slice(0, MAXN);
     const cells = cellsOf(H, C && typeof C === 'object' ? C : {text: C});
@@ -182,7 +195,7 @@
       ${ct || cw ? `<section class="hx-contra" aria-label="반대로 보면"><span class="hx-ck">반대로 보면</span>
         <div class="hx-cb" tabindex="0">${lines(ct).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}${cw ? `<p class="hx-would" data-g><b>반론이 맞으려면</b> ${fillNums(cw, N)}</p>` : ''}</div></section>` : ''}
     </div>`;
-    fitCheck(el); setTimeout(() => fitCheck(el), 700);
+    fitCheck(el); setTimeout(() => { if (ST?.cells === cells) fitCheck(el); }, 700);
     el.querySelectorAll('.hx-ei').forEach(b => { b.onclick = () => open(+b.dataset.i); });
     el.querySelectorAll('.hx-cell').forEach(b => { b.onclick = () => open(+b.dataset.i); b.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); open(+b.dataset.i); } }; });
   }
```

## ③ 확인 방법

1. 허브 루트에서 두 코드 블록의 diff 본문을 한 패치 파일로 저장하고 `git apply --check review.patch`를 실행한다. 셸과 저장소를 열지 말라는 지시에 따라 이번 검토에서는 이 명령과 브라우저 검증을 실행하지 않았다.
2. 개발자 도구에서 네트워크를 느리게 설정한다. 지난 호 Desk를 연 뒤 최신 실적으로, 지난 호 Front를 연 뒤 다른 호의 핫이슈로 이동한다. 마지막 탭의 렌더링이 끝난 뒤 앞 요청까지 완료시켜 화면·호수·지난 호 선택값·`window.BRIEF_BOARDS.cut`이 더 바뀌지 않는지 본다. 같은 탭에서 서로 다른 두 호를 연속으로 고르는 경우도 확인한다.
3. `w1.js`를 차단한 상태에서 지난 호 Brief의 내부 탭을 바꾼다. 주소에 판 날짜가 남고, 늦게 준비된 풍향계가 숨겨진 내부 탭의 모드로 돌아가지 않아야 한다. 이어 지난 호 Flow를 열어 해당 판을 읽지 못했다는 안내를 확인한다.
4. 지난 호에서 `asof`가 빈 판, 목록과 가판대 파일이 모두 실패했다가 복구되는 경우, 존재하지 않는 달력 날짜가 들어간 주소를 각각 확인한다. 지난 호 열람 실패 안내에 선택한 날짜가 표시되고, 복구 뒤 목록을 다시 읽으며, 기준일이 없는 지난 호 Desk·실적에는 숫자 화면이 나오지 않아야 한다.
5. 핫이슈에서 `hot`이 비어 있는 판, `short`가 빈 객체인 옛 호, `numrow`에 빈 항목이 섞인 판을 연다. 빈 목록 안내, 옛 본문 상세, 정상 숫자 칸을 각각 확인한다. 격자 밖 요약에만 등장하는 토큰은 격자 큰 숫자에 영향을 주지 않아야 한다. 상세를 열었다가 다른 탭으로 이동한 뒤 돌아와도 스크롤 잠금이 남지 않아야 한다.
6. `hot.js` 요청을 차단하고 핫이슈를 연다. 오류 안내가 보이는지 확인한 뒤, 요청이 대기 중일 때 다른 탭으로 이동해 늦은 실패가 현재 화면을 바꾸지 않는지도 확인한다.

**올릴 파일 목록**

- `brief/app.js`
- `brief/hot.js`
