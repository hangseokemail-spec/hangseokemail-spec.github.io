# 두 번째 시각(code) 20261212-so-brief-simplify
- 제목: 두 번째 시각(code) 20261212-so-brief-simplify
- 급함: 다음 예약
- 깊이: 보통
- 결과 모양: JSON
- 할 일: 아래 지시 그대로(일감 통로 20261212-so-brief-simplify — Antigravity가 못 해서 넘어옴: agy 주간 한도 아낌)
- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호

## 지시
너는 다른 AI(클로드)가 만든 결과물을 검토하는 '두 번째 시각'이다. 클로드와 다른 관점에서 보는 것이 네 몫이다.
- 칭찬·요약은 짧게, 고칠 점을 구체적으로. 고칠 필요 없는 것은 쓰지 않는다. 확신이 없으면 confidence를 낮게.
- 결정권은 클로드에게 있다. 의견만 낸다.
출력: JSON 하나만.
{"summary": "한두 문장 총평", "items": [{"where": "파일·줄·칸·문단", "issue": "무엇이 문제인가", "suggest": "어떻게 바꾸면 되나(구체적으로)",
  "severity": "high|mid|low", "confidence": 0-100}]}
[코드 검토] 아래 변경을 검토하라. 볼 것: 실제로 깨질 버그·경계 조건(빈 값·날짜·시간대·인코딩), 실패할 때 조용히 넘어가는 곳,
키·비밀값이 출력·커밋될 위험, 같은 일을 하는 기존 코드와의 겹침, 더 단순한 방법, 서버 시간·메모리 한계. 스타일 지적은 하지 않는다.

[클로드가 한 일 한 줄] 브리프 탭 10개·탭마다 한 쪽 개편(화면 코드 brief/*.js·css, 검사 core/brief/tools). 숫자는 판 nums 토큰·자료 파일에서 읽음. 깨질 버그·지난 호 호환·빈 자료 처리 위주로 봐 줘.

## 변경 요약
 brief/app.js                                    |  88 +++--
 brief/chart.js                                  |  39 +-
 brief/css/desk1.css                             | 210 +++++++++++
 brief/css/hot.css                               | 118 +++++++
 brief/css/lcp.css                               | 173 +++++++++
 brief/css/onepage.css                           |  56 +++
 brief/css/w1.css                                | 169 +++++++++
 brief/desk.js                                   | 242 +++++++++----
 brief/hot.js                                    | 172 +++++++++
 brief/index.html                                |  23 +-
 brief/lens.js                                   |  99 +++---
 brief/models.js                                 |  95 +++--
 brief/port.js                                   |  91 +++--
 brief/w1.js                                     | 264 ++++++++++++++
 core/brief/CONTRACT.md                          |  51 ++-
 core/brief/RUN-front.md                         |  15 +-
 core/brief/RUN-judge.md                         |  23 +-
 core/brief/editions/2026-12-12.json             | 452 +++++++++++++++++++++++-
 core/brief/editions/index.json                  |   2 +-
 core/brief/tools/checks.py                      | 312 +++++++++++++++-
 core/brief/tools/lock.py                        |  32 +-
 core/brief/tools/polish.py                      |   3 +-
 core/council/2026-12-12-brief-simplify/final.md |  10 +
 23 files changed, 2491 insertions(+), 248 deletions(-)

## 변경(diff)
diff --git a/brief/app.js b/brief/app.js
index 8c4095c..903c18a 100644
--- a/brief/app.js
+++ b/brief/app.js
@@ -6,8 +6,8 @@ const ED_DIR = '../core/brief/editions/';
 const VAULT_DIR = '../core/brief/vault/';
 const AX = {ai: 'AI', semi: '반도체', cyber: '보안'};
 const WIN = {macro: '거시', policy: '정책', geo: '지정학', energy: '에너지', consumer: '소비', bio: '바이오', china: '중국', eujp: '유럽·일본'};
-const VIEWS = ['front', 'brief', 'desk', 'lens', 'flow', 'chart', 'port'];  // 12/11 17:42 석스님: 자산관리사 추천 포트를 Port 탭으로(잠김 — 장부 API)  // 12/9 석스님 25번: Desk를 Brief 옆으로  // 12/8 19:05 석스님 "멋진 말로 탭하나" — Lens(리포트로 세상을 보는 눈)  // 12/8 구성 개편: Models 탭 → Desk, 12:43 석스님 A안: Wind 탭을 풀어 Brief(풍향계)·Flow(심리·유동성)·Desk(미국 증시 현황)·Chart(산업 풍향계)로
-const boards = () => need('desk.js?v=27').then(() => window.BRIEF_BOARDS ? window.BRIEF_BOARDS.load().then(() => window.BRIEF_BOARDS) : null).catch(() => null);
+const VIEWS = ['front', 'hot', 'brief', 'desk', 'earn', 'etf', 'lens', 'flow', 'chart', 'port'];  // 12/12 14:18·14:50 석스님 단순화: 탭마다 한 쪽, 핫이슈·실적·ETF 탭 독립(계획서 core/council/2026-12-12-brief-simplify/final.md)  // 12/11 17:42 석스님: 자산관리사 추천 포트를 Port 탭으로(잠김 — 장부 API)  // 12/9 석스님 25번: Desk를 Brief 옆으로  // 12/8 19:05 석스님 "멋진 말로 탭하나" — Lens(리포트로 세상을 보는 눈)  // 12/8 구성 개편: Models 탭 → Desk, 12:43 석스님 A안: Wind 탭을 풀어 Brief(풍향계)·Flow(심리·유동성)·Desk(미국 증시 현황)·Chart(산업 풍향계)로
+const boards = () => need('desk.js?v=28').then(() => window.BRIEF_BOARDS ? window.BRIEF_BOARDS.load().then(() => window.BRIEF_BOARDS) : null).catch(() => null);
 const wdk = s => { if (!s) return ''; const d = new Date(String(s).slice(0, 10) + 'T12:00:00'); return `${d.getMonth() + 1}월 ${d.getDate()}일(${'일월화수목금토'[d.getDay()]})`; };
 const edDate = e => e && (e.edition || e.ed || e.date);
 
@@ -32,7 +32,7 @@ function archFill(cur) {
   const el = $('#arch'), I = D.bidx; if (!el || !I || !I.list.length) return;
   el.innerHTML = I.list.map(it => `<option value="${esc(it.edition)}" ${it.edition === cur ? 'selected' : ''}>${it.no ? `제${esc(it.no)}호 · ` : ''}${sdate(it.edition)}</option>`).join('');
 }
-$('#arch').onchange = ev => { const v = (location.hash.replace(/^#/, '').split('/')[0]) || 'front'; location.hash = (['brief', 'lens'].includes(v) ? v + '/' : 'front/') + ev.target.value; scrollTo(0, 0); };   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호
+$('#arch').onchange = ev => { const v = (location.hash.replace(/^#/, '').split('/')[0]) || 'front'; location.hash = (['brief', 'lens', 'hot', 'desk', 'earn'].includes(v) ? v + '/' : 'front/') + ev.target.value; scrollTo(0, 0); };   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호
 
 /* ---------- 판 읽기 ---------- */
 D.ed = {};
@@ -122,24 +122,24 @@ async function showFront(date) {
   const fby = fork && (fork.by || (fpred && fpred.check && fpred.check.by));
   // 12/11 석스님 검수(본문·숫자표 숫자 대조): Front 숫자 10칸은 오늘 판도 본문과 같은 기준일(미국 종가일)까지만 — 원자재처럼 밤사이 더 쌓인 계열이 본문 숫자와 엇갈리지 않게
   if (BB) BB.cut = e && e.asof ? String(e.asof).slice(0, 10) : '';
-  const DB = F.debate, rec = BB ? BB.earnRecent() : [];
-  el.innerHTML = `${head(e)}${BB ? BB.tiles(N) : tapeHtml(F, N)}
-    <section class="bf-meaning" aria-label="오늘의 의미">
-      <aside class="bf-side">
-      ${M.lead || ((e.snap || {}).lead || {}).lead ? leadHtml(M.lead || {}, (e.snap || {}).lead, N) : axList.length ? `<div class="bf-axes">${axList.map(([k, t]) => `<div class="ax-${esc(k)}"><b>${esc(AX[k] || k)}</b><p data-g>${fillNums(t || '', N)}</p></div>`).join('')}</div>` : ''}
-      ${fork && fork.text ? `<div class="bf-fork"><b>내일 갈림길</b><p data-g>${fillNums(fork.text, N)}</p>${fby ? `<span class="by">${fby > String(D.cur || '').slice(0, 10) ? '다음 판부터 중간 점검 · ' : ''}${sdate(fby)} 종가로 채점</span>` : fork.pid ? '<span class="by">만기에 채점</span>' : ''}</div>` : ''}
-      </aside>
-      <p class="bf-kick">오늘의 의미</p>
-      <h1 class="head">${M.line ? fillNums(M.line, N) : '<span class="miss-t">빠짐</span>'}</h1>
-      ${M.why ? lines(M.why).map(l => `<p class="lede" data-g>${fillNums(l, N)}</p>`).join('') : ''}
-    </section>
-    ${BB ? BB.cal(F.cal_look || {}) : ''}
-    ${H.length ? `<h2 class="sec">핫이슈 ${H.length}${H.length > 3 ? ' <small>1~3위는 펼쳐 두고, 4위부터는 제목을 누르면 본문</small>' : ''}</h2><div class="bf-hots">${H.map((h, i) => hotItem(h, i, N, wide)).join('')}</div>` : `<h2 class="sec">핫이슈 <span class="miss-t">빠짐</span></h2>`}
-    ${C && C.text ? `<h2 class="sec">반대로 보면 <small>오늘 해석에 대한 가장 강한 반론</small></h2><div class="bf-contra"><p data-g>${fillNums(C.text, N)}</p>${C.would_show ? `<p class="ws"><b>반론이 맞으려면 보여야 할 것</b>${fillNums(C.would_show, N)}</p>` : ''}</div>` : F.contra_none ? '' : `<h2 class="sec">반대로 보면 <span class="miss-t">빠짐</span></h2>`}
-    ${DB && DB.q ? `<h2 class="sec">오늘의 논쟁 <small>시장이 싸운 쟁점 · 입장과 근거</small></h2><div class="bf-deb"><h3>${esc(DB.q)}</h3>${(DB.sides || []).map(x => `<div class="sd"><b>${esc(x.who || '')}</b><p data-g>${fillNums(x.claim || '', N)}</p></div>`).join('')}${DB.known ? `<p class="kn"><b>아는 것</b>${fillNums(DB.known, N)}</p>` : ''}${DB.unknown ? `<p class="kn"><b>모르는 것</b>${fillNums(DB.unknown, N)}</p>` : ''}${DB.verdict ? `<p class="vd"><b>판정</b>${fillNums(DB.verdict, N)}</p>` : ''}</div>` : ''}
-    ${rec.length || (F.earn || []).length ? `<h2 class="sec">실적·어닝콜</h2>${BB ? BB.earnTable(rec) : ''}${(F.earn || []).map(x => `<p class="bf-read" data-g><b>${esc(x.sym || '')}</b> ${fillNums(x.line || '', N)}</p>`).join('')}` : ''}
-    <p class="note bf-foot">${(/T(\d{2}:\d{2})/.exec(String(e.locked_at || '')) || [])[1] ? `${(/T(\d{2}:\d{2})/.exec(String(e.locked_at)) || [])[1]} 마감 · ` : ''}시장 해석이며 투자 권유가 아니다. 숫자에 마우스를 올리면 기준일·출처, 숫자 칸을 누르면 큰 차트. <b>Front</b>는 오늘 무슨 일이 있었고 무슨 뜻인가, <a href="#brief">Brief</a>는 지금 시장이 어디에 있고 무엇이 바뀌면 생각을 고칠지, <a href="#desk">Desk</a>는 숫자판.</p>`;
+  // 12/12 석스님 단순화: Front = 이번 주 볼 것(맨 위) → 총평(오늘의 의미 그대로 — "10% 이상 줄이지 마", 이 칸만 스크롤).
+  // 숫자 10칸은 Desk, 핫이슈·반대로 보면은 핫이슈 탭, 대장 업종은 Desk, 오늘의 논쟁·사건 확률은 뺌, 실적은 실적 탭.
+  el.innerHTML = `${head(e)}<div class="fr-wrap">
+    <div class="fr-cal">${BB ? BB.cal(F.cal_look || {}) : ''}</div>
+    <section class="fr-tp" aria-label="총평">
+      <div class="fr-tl">
+        <p class="bf-kick">총평 · 오늘의 의미</p>
+        <h1 class="head">${M.line ? fillNums(M.line, N) : '<span class="miss-t">빠짐</span>'}</h1>
+        ${F.summary ? `<p class="fr-sum" data-g>${fillNums(F.summary, N)}</p>` : ''}
+        <p class="fr-hint">본문은 오른쪽 칸 안에서 내려 읽고, 끝에 내일 갈림길이 있다 · 오늘 일 8가지는 <a href="#hot">핫이슈</a></p>
+      </div>
+      <div class="fr-body" tabindex="0">${M.why ? lines(M.why).map(l => `<p class="lede" data-g>${fillNums(l, N)}</p>`).join('') : '<p class="miss-t">총평 빠짐</p>'}
+        ${fork && fork.text ? `<div class="fr-fork"><b>내일 갈림길</b><span data-g>${fillNums(fork.text, N)}</span>${fby ? `<span class="by">${fby > String(D.cur || '').slice(0, 10) ? '다음 판부터 중간 점검 · ' : ''}${sdate(fby)} 종가로 채점</span>` : fork.pid ? '<span class="by">만기에 채점</span>' : ''}</div>` : ''}</div>
+    </section></div>`;
   gloss(el); if (BB) BB.bind(el); mvBind(el, N, e.asof);
+  el.querySelectorAll('.fr-cal .ev').forEach(v => { if (!v.querySelector('.why')) return; v.tabIndex = 0;
+    v.onclick = ev => { ev.stopPropagation(); const o = v.classList.contains('open'); el.querySelectorAll('.fr-cal .ev.open').forEach(x => x.classList.remove('open')); if (!o) v.classList.add('open'); }; });
+  el.onclick = () => el.querySelectorAll('.fr-cal .ev.open').forEach(x => x.classList.remove('open'));
   if (!D.threads && el.querySelector('.bf-thr')) get('../core/data/threads.json').then(x => { D.threads = {}; (x.threads || []).forEach(t => D.threads[t.id] = t); el.querySelectorAll('.bf-thr').forEach(s => s.textContent = threadName(s.dataset.thr)); }).catch(() => {});
 }
 
@@ -171,6 +171,8 @@ function briefSub(el, k) {
 }
 async function showBrief(date, sub) {
   const el = $('#v-brief');
+  // 12/12 단순화: 증시 풍향계·산업 풍향계·맥박을 한 쪽(w1.js). 실패하면 옛 화면.
+  try { await need('w1.js?v=1'); if (window.BRIEF_W1 && window.BRIEF_W1.brief) { const done = await window.BRIEF_W1.brief(el, date, sub); if (done !== false) return; } } catch (err) { console.warn('[브리프] w1 brief', err); }
   let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
   D.cur = edDate(e); archFill(D.cur);
   const B = e.brief || {}, R = B.regime || B.phase || {}, N = e.nums || {}, BB = await boards();
@@ -246,24 +248,45 @@ async function windIn(slot, t, g) {
 window.windIn = windIn;
 async function showFlow() {
   const el = $('#v-flow');
+  // 12/12 단순화: 심리·유동성 한 쪽(w1.js). 실패하면 옛 화면.
+  try { await need('w1.js?v=1'); if (window.BRIEF_W1 && window.BRIEF_W1.flow) { const done = await window.BRIEF_W1.flow(el); if (done !== false) return; } } catch (err) { console.warn('[브리프] w1 flow', err); }
   if (!el.dataset.done) { el.dataset.done = 1;
     el.innerHTML = `<div id="slot-flow" class="bf-wslot"></div>`; }
   const cur = windHost && windHost.querySelector('.wtab.on');
   windIn($('#slot-flow'), cur && ['tc', 'lq'].includes(cur.dataset.t) ? cur.dataset.t : 'tc', 'flow');
 }
 async function showChart(t) {
-  await need('chart.js?v=12');
+  await need('chart.js?v=13');
   if (window.BRIEF_CHART) window.BRIEF_CHART.show($('#v-chart'), t); else $('#v-chart').innerHTML = failBox('차트 화면을 불러오지 못했습니다.');
 }
 async function showLens(date) {
-  await need('lens.js?v=13');
+  await need('lens.js?v=14');
   if (date || D.bidx) { try { await loadIndex(); archFill(date || (D.bidx || {}).latest); } catch (e) {} }   // 지난 호 고르기 칸을 Lens 판에 맞춤
   if (window.BRIEF_LENS) window.BRIEF_LENS.show($('#v-lens'), date && date !== (D.bidx || {}).latest ? date : undefined); else $('#v-lens').innerHTML = failBox('Lens 화면을 불러오지 못했습니다.');
 }
 async function showPort() {
-  await need('port.js?v=8');
+  await need('port.js?v=9');
   if (window.BRIEF_PORT) window.BRIEF_PORT.show($('#v-port')); else $('#v-port').innerHTML = failBox('Model Port 화면을 불러오지 못했습니다.');
 }
+async function showHot(date) {
+  const el = $('#v-hot');
+  let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
+  D.cur = edDate(e); archFill(D.cur);
+  await need('hot.js?v=1');
+  if (window.BRIEF_HOT) { window.BRIEF_HOT.show(el, e, head(e)); gloss(el); mvBind(el, e.nums || {}, e.asof); } else el.innerHTML = failBox('핫이슈 화면을 불러오지 못했습니다.');
+}
+async function showEarn(date) {
+  const el = $('#v-earn');
+  let e = null; try { e = await loadEd(date); } catch (err) {}
+  const BB = await boards();
+  if (!BB || !BB.earnPage) { el.innerHTML = failBox('실적 화면을 불러오지 못했습니다.'); return; }
+  BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';
+  BB.earnPage(el, e); BB.bind(el); gloss(el);
+}
+async function showEtfTab() {
+  await need('models.js?v=7');
+  if (window.BRIEF_MODELS) window.BRIEF_MODELS.etf(); else $('#v-etf').innerHTML = failBox('Active ETF 화면을 불러오지 못했습니다.');
+}
 async function showDesk(date, sub) {
   const el = $('#v-desk-in'), etf = $('#v-etf');
   let e = null; try { e = await loadEd(date); } catch (err) {}
@@ -272,22 +295,16 @@ async function showDesk(date, sub) {
   if (BB) BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';   // 지난 판이면 그림도 그 판 기준일까지(desk.js ser)
   if (BB.loadKR) await BB.loadKR();
   el.innerHTML = `${BB.desk(e, sub)}`;
-  const cur = (el.querySelector('[data-dt][aria-pressed=true]') || {}).dataset;
-  const isEtf = sub === 'etf';
-  el.querySelectorAll('[data-dt]').forEach(b => { b.setAttribute('aria-pressed', b.dataset.dt === (isEtf ? 'etf' : (cur && cur.dt))); b.onclick = () => { location.hash = 'desk/' + b.dataset.dt; }; });
-  if (isEtf) el.querySelectorAll('.bf-pane').forEach(p => p.hidden = true);
-  etf.hidden = !isEtf;
   BB.bind(el); gloss(el);
-  if (BB.calls && !isEtf) BB.calls(el);
-  const ws = el.querySelector('.bf-pane:not([hidden]) .bf-wslot'); if (ws && !isEtf) windIn(ws, ws.dataset.wt, 'desk');
-  if (isEtf) { await need('models.js?v=5'); if (window.BRIEF_MODELS) window.BRIEF_MODELS.etf(); else etf.innerHTML = failBox('Active ETF 화면을 불러오지 못했습니다.'); }
+  if (BB.deskAfter) BB.deskAfter(el, e);
 }
 
 /* ---------- 탭과 주소: #front(기본) #brief #flow #desk[/sector|etf] #chart[/티커] #port, 지난 판 #front/2026-12-08 (옛 #wind·#models도 받음) ---------- */
 function route() {
   pop.classList.remove('on');
   const [v0, a] = location.hash.replace(/^#/, '').split('/');
-  const v = ['model', 'models', 'etf'].includes(v0) ? 'desk' : v0 === 'wind' ? 'brief' : v0;  // 옛 #models·#etf 주소는 Desk로, 옛 #wind는 Brief(풍향계)로
+  // 옛 주소: #models·#model → Desk, #wind → Brief, #desk/etf → ETF 탭, #desk/sector → 실적 탭(12/12 단순화)
+  const v = ['model', 'models'].includes(v0) ? 'desk' : v0 === 'wind' ? 'brief' : v0 === 'desk' && a === 'etf' ? 'etf' : v0 === 'desk' && a === 'sector' ? 'earn' : v0;
   const view = VIEWS.includes(v) ? v : 'front';
   document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === view));
   document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
@@ -299,11 +316,16 @@ function route() {
   if (view === 'flow') showFlow();
   if (view === 'chart') showChart(a ? decodeURIComponent(a) : '');
   if (view === 'port') showPort();
-  if (view === 'desk') showDesk(date, v0 === 'etf' ? 'etf' : (date ? undefined : a));
+  if (view === 'desk') showDesk(date, date ? undefined : a);
+  if (view === 'hot') showHot(date);
+  if (view === 'earn') showEarn(date);
+  if (view === 'etf') showEtfTab();
 }
 document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
 addEventListener('hashchange', route);
 let rt, lastW = innerWidth;
 addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (Math.abs(innerWidth - lastW) < 40) return; lastW = innerWidth; /* 모델 화면 없음(12/8) */ }, 250); });
+const hdSet = () => { const h = document.querySelector('header.top'); if (h) document.documentElement.style.setProperty('--hd', h.offsetHeight + 'px'); };
+hdSet(); addEventListener('resize', hdSet);
 loadIndex().then(() => archFill(D.cur)).catch(() => {});
 route();
diff --git a/brief/chart.js b/brief/chart.js
index c3dec0c..08a993a 100644
--- a/brief/chart.js
+++ b/brief/chart.js
@@ -108,9 +108,16 @@
     return `<svg data-fig="chart-card" data-v="${c[n - 1]}" viewBox="0 0 ${W} ${Hh}" preserveAspectRatio="none" class="cs">${g}<polyline points="${line}" class="ln"/>${last}<circle cx="${X(n - 1)}" cy="${Y(c[n - 1])}" r="3" class="dt"/></svg>`;
   }
   const d1Of = t => { const x = ((C.idx || {}).list || []).find(r => r.t === t); return x ? x.c : null; };
-  const tiny = (t, i, kind, title, d1, close) => { const q = liveQ(t), lv = q && close != null && Math.abs(q[0] - close) > 1e-6, ch = lv ? q[1] : d1;
-    return `<a class="ch-card ${kind}" href="#chart/${encodeURIComponent(t)}" data-h="${esc(t)}" title="${esc(title)}">
-      <p class="hd"><span class="rk">${i + 1}</span><b class="tk">${esc(t)}</b>${insBadge(t)}${ch == null ? '' : `<small class="num ${cls(ch)}">${pct(ch, 1)}</small>`}${ddCell(t)}</p><div class="gx" data-kind="${kind}"></div></a>`; };
+  /* 12/12 14:50 석스님 "차트는 그대로(내용) — 한 쪽으로": 카드 → 한 줄 요약(순위·티커·내부자·6개월 선·등락·고점 대비).
+     줄을 누르면 지금 카드의 상세(이름·판정·매수 구간·손절 또는 판정·1달, 내부자·낙폭 풀이, 큰 그래프, 종목 화면 열기)가 그 줄 위에 뜬다 — 쪽 높이는 그대로. */
+  const ddTip = t => { const x = ddOf(t); return x ? `52주 고점 대비${x.mdd3 != null ? ` · 3년 최대 낙폭 ${pct(x.mdd3, 0)}` : ''}${x.avgdd3 != null && x.n_ep >= 2 ? ` · 보통 ${pct(x.avgdd3, 0)}` : ''}` : ''; };
+  const tiny = (t, i, kind, title, d1, close) => { const q = liveQ(t), lv = q && close != null && Math.abs(q[0] - close) > 1e-6, ch = lv ? q[1] : d1, s = insOf(t), dt = ddTip(t);
+    const info = String(title).split(' · ').filter(Boolean);
+    return `<details class="ch-card ch-r ${kind}" data-h="${esc(t)}">
+      <summary class="hd"><span class="rk">${i + 1}</span><b class="tk">${esc(t)}</b><span class="insw">${insBadge(t)}</span><span class="gx" data-kind="${kind}"></span>${ch == null ? '<small class="num"></small>' : `<small class="num ${cls(ch)}">${pct(ch, 1)}</small>`}${ddCell(t) || '<i class="ddv"></i>'}</summary>
+      <div class="ch-det"><p class="ch-dn"><b>${esc(info[0] || t)}</b>${info.slice(1).map(x => `<span>${esc(x)}</span>`).join('')}</p>
+        ${s || dt ? `<p class="ch-dx">${s ? `<span class="up">${esc(insTip(s))}</span>` : ''}${dt ? `<span>${esc(dt)}</span>` : ''}</p>` : ''}
+        <div class="gx2"></div><p class="ch-dx">6개월 주봉 + 오늘 · 점선 = ${kind === 'buy' ? '손절가' : '40주 이동평균(≈200일선)'}</p><a class="ch-open" href="#chart/${encodeURIComponent(t)}">${esc(t)} 종목 화면 열기 ›</a></div></details>`; };
   /* 12/12 석스님 "매수 매도 top10 이거 맞지? 잘 확인해" — 옛 화면은 종가 선정(picks_close)이 10개가 안 되면 가격 조건(1차 매수가 + ATR 1배 이하·손절가 위)을
      못 넘은 '확신 높음' 종목까지 붙여 10개를 채웠다(12/11: P가 가격 조건 탈락인데 10위로 보임). top10.py 5) 규칙 그대로 지금 가격(없으면 종가)으로
      다시 거르고, 통과한 것만 확신 높음 → 후보 순(점수 순)으로 최대 10개. 모자라면 모자란 대로(11/25 석스님 "있는 것만"). */
@@ -127,14 +134,14 @@
   }
   function buyCards() {
     const L = buyList(); if (!L.length) return '<p class="empty">오늘의 매수 TOP10이 아직 없습니다.</p>';
-    return `<div class="ch-cards">${L.map((z, i) => { const b = (z.buy || []).filter(v => v != null);
-      return tiny(z.t, i, 'buy', `${z.n || z.t} · ${z.tier === 'cand' ? `후보(판정 ${z.v || '-'})` : z.v || ''}${b.length ? ` · 매수 ${b.map(money).join('~')}` : ''}${z.stop != null ? ` · 손절 ${money(z.stop)}` : ''}`, d1Of(z.t), z.close); }).join('')}</div>`;
+    return `<div class="ch-cards ch-rows">${L.map((z, i) => { const b = (z.buy || []).filter(v => v != null);
+      return tiny(z.t, i, 'buy', `${z.n || z.t} · ${z.tier === 'cand' ? `후보(판정 ${z.v || '-'})` : `판정 ${z.v || '-'}`}${b.length ? ` · 매수 ${b.map(money).join('~')}` : ''}${z.stop != null ? ` · 손절 ${money(z.stop)}` : ''}`, d1Of(z.t), z.close); }).join('')}</div>`;
   }
   function sellCards() {
     const L0 = ((C.idx || {}).list || []).filter(x => !x.auto && SELL.includes(x.v) && x.pr != null);   /* 자동 차트 종목(ETF 등, 12/11)은 매도 목록 밖 */
     if (!L0.length) return '<p class="empty">오늘 매도 판정 종목이 없습니다.</p>';
     const L = L0.sort((a, b) => (SELL.indexOf(a.v) - SELL.indexOf(b.v)) || ((a.pct ?? 50) - (b.pct ?? 50))).slice(0, 10);
-    return `<div class="ch-cards">${L.map((x, i) => tiny(x.t, i, 'sell', `${x.n || x.t} · ${x.v}${x.r1 != null ? ` · 1달 ${pct(x.r1, 1)}` : ''}`, x.c, x.pr)).join('')}</div>`;
+    return `<div class="ch-cards ch-rows">${L.map((x, i) => tiny(x.t, i, 'sell', `${x.n || x.t} · 판정 ${x.v}${x.r1 != null ? ` · 1달 ${pct(x.r1, 1)}` : ''}`, x.c, x.pr)).join('')}</div>`;
   }
   function drawCards(el) {
     const T = C.t10, by = T ? Object.fromEntries((T.pool || []).map(z => [z.t, z])) : {}, ix = Object.fromEntries((((C.idx || {}).list) || []).map(x => [x.t, x]));
@@ -142,7 +149,8 @@
       const h = await getH(t), buy = g.dataset.kind === 'buy', z = buy ? by[t] : null, q = liveQ(t), close = buy ? (z || {}).close : (ix[t] || {}).pr,
         lv = q && close != null && Math.abs(q[0] - close) > 1e-6, now = lv ? q[0] : close, d1 = lv ? q[1] : (ix[t] || {}).c,  // 카드 숫자(tiny)와 같은 값
         asof = String((buy ? (T || {}).asof || (C.idx || {}).asof : (C.idx || {}).asof || (T || {}).asof) || '').slice(0, 10);
-      g.innerHTML = cardSvg(h, now, z, d1, asof) || '<span class="nog">그래프 자료 없음</span>'; });
+      g.innerHTML = cardSvg(h, now, z, d1, asof) || '<span class="nog">그래프 자료 없음</span>';
+      const g2 = a.querySelector('.gx2'); if (g2) g2.innerHTML = g.innerHTML; });
   }
   // 신고가·신저가 가운데 원인이 기사·회사 발표로 확인된 것만(‘뚜렷한 개별 뉴스 없음’·‘추정’은 뺌) — 12/8 21:19 석스님
   function moves() {
@@ -173,15 +181,20 @@
     if (!C.t10 && !C.idx) { el.innerHTML = '<div class="empty">차트 자료를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'; return; }
     const asof = (C.t10 || {}).asof || (C.idx || {}).asof;
     const lv = C.live && C.live.at ? ` · 장중 ${new Date(C.live.at).toLocaleTimeString('ko-KR', {hour: '2-digit', minute: '2-digit'})}` : '';
+    const side = moves() + insList();
     el.innerHTML = `<div class="ch-bar">${form()}<p class="ch-date">${esc(sdate(asof))} 종가 판정${esc(lv)}</p></div>
       <div class="bf-chips ch-side" role="tablist"><button data-side="buy" aria-pressed="true">매수 TOP10</button><button data-side="sell" aria-pressed="false">매도 TOP10</button></div>
-      <div class="ch-two" data-side="buy">
-        <section class="buy"><h2 class="sec">매수 TOP10</h2>${buyCards()}</section>
-        <section class="sell"><h2 class="sec">매도 TOP10</h2>${sellCards()}</section>
+      <div class="ch-one${side ? '' : ' noside'}">
+        <div class="ch-two" data-side="buy">
+          <section class="buy"><h2 class="sec">매수 TOP10</h2>${buyCards()}</section>
+          <section class="sell"><h2 class="sec">매도 TOP10</h2>${sellCards()}</section>
+        </div>
+        ${side ? `<aside class="ch-aside">${side}</aside>` : ''}
       </div>
-      ${moves()}
-      ${insList()}
-      <p class="note bf-foot">규칙(추세·상대 강도·변동성)으로 낸 기술적 신호, 권유 아님. 카드를 누르면 종목 화면.</p>`;
+      <p class="note bf-foot">규칙(추세·상대 강도·변동성)으로 낸 기술적 신호, 권유 아님. 줄을 누르면 상세, 상세에서 종목 화면.</p>`;
+    // 상세는 한 번에 하나만 — 다른 줄을 열거나 바깥을 누르면 닫힘
+    el.querySelectorAll('details.ch-r').forEach(d => d.addEventListener('toggle', () => { if (d.open) el.querySelectorAll('details.ch-r[open]').forEach(x => { if (x !== d) x.open = false; }); }));
+    if (!C.outside) { C.outside = 1; document.addEventListener('click', ev => { if (!ev.target.closest('details.ch-r')) document.querySelectorAll('#v-chart details.ch-r[open]').forEach(x => x.open = false); }); }
     el.querySelector('.ch-find').onsubmit = ev => { ev.preventDefault(); const q = ev.target.q.value.trim(); if (q) location.hash = 'chart/' + encodeURIComponent(q.toUpperCase()); };
     gloss(el);
     drawCards(el);
diff --git a/brief/css/desk1.css b/brief/css/desk1.css
new file mode 100644
index 0000000..64badb7
--- /dev/null
+++ b/brief/css/desk1.css
@@ -0,0 +1,210 @@
+/* desk1 — 12/12 단순화: Desk 한 쪽 · 실적 탭 · Active ETF 한 쪽 (계획서 core/council/2026-12-12-brief-simplify/final.md 1·2·6절)
+   brief.css는 건드리지 않고 여기서 덮어쓴다. 색은 brief.css 변수(--ink·--brass·--up 빨강=오름·--down 파랑=내림). */
+
+/* ---------- 공통 ---------- */
+#v-desk .bf-date,#v-earn .bf-date{margin:12px 0 8px}
+.dk-h{font-family:var(--serif);font-weight:900;font-size:17px;letter-spacing:-.02em;line-height:1.35;margin:0 0 6px;text-align:left}
+.dk-h small{font-family:var(--sans);font-weight:500;font-size:12.5px;color:var(--mute);margin-left:6px;letter-spacing:0}
+.dk-now{display:inline-block;font-family:var(--sans);font-size:11px;font-weight:800;color:#2b4a74;background:#eef3fb;border-radius:6px;padding:1px 6px;vertical-align:2px}
+.dk-why{position:relative;display:block;width:fit-content;font-size:12.5px}
+.dk-why>summary{cursor:pointer;color:var(--brass);font-weight:800;list-style:none}
+.dk-why>summary::-webkit-details-marker{display:none}
+.dk-why>summary::after{content:" ›"}
+.dk-why[open]>summary::after{content:" ×"}
+.dk-why>div{position:absolute;z-index:40;left:0;top:calc(100% + 4px);width:min(380px,86vw);background:var(--ink);color:#f3f6f7;padding:10px 14px;border-radius:10px;font-size:13px;line-height:1.65;box-shadow:0 10px 30px rgba(20,35,46,.28)}
+.dk-why>div p{margin:0 0 6px}.dk-why>div p:last-child{margin-bottom:0}
+.dk-why>div a{color:#f3f6f7}
+.dk-why>div .lk{color:var(--brass2);font-weight:700}
+.dk-why>div ul{margin:0 0 6px;padding-left:16px}
+
+/* ---------- Desk: 왼쪽 2/3 지표판·숫자 읽기 / 오른쪽 1/3 시장 체력·섹터 강도 ---------- */
+.dk1{display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
+.dk1-l,.dk1-r{min-width:0;display:flex;flex-direction:column;gap:10px}
+.dk-g{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;position:relative}
+.dk-t{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:8px 12px 6px;text-align:left;font:inherit;color:inherit;min-width:0;position:relative}
+.dk-t.clk{cursor:pointer}.dk-t.clk:hover{border-color:var(--ink2)}
+.dk-t .n{margin:0;font-size:13px;font-weight:700;color:var(--mute);display:flex;align-items:center;gap:6px;line-height:1.35;white-space:nowrap}
+.dk-t .rdm{flex:0 0 auto;width:7px;height:7px;border-radius:50%;background:var(--brass)}
+.dk-t .v{margin:1px 0 0;font-size:clamp(17px,1.55vw,21px);font-weight:900;letter-spacing:-.02em;line-height:1.25;white-space:nowrap}
+.dk-t .v em{font-style:normal;font-size:13.5px;font-weight:800;margin-left:7px;letter-spacing:0}
+.dk-t .tsp{display:block;width:100%;height:36px;margin:4px 0 2px}
+.dk-t .p{margin:0;font-size:12px;color:var(--mute);display:flex;justify-content:space-between;gap:6px;white-space:nowrap;line-height:1.4}
+.dk-t.emp{background:transparent;cursor:default}
+.dk-more{border-style:dashed;background:var(--panel);cursor:pointer}
+.dk-more .n{color:var(--ink)}.dk-more .n::after{content:" ›";color:var(--brass)}
+.dk-more .mv{margin:6px 0 6px;font-size:13px;line-height:1.5;color:var(--ink2);white-space:normal}
+.dk-more[aria-expanded=true]{border-color:var(--brass)}
+.dk-pop{position:absolute;left:-6px;right:-6px;bottom:-6px;z-index:25;background:var(--panel);border:1.5px solid var(--brass);border-radius:14px;padding:6px 12px 12px;box-shadow:0 12px 34px rgba(20,35,46,.22)}
+.dk-pop[hidden]{display:none}
+.dk-pop .h{display:flex;justify-content:space-between;align-items:center;margin:0 0 6px;font-size:14px}
+.dk-pop .x{border:0;background:none;font-size:24px;line-height:1;cursor:pointer;color:var(--mute);padding:0 4px}
+.dk-pg{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
+.dk-reads{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:10px 16px 6px}
+.dk-rl{display:grid;grid-template-columns:104px minmax(0,1fr);gap:12px;margin:0;padding:7px 0;border-top:1px solid var(--hair);font-size:14.5px;line-height:1.62}
+.dk-rl b{font-weight:800;color:var(--ink);text-decoration:underline;text-decoration-color:var(--brass2);text-underline-offset:3px;align-self:start}
+#bf-chart .dk1-rdl{margin:0 30px 8px 0;padding:8px 12px;background:#fbf7ec;border-radius:10px;font-size:14px;line-height:1.65;color:var(--ink);text-align:left}
+
+.dk-hp,.dk-sec{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:10px 14px}
+.dk-hp .big{margin:0;display:flex;align-items:baseline;gap:6px;flex-wrap:wrap}
+.dk-hp .big b{font-size:36px;font-weight:900;line-height:1.1;letter-spacing:-.02em}
+.dk-hp .big span{font-size:16px;font-weight:800;color:var(--mute)}
+.dk-hp .big em{font-style:normal;font-size:14.5px;font-weight:800;margin-left:6px}
+.dk-hp .chips{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0 4px}
+.dk-hp .chips a{font-size:12px;font-weight:800;padding:1px 7px;border-radius:999px;text-decoration:none;border:1.5px solid currentColor;line-height:1.5}
+.dk-hp .chips a.up{color:var(--up)}.dk-hp .chips a.dn{color:var(--down);background:#f1f4fb}
+.dk-hp .so{margin:2px 0 4px;font-size:13px;line-height:1.55;color:var(--ink2)}
+.dk-hl{margin:4px 0 2px}
+.dk-hl .k{margin:0;font-size:13px;color:var(--ink2)}.dk-hl .k b{font-size:15px}.dk-hl .k small{color:var(--mute);margin-left:4px}
+.dk-hl svg{display:block;width:100%;height:46px;margin:3px 0 2px}
+.dk-hl .mid{stroke:#b9c4ca;stroke-width:1;stroke-dasharray:3 3;vector-effect:non-scaling-stroke}
+.dk1-r .dk-why>div{left:auto;right:0}
+.dk-lead{margin:0 0 6px;padding:6px 10px;background:#fbf7ec;border-radius:8px;font-size:13px;line-height:1.55}
+.dk-lead p{margin:0}.dk-lead b{color:var(--brass)}
+.dk-lead a{font-weight:800}
+.dk-st{width:100%;border-collapse:separate;border-spacing:2px;font-size:13px;line-height:1.3}
+.dk-st thead th{font-size:11.5px;font-weight:700;color:var(--mute);text-align:center;padding:0 2px 2px}
+.dk-st tbody th{text-align:left;font-weight:700;white-space:nowrap;padding:3px 6px 3px 0}
+.dk-st td{text-align:center;padding:4px 3px;border-radius:4px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
+.dk-st td.w{color:#fff}
+.dk-st tr[data-sec]{cursor:pointer}.dk-st tr[data-sec]:hover th{text-decoration:underline;text-decoration-color:var(--brass2)}
+.dk-st tr.spy th{color:var(--mute);padding-top:6px}.dk-st tr.spy td{outline:1px dashed #9aa8b0;outline-offset:-1px}
+
+@media (min-width:1100px){
+  .dk1{grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:16px;align-items:start}
+}
+@media (max-width:640px){
+  .dk-g,.dk-pg{grid-template-columns:repeat(2,minmax(0,1fr))}
+  .dk-rl{grid-template-columns:minmax(0,1fr);gap:2px}
+}
+
+/* ---------- 실적 탭 ---------- */
+.ea1{display:flex;flex-direction:column;gap:12px}
+.ea-cg{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}
+.ec{background:var(--card);border:1px solid var(--rule);border-radius:10px;padding:6px 8px 7px;min-height:52px;max-height:156px;overflow:auto;overscroll-behavior:contain}
+.ec.tdy{border-color:var(--brass);box-shadow:inset 0 0 0 1px var(--brass)}
+.ec.emp{background:transparent}
+.ec .dh{margin:0 0 4px;font-size:12.5px;color:var(--mute)}.ec .dh b{color:var(--ink);font-size:14px}.ec .dh i{font-style:normal;color:var(--brass);font-weight:800}
+.ec .evs{display:flex;flex-wrap:wrap;gap:4px}
+.ec .ev{display:inline-flex;flex-wrap:wrap;align-items:baseline;gap:0 5px;padding:2px 7px;border:1px solid var(--rule);border-radius:7px;font-size:12.5px;line-height:1.45;text-decoration:none;color:var(--ink);background:#fff}
+.ec .ev.big{border:2px solid var(--ink)}.ec .ev.done{opacity:.5}
+.ec .ev small{color:var(--ink2);font-size:12px}.ec .ev em{font-style:normal;color:var(--mute);font-size:11px}
+.ec .ev:hover{background:#f4f1e8}
+.ec .no{margin:0;font-size:12px;color:var(--mute)}
+.ea-cs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
+.ea-c{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:10px 14px 8px;min-width:0}
+.ea-c header{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 8px}
+.ea-c header a{text-decoration:none}.ea-c header b{font-size:16px;font-weight:900}
+.ea-c header small{color:var(--mute);font-size:12px}
+.ea-c .tag{font-size:11.5px;font-weight:800;color:var(--brass);background:#fbf7ec;border-radius:6px;padding:1px 7px}
+.ea-c .sp{margin:4px 0 0;font-size:13px;color:var(--ink2)}.ea-c .sp i,.ea-t i{font-style:normal;font-weight:800}
+.ea-c .ln{margin:4px 0 0;font-size:13.5px;font-weight:700;line-height:1.55}
+.ea-c ul{margin:4px 0 2px;padding-left:16px;font-size:13.5px;line-height:1.55}.ea-c li{margin:2px 0}
+.ea-c .lks{margin:4px 0 0;font-size:12.5px;display:flex;gap:12px;flex-wrap:wrap}
+.ea-bot{display:grid;grid-template-columns:minmax(0,1fr);gap:12px}
+.ea-got,.ea-lk{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:10px 14px;min-width:0}
+.ea-tw{max-height:320px;overflow:auto;overscroll-behavior:contain}
+.ea-t{width:100%;border-collapse:collapse;font-size:13.5px}
+.ea-t th,.ea-t td{padding:5px 8px;border-bottom:1px solid var(--hair);text-align:left;white-space:nowrap}
+.ea-t thead th{font-size:12px;color:var(--mute);font-weight:700}
+.ea-t td.num{text-align:right}.ea-t thead th:nth-child(n+3){text-align:right}
+.ea-t tbody th a{text-decoration:none}.ea-t tbody th small{color:var(--ink2);font-weight:500}
+.ea-lk0{display:flex;flex-wrap:wrap;gap:4px 14px;margin:0 0 8px;font-size:13.5px;font-weight:700}
+.ea-lkc{display:flex;flex-wrap:wrap;gap:5px;max-height:240px;overflow:auto}
+.ea-lkc span{display:inline-flex;align-items:center;gap:4px;border:1px solid var(--rule);border-radius:8px;padding:2px 4px 2px 8px;font-size:13px;background:#fff}
+.ea-lkc a{text-decoration:none}
+.ea-lkc a.t1{font-size:11px;font-weight:900;color:#fff;background:var(--ink);border-radius:5px;padding:0 5px}
+@media (min-width:1100px){ .ea-bot{grid-template-columns:minmax(0,2fr) minmax(0,1fr)} }
+@media (max-width:900px){ .ea-cs{grid-template-columns:minmax(0,1fr)} }
+@media (max-width:640px){ .ea-cg{grid-template-columns:repeat(2,minmax(0,1fr))} .ec{max-height:none} }
+.dk-st td.ref{color:var(--mute);font-weight:500;outline:0!important}
+.dk-more .mv{text-align:left!important}
+/* 넓은 화면: 지표판 그림 높이를 화면 높이에 맞춰(13형 가로는 크게, 11형 가로는 작게) */
+@media (min-width:1100px){
+  .dk-t .tsp{height:clamp(26px,calc((100vh - 610px) / 8),52px)}
+  .dk-hl svg{height:clamp(40px,calc((100vh - 700px) / 4),84px)}
+  .ea-cal,.ea-an{flex:0 0 auto}
+  .ea-bot{flex:1 1 auto;min-height:150px}
+  .ea-got,.ea-lk{display:flex;flex-direction:column;min-height:0}
+  .ea-tw{flex:1 1 auto;min-height:0}
+  .ea-lkc{flex:0 1 auto;min-height:0;max-height:none;align-content:flex-start}
+  .ea-c{display:flex;flex-direction:column}.ea-c .lks{margin-top:auto;padding-top:4px}
+}
+/* 낮은 넓은 화면(11형 가로 등): 실적 칸을 조금 줄인다(글은 자르지 않음) */
+@media (min-width:1100px) and (max-height:900px){
+  .ea1{gap:9px}
+  .ea-c{padding:8px 12px 6px}.ea-c ul,.ea-c .ln{font-size:13px;line-height:1.5}
+  .ea-bot{min-height:120px}
+  .dk-rl{padding:5px 0;font-size:14px;line-height:1.55}
+}
+@media (min-width:1100px) and (min-height:901px){ .ea1{height:calc(var(--pageh) - 70px)} .ea-tw{max-height:none} }
+
+/* ---------- Active ETF 한 쪽 ---------- */
+.ae1{position:relative}
+.ae1-hd{display:flex;align-items:baseline;gap:4px 16px;flex-wrap:wrap;margin:12px 0 6px}
+.ae1 .ae-h1{font-size:clamp(22px,2.1vw,28px);margin:0;line-height:1.25}
+.ae1 .ae-sub{margin:0;font-size:13px;color:var(--mute)}
+.ae1 .ae-date{font-size:13px;padding:7px 12px;margin:0 0 10px;border-radius:8px}
+.ae1-cols{display:grid;grid-template-columns:minmax(0,1fr);gap:12px}
+.ae1-c{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:10px 14px 10px;min-width:0;display:flex;flex-direction:column}
+.ae1-h2{margin-top:12px;padding-top:10px;border-top:1px solid var(--hair)}
+.ae1-cap{margin:4px 0 0;font-size:12px;color:var(--mute)}
+.ae1-fl h3{margin:6px 0 4px;font-size:14px;font-weight:800}.ae1-fl h3 small{font-size:12px;color:var(--mute);font-weight:500;margin-left:4px}
+.ae1-fl h3.up{color:var(--up)}.ae1-fl h3.down{color:var(--down)}
+.ae1-fb{display:grid;grid-template-columns:52px minmax(0,1.1fr) minmax(40px,1fr) 22px;grid-template-rows:auto auto;column-gap:8px;align-items:center;padding:3px 0;border-bottom:1px solid var(--hair);font-size:13px;line-height:1.3}
+.ae1-fb .t{font-weight:800}.ae1-fb .nm{color:var(--ink2);font-size:12.5px}
+.ae1-fb .g{height:10px;background:var(--hair);position:relative;border-radius:2px}.ae1-fb .g i{position:absolute;left:0;top:0;bottom:0;border-radius:2px}
+.ae1-fb.up .g i{background:var(--up)}.ae1-fb.down .g i{background:var(--down)}
+.ae1-fb b{text-align:right;font-weight:800}
+.ae1-fb small{grid-column:2 / 5;font-size:11px;color:var(--mute);line-height:1.2;display:none}
+.ae1-c .ae-bars{border:0;border-top:1px solid var(--hair)}
+.ae1-c .ae-bar{grid-template-columns:20px 50px minmax(0,1fr) minmax(40px,.8fr) 54px;gap:6px;padding:3px 0;font-size:13px}
+.ae1-c .ae-bar .nm{white-space:normal;overflow:visible;text-overflow:clip;font-size:12px;line-height:1.25}
+.ae1-c .ae-bar .g{height:10px}
+.ae1-c .ae-bar .v{font-size:13px}.ae1-c .ae-bar .v small{font-size:10.5px}
+.ae1-seg{gap:4px;margin:0 0 6px}
+.ae1-seg button{min-height:30px;padding:3px 9px;font-size:12.5px;border-radius:6px}
+.ae1-ws{margin:2px 0 4px;font-size:13px;line-height:1.5;color:var(--ink2)}
+.ae1-more{align-self:flex-start;margin-top:6px;border:0;background:none;padding:2px 0;font:inherit;font-size:13px;font-weight:800;color:var(--brass);cursor:pointer;text-decoration:underline;text-underline-offset:3px}
+.ae1-nv{display:grid;grid-template-columns:minmax(0,1fr);gap:6px}
+.ae1-nv>div{border-left:4px solid var(--c);padding:2px 0 2px 10px}.ae1-nv .hi{--c:var(--up)}.ae1-nv .lo{--c:var(--down)}
+.ae1-nv h3{margin:0 0 2px;font-size:13.5px;font-weight:800;color:var(--c)}
+.ae1-nv ol{margin:0;padding:0;list-style:none}
+.ae1-nv li{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:3px 0;border-bottom:1px solid var(--hair);font-size:13px}.ae1-nv li:last-child{border-bottom:0}
+.ae1-nv li b{font-variant-numeric:tabular-nums;color:var(--c);white-space:nowrap}.ae1-nv .none{margin:0;color:var(--mute);font-size:13px}
+.ae1-lk{border:0;background:none;padding:0;font:inherit;color:var(--ink);text-align:left;cursor:pointer;text-decoration:underline;text-decoration-color:var(--hair);text-underline-offset:3px}
+.ae1-lk:hover{text-decoration-color:var(--brass)}
+.ae1-nw{list-style:none;margin:0;padding:0;font-size:13px}.ae1-nw li{padding:3px 0;border-bottom:1px solid var(--hair)}.ae1-nw small{display:block;color:var(--mute);font-size:11.5px}
+.ae1-c .dk-h+.ae1-nv,.ae1-c .ae1-nv+.ae1-cap+.dk-h{margin-top:0}
+.ae1-c .ae1-cap+.dk-h{margin-top:12px;padding-top:10px;border-top:1px solid var(--hair)}
+.ae1-btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
+.ae1-btns button{min-height:42px;padding:6px 20px;border:1.5px solid var(--ink);background:var(--ink);color:#f3f6f7;border-radius:10px;font:inherit;font-size:15px;font-weight:800;cursor:pointer}
+.ae1-btns button.sub{background:var(--card);color:var(--ink)}
+.ae1-ov{position:fixed;inset:0;z-index:70;background:rgba(20,35,46,.45);display:flex;align-items:center;justify-content:center;padding:14px}
+.ae1-bx{background:var(--bg);border-radius:16px;width:min(1180px,100%);max-height:calc(100dvh - 28px);display:flex;flex-direction:column;box-shadow:0 12px 44px rgba(0,0,0,.3);overflow:hidden}
+.ae1-ovt{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:10px 14px;background:var(--card);border-bottom:1px solid var(--rule)}
+.ae1-ovt button{min-height:34px;padding:4px 12px;border:1.5px solid var(--ink);background:var(--card);border-radius:8px;font:inherit;font-size:13.5px;font-weight:800;cursor:pointer}
+.ae1-ovt button[aria-pressed=true]{background:var(--ink);color:#f3f6f7}
+.ae1-ovt .x{margin-left:auto;border:0;font-size:26px;line-height:1;color:var(--mute);padding:0 6px}
+.ae1-ovb{overflow:auto;overscroll-behavior:contain;padding:0 18px 18px}
+.ae1-ovb h2.sec{margin-top:14px}
+@media (min-width:1100px){
+  .ae1-cols{grid-template-columns:minmax(0,1fr) minmax(0,1.15fr) minmax(0,.95fr)}
+  .ae1-fb small{display:block}
+}
+@media (min-width:1100px) and (max-height:900px){
+  .ae1-fb small{display:none}
+  .ae1-c .ae-bar{padding:2px 0}
+  .ae1-h2{margin-top:8px;padding-top:6px}
+}
+.ae1-c .ae-bar{grid-template-columns:20px 48px minmax(0,1fr) minmax(36px,.7fr) 98px}
+.ae1-c .ae-bar .v{white-space:nowrap}.ae1-c .ae-bar .v small{display:inline;margin-left:4px}
+.ae1-fb small{display:none!important}
+.ae1-fb{padding:2px 0}
+@media (min-width:1100px) and (max-height:900px){
+  .ae1-hd{margin:8px 0 4px}.ae1 .ae-date{margin-bottom:8px;padding:5px 12px}
+  .ae1-fb,.ae1-c .ae-bar{padding:1px 0}
+  .ae1-fl h3{margin:4px 0 2px}
+  .ae1-btns{margin-top:8px}.ae1-btns button{min-height:36px}
+}
+.ae1-btns{justify-content:flex-end}   /* 왼쪽 아래는 가판대 떠 있는 단추 자리 */
+@media (max-width:640px){ .ea-t th,.ea-t td{white-space:normal;padding:5px 4px} }
diff --git a/brief/css/hot.css b/brief/css/hot.css
new file mode 100644
index 0000000..ceabfad
--- /dev/null
+++ b/brief/css/hot.css
@@ -0,0 +1,118 @@
+/* hot — 12/12 단순화: 핫이슈 8칸 격자 한 쪽 + 겹쳐 뜨는 상세 + 맨 아래 검은 띠 '반대로 보면' (hot.js)
+   본보기 core/council/2026-12-12-infographic/ref.png 의 문법(굵은 윗줄·번호 상자·큰 숫자·검은 결론 띠)을 브리프 색으로 */
+.hx-wrap{display:flex;flex-direction:column;gap:10px;padding-bottom:4px}
+.hx-top{display:flex;align-items:baseline;gap:6px 14px;flex-wrap:wrap;margin:12px 0 0}
+.hx-top .bf-test{flex:1 0 100%;margin:0}
+.hx-top .dateline{margin:0}
+.hx-cap{margin:0;font-size:13.5px;font-weight:800;color:var(--ink2);letter-spacing:-.01em}
+
+/* 격자 */
+.hx-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-auto-rows:1fr;gap:12px}
+.hx-cell{position:relative;display:flex;flex-direction:column;min-width:0;background:var(--card);border:1px solid var(--hair);border-top:3px solid var(--ink);border-radius:3px 3px 12px 12px;padding:10px 14px 10px;cursor:pointer;text-align:left;color:var(--ink);transition:box-shadow .15s,transform .15s}
+.hx-cell:hover{box-shadow:0 6px 18px rgba(20,35,46,.12);transform:translateY(-1px)}
+.hx-cell:focus-visible{outline:2.5px solid var(--brass);outline-offset:2px}
+.hx-row1{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin:0 0 6px}
+.hx-rk{display:inline-flex;align-items:center;justify-content:center;min-width:22px;height:22px;padding:0 5px;border-radius:4px;background:var(--brass);color:#fff;font-family:var(--play);font-weight:900;font-size:14px;line-height:1}
+.hx-chips{display:flex;gap:4px;flex-wrap:wrap;align-items:center}
+.hx-chips .bf-chip{font-size:11.5px;padding:0 8px}
+.hx-sec{font-size:12px;font-weight:700;color:var(--mute)}
+.hx-by{margin-left:auto;font-size:11.5px;font-weight:700;color:var(--mute)}
+.hx-t{margin:0 0 8px;font-size:17.5px;line-height:1.42;font-weight:900;letter-spacing:-.02em;word-break:keep-all}
+.hx-bigw{display:flex;flex-direction:column;gap:1px;margin:0 0 8px;padding-top:8px;border-top:1px solid var(--hair)}
+.hx-big{font-family:var(--sans);font-weight:900;font-size:clamp(26px,2.7vw,38px);line-height:1.05;letter-spacing:-.03em;color:var(--ink)}
+.hx-big b.n{font-weight:900}
+.hx-big.up b.n{color:var(--up)} .hx-big.down b.n{color:var(--down)}
+.hx-bl{font-size:12.5px;line-height:1.45;color:var(--mute);font-weight:600}
+.hx-one{margin:0;font-size:15px;line-height:1.65;color:var(--ink2)}
+.hx-more{margin-top:auto;padding-top:8px;font-size:12.5px;font-weight:800;color:var(--brass);text-align:right}
+
+/* 맨 아래 검은 띠 — 반론이 길면 띠 안에서만 스크롤(글은 자르지 않음) */
+.hx-contra{display:grid;grid-template-columns:150px minmax(0,1fr);gap:0 22px;background:var(--ink);color:#e9eff1;border-radius:12px;padding:14px 22px}
+.hx-ck{margin:0;font-family:var(--serif);font-weight:900;font-size:21px;line-height:1.3;color:#fff}
+.hx-cb{max-height:var(--hx-cbh,170px);overflow-y:auto;overscroll-behavior:contain;padding-right:10px;-webkit-overflow-scrolling:touch;scrollbar-color:#5b6b75 transparent}
+.hx-cb p{margin:0 0 8px;font-size:14.5px;line-height:1.7;color:#e9eff1}
+.hx-cb p:last-child{margin-bottom:0}
+.hx-cb .hx-would{font-size:13px;color:#b8c5cb;padding-top:6px;border-top:1px solid #34474f}
+.hx-cb .hx-would>b{color:var(--brass2);margin-right:4px}
+.hx-contra b.n{color:#fff}.hx-contra b.n.up{color:#ff9d92}.hx-contra b.n.down{color:#9fbaff}
+.hx-contra .term{border-bottom-color:var(--brass2)}
+
+/* 상세 — 격자 위에 겹쳐 뜸 */
+.hx-modal{position:fixed;left:0;right:0;bottom:0;top:var(--hd,0px);z-index:40;display:none;align-items:flex-start;justify-content:center;padding:14px 16px;background:rgba(20,35,46,.42)}
+.hx-modal.on{display:flex}
+html.hx-lock,html.hx-lock body{overflow:hidden}
+.hx-panel{position:relative;width:100%;max-width:880px;max-height:100%;overflow-y:auto;overscroll-behavior:contain;background:var(--card);border-top:4px solid var(--ink);border-radius:6px 6px 16px 16px;padding:0 28px 22px;box-shadow:0 18px 50px rgba(20,35,46,.3);outline:none}
+.hx-nav{position:sticky;top:0;z-index:2;display:flex;align-items:center;justify-content:flex-end;gap:6px;margin:0 -28px 4px;padding:10px 14px 6px;background:var(--card)}
+.hx-nav span{font-size:13px;font-weight:700;color:var(--mute);margin:0 4px;font-variant-numeric:tabular-nums}
+.hx-nav button{all:unset;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;border-radius:999px;border:1px solid var(--rule);font-size:20px;font-weight:700;color:var(--ink);background:#fff}
+.hx-nav button:hover{background:#f1f4f5}
+.hx-nav button:focus-visible{outline:2.5px solid var(--brass)}
+.hx-nav .hx-x{margin-left:8px;background:var(--ink);border-color:var(--ink);color:#fff;font-size:22px}
+.hx-d .hx-row1{margin:0 0 8px}
+.hx-dt{margin:0 0 12px;font-family:var(--serif);font-weight:900;font-size:clamp(21px,2vw,25px);line-height:1.4;letter-spacing:-.02em}
+.hx-core{margin:0 0 12px;font-size:17px;line-height:1.7;color:var(--ink)}
+.hx-core strong{font-weight:800}
+.hx-lines{margin:0 0 12px;padding:0;list-style:none}
+.hx-lines>li{position:relative;padding:8px 0 8px 18px;border-top:1px solid var(--hair);font-size:15.5px;line-height:1.72;color:var(--ink2)}
+.hx-lines>li:not(.hx-origw)::before{content:"";position:absolute;left:3px;top:18px;width:6px;height:6px;border-radius:50%;background:var(--brass)}
+.hx-blk{margin:0 0 10px;padding:10px 14px;border-radius:10px;background:#f4f6f7}
+.hx-blk p{margin:0;font-size:15px;line-height:1.7;color:var(--ink2)}
+.hx-blk .hx-lab{font-size:12.5px;font-weight:800;letter-spacing:.03em;margin:0 0 2px}
+.hx-cau{background:#fbf0ec}.hx-cau .hx-lab{color:#a3341c}
+.hx-next{background:#fbf7ec}.hx-next .hx-lab{color:var(--brass)}
+.hx-ref{all:unset;cursor:pointer;display:inline-block;margin-left:2px;padding:0 3px;border-radius:5px;font-size:17px;font-weight:700;line-height:1.2;color:var(--brass);vertical-align:baseline}
+.hx-ref:hover,.hx-ref.on{background:var(--brass);color:#fff}
+.hx-ref:focus-visible{outline:2px solid var(--brass)}
+.hx-origw{list-style:none}
+li.hx-origw{padding:0 0 8px 18px}
+.hx-orig{margin:0 0 6px;padding:10px 14px;background:#fbf7ec;border-left:3px solid var(--brass);border-radius:0 8px 8px 0;font-size:14px;line-height:1.7;color:var(--ink2)}
+.hx-orig p{margin:0 0 6px;font-size:14px}
+.hx-orig .hx-ol{margin:4px 0 2px;font-size:12px;font-weight:800;color:var(--brass);letter-spacing:.03em}
+.hx-srcs{margin:0;padding-left:18px;font-size:13.5px;line-height:1.6}
+.hx-srcs li{margin:0 0 2px}
+.hx-old .bf-hot{border:0;padding:0;background:none}
+.hx-old .bf-hot>summary{cursor:default}
+
+/* 넓은 화면(13형·11형 가로) — 한 쪽: 격자가 남는 높이를 나눠 갖고 띠는 상한 안에서 스크롤 */
+@media (min-width:1100px){
+  .hx-wrap{height:calc(var(--pageh) - 30px)}
+  .hx-grid{flex:1 1 auto;min-height:0;grid-template-columns:repeat(var(--hx-cols,4),minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));grid-auto-rows:minmax(0,1fr)}
+  .hx-wrap.hx-free{height:auto}.hx-wrap.hx-free .hx-grid{grid-template-rows:none;grid-auto-rows:auto}
+  .hx-contra{flex:0 0 auto}
+}
+@media (min-width:1100px) and (max-height:900px){
+  .hx-wrap{gap:8px}
+  .hx-grid{gap:10px}
+  .hx-cell{padding:8px 12px 8px}
+  .hx-row1{margin-bottom:4px}
+  .hx-t{font-size:15px;line-height:1.4;margin-bottom:6px}
+  .hx-bigw{margin-bottom:5px;padding-top:5px}
+  .hx-big{font-size:26px}
+  .hx-bl{font-size:12px}
+  .hx-one{font-size:13px;line-height:1.55}
+  .hx-more{padding-top:4px;font-size:12px}
+  .hx-contra{padding:10px 18px;--hx-cbh:118px}
+  .hx-cb p{font-size:13.5px;line-height:1.62}
+  .hx-cb .hx-would{font-size:13px}
+}
+/* 세로·좁은 화면 2열, 폰 1열 — 쌓아도 순서는 같음 */
+@media (max-width:1099px){
+  .hx-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
+  .hx-contra{--hx-cbh:260px}
+}
+@media (max-width:640px){
+  .hx-grid{grid-template-columns:1fr;grid-auto-rows:auto}
+  .hx-contra{grid-template-columns:1fr;gap:6px;padding:14px 16px}
+  .hx-modal{padding:8px}
+  .hx-panel{padding:0 16px 18px}
+  .hx-nav{margin:0 -16px 4px}
+  .hx-lines>li{font-size:15px}
+}
+/* 글자 맞춤이 상자 사이에 넣는 빈 이음표가 빈 줄을 만들지 않게(상자 바로 아래 빈 tf-j만) */
+.hx-orig>tf-j:empty,.hx-cb>tf-j:empty,.hx-blk>tf-j:empty,.hx-d>tf-j:empty,.hx-cell>tf-j:empty{display:none}
+/* 긴 큰 숫자(5,619.1억 대만달러)는 낱말 사이에서 감아 칸 밖으로 넘치지 않게 */
+.view .hx-big b.n.num{white-space:normal;word-break:keep-all}
+/* 상세 머리의 큰 숫자 — 격자 없이 상세만 봐도 핵심 숫자가 보이게(상세 안에서는 이 한 번만) */
+.hx-dbig{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 12px;margin:-2px 0 12px;padding:8px 0 10px;border-top:1px solid var(--hair);border-bottom:1px solid var(--hair)}
+.hx-dbig .hx-big{font-size:clamp(26px,2.6vw,34px)}
+.hx-dbig .hx-bl{font-size:13.5px}
diff --git a/brief/css/lcp.css b/brief/css/lcp.css
new file mode 100644
index 0000000..620515c
--- /dev/null
+++ b/brief/css/lcp.css
@@ -0,0 +1,173 @@
+/* lcp — 12/12 석스님 단순화(14:50): Lens·Chart 한 쪽, Model Port 2열. brief.css는 그대로 두고 여기서 덮어쓴다. */
+
+/* ================= Lens — 제목·첫 요지만, 나머지는 칸마다 '더 보기' ================= */
+#v-lens .lp-head{margin:12px 0 4px}
+#v-lens .lp-head .dateline{margin:0}
+.lp-wrap h2.sec{margin:0;padding-top:8px;font-size:19px}
+.lp-h{display:flex;align-items:baseline;gap:4px 14px;flex-wrap:wrap;border-top:2px solid var(--ink);margin:6px 0 8px}
+.lp-h h2.sec{border-top:0}
+.lp-cap{margin:0;font-size:12.5px;color:var(--mute);text-align:left!important}
+.lp-top,.lp-low{margin:0 0 8px}
+
+/* 접는 칸 공통 — summary = 제목·첫 요지 + 더 보기 */
+.lp-f{min-width:0;scroll-margin-top:calc(var(--hd) + 8px)}
+.lp-f>summary{list-style:none;cursor:pointer;display:block;position:relative}
+.lp-f>summary::-webkit-details-marker{display:none}
+.lp-more{display:inline-flex;margin-top:8px;font-size:13px;font-weight:800;color:var(--brass)}
+.lp-more small{font-weight:600;color:var(--mute);margin-left:4px;font-size:12px}
+.lp-more .c{display:none}
+.lp-f[open]>summary .lp-more .o{display:none}
+.lp-f[open]>summary .lp-more .c{display:inline}
+.lp-f>summary:hover .lp-more{text-decoration:underline}
+.lp-b{margin-top:10px;padding-top:10px;border-top:1px dashed var(--hair)}
+
+/* 오늘의 리포트·인뎁스·묶음 카드 — 넓은 화면에서 나란히, 펼친 카드는 한 줄 전부 */
+.lp-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;grid-auto-flow:row dense}
+.lp-cards>.lp-f{margin:0}
+.lp-cards>.lp-f[open]{grid-column:1/-1}
+.lp-card.bd{padding:14px 16px 12px}
+.lp-card .bd-title{font-size:18.5px;line-height:1.4;margin:8px 0 4px}
+.lp-card .rp-meta{margin:0 0 8px;font-size:12.5px}
+.lp-card .rp-lead{font-size:15px;line-height:1.72;font-weight:600;margin:0}
+.lp-card .bd-issue{font-size:14.5px;line-height:1.72;margin:0}
+.lp-card.ln-t{padding:14px 16px 12px;margin:0}
+.lp-card.ln-t .ln-claim{font-size:17px;line-height:1.6;margin:8px 0 0}
+.lp-card[open] .rp-lead,.lp-card[open] .bd-issue{max-width:none}
+
+/* 아래 장부 칸 — 넓은 화면 한 줄 4칸, 제목 + 첫 요지 */
+.lp-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;grid-auto-flow:row dense}
+.lp-tile{background:var(--card);border:1px solid var(--hair);border-radius:12px;padding:12px 14px 10px}
+.lp-tile[open]{grid-column:1/-1;padding:14px 18px}
+.lp-th{margin:0 0 4px;font-family:var(--serif);font-weight:900;font-size:16.5px;letter-spacing:-.02em;color:var(--ink)}
+.lp-th small{font-family:var(--sans);font-size:12px;color:var(--mute);font-weight:700;margin-left:4px}
+.lp-gist{margin:0;font-size:14px;line-height:1.6;color:var(--ink2)}
+.lp-gist b{color:var(--ink)}
+.lp-f[open]>summary .lp-gist{display:none}
+.lp-tile .lp-b>.ln-t,.lp-tile .lp-b>.ln-c,.lp-tile .lp-b .ln-t,.lp-tile .lp-b .ln-c{margin:10px 0}
+.lp-tile .lp-b .lp-cards{margin-top:4px}
+#v-lens .ln-refs{margin:6px 0 0}
+
+@media (min-width:1100px){
+  #v-lens{padding-bottom:0}
+  .lp-wrap .lp-cards[data-n="2"]{grid-template-columns:repeat(2,minmax(0,1fr))}
+  .lp-wrap .lp-cards[data-n="3"]{grid-template-columns:repeat(3,minmax(0,1fr))}
+  /* 닫힌 칸은 '더 보기'를 칸 바닥에 맞춤 */
+  .lp-cards>.lp-f:not([open]),.lp-tiles>.lp-f:not([open]){display:flex;flex-direction:column}
+  .lp-cards>.lp-f:not([open])>summary,.lp-tiles>.lp-f:not([open])>summary{flex:1 1 auto;display:flex;flex-direction:column}
+  .lp-cards>.lp-f:not([open])>summary .lp-more,.lp-tiles>.lp-f:not([open])>summary .lp-more{margin-top:auto;padding-top:8px}
+  .lp-tiles[data-n="4"]{grid-template-columns:repeat(4,minmax(0,1fr))}
+  .lp-tiles[data-n="5"]{grid-template-columns:repeat(5,minmax(0,1fr))}
+}
+
+/* textfit가 줄 첫머리 풀이 단추(.term) 안에 줄바꿈(br)을 넣으면 단추가 두 줄 높이가 되어 빈 줄이 생김 — 이 세 탭에서는 그 br만 숨김(단추는 스스로 다음 줄로 감) */
+#v-lens .term>br.tf-br,#v-chart .term>br.tf-br,#v-port .term>br.tf-br{display:none}
+
+/* ================= Chart — 매수·매도 두 단(한 줄 요약) + 오른쪽 좁은 단(특이 사항·내부자) ================= */
+#v-chart .ch-bar{margin:12px 0 0}
+.ch-one{display:grid;grid-template-columns:minmax(0,1fr);gap:18px}
+.ch-two .ch-rows{display:flex;flex-direction:column;gap:6px;grid-template-columns:none;grid-auto-rows:auto}
+.ch-two .ch-card.ch-r{height:auto;overflow:visible;padding:0;border-left-width:4px;position:relative}
+.ch-two .ch-card.ch-r>summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:22px 52px auto minmax(70px,1fr) 52px 74px;align-items:center;gap:8px;padding:7px 10px 7px 8px;min-height:58px}
+.ch-r>summary::-webkit-details-marker{display:none}
+.ch-r>summary:hover{background:#f7f5ef;border-radius:0 11px 11px 0}
+.ch-two .ch-r .rk{font-size:13px;min-width:0;white-space:nowrap}
+.ch-two .ch-r h2.sec{margin-top:0}
+.ch-two .ch-r .tk{font-size:15.5px;white-space:nowrap}
+.ch-r .ins{white-space:nowrap}
+.ch-r .ins{font-size:11.5px}
+.ch-two .ch-r .gx,.ch-two .ch-r .gx .cs{height:40px;width:100%;display:block}
+.ch-two .ch-r .gx .nog{padding:10px 0;font-size:11px}
+.ch-two .ch-r>summary small{margin:0;font-size:13px;font-weight:800;text-align:right;white-space:nowrap}
+.ch-r .ddv{text-align:right;white-space:nowrap;font-size:12px}
+.ch-r[open]>summary{background:#f7f5ef;border-radius:0 11px 0 0}
+/* 줄을 누르면 뜨는 상세(지금 카드) — 쪽 높이를 늘리지 않게 줄 아래(아래쪽 줄은 위)로 떠서 보임 */
+.ch-det{position:absolute;left:-4px;right:0;top:calc(100% + 4px);z-index:40;background:var(--card);border:1px solid var(--hair);border-left:4px solid var(--up);border-radius:12px;padding:10px 12px 10px;box-shadow:0 12px 32px rgba(20,35,46,.22)}
+.ch-r.sell .ch-det{border-left-color:var(--down)}
+.ch-rows>.ch-r:nth-child(n+6) .ch-det{top:auto;bottom:calc(100% + 4px)}
+.ch-r[open]{z-index:41}
+.ch-dn{margin:0;display:flex;flex-wrap:wrap;gap:2px 10px;font-size:13px;color:var(--ink2);text-align:left!important}
+.ch-dn b{flex-basis:100%;font-size:15px;color:var(--ink)}
+.ch-dx{margin:4px 0 0;display:flex;flex-wrap:wrap;gap:2px 12px;font-size:12.5px;color:var(--mute);text-align:left!important}
+.ch-dx .up{color:var(--up);font-weight:700}
+.ch-det .gx2,.ch-det .gx2 .cs{display:block;width:100%;height:96px;margin-top:6px}
+.ch-open{display:inline-block;margin-top:6px;font-size:13.5px;font-weight:800;color:var(--brass);text-decoration:none}
+.ch-open:hover{text-decoration:underline}
+/* 오른쪽 좁은 단 */
+.ch-aside h2.sec{font-size:17px;margin:16px 0 6px;padding-top:8px}
+.ch-aside h2.sec small{font-size:12px;margin-left:6px}
+.ch-aside .ch-odd{display:block}
+.ch-aside .ch-odd li{display:block;padding:6px 0;font-size:13px;line-height:1.55}
+.ch-aside .ch-odd li>a{display:inline-flex;align-items:baseline;gap:4px;margin-right:6px}
+.ch-aside .ch-odd li>span{display:block;max-width:none}
+.ch-aside .ch-odd a b{font-size:14px;margin-right:2px}
+.ch-aside .note{font-size:12px;line-height:1.55;margin:6px 0 0}
+@media (min-width:1100px){
+  .ch-one{grid-template-columns:minmax(0,1fr) 330px;gap:22px;height:calc(var(--pageh) - 130px)}
+  .ch-one.noside{grid-template-columns:minmax(0,1fr)}
+  .ch-two{gap:18px;align-content:start}
+  .ch-aside{min-height:0;overflow-y:auto;overscroll-behavior:contain;padding-right:6px;border-left:1px solid var(--hair);padding-left:18px}
+  .ch-aside h2.sec:first-child{margin-top:16px}
+  #v-chart .bf-foot{margin:6px 0 0;font-size:12px}
+}
+@media (max-width:760px){
+  .ch-two .ch-card.ch-r>summary{grid-template-columns:18px 48px auto minmax(40px,1fr) 46px 64px;gap:6px}
+  .ch-two .ch-card.ch-r>summary .ddv{font-size:11px}
+}
+@media (min-width:1100px) and (max-height:900px){
+  .ch-two .ch-card.ch-r>summary{min-height:50px;padding-top:5px;padding-bottom:5px}
+  .ch-two .ch-r .gx,.ch-two .ch-r .gx .cs{height:34px}
+  .ch-two h2.sec{margin:10px 0 6px}
+}
+
+/* ================= Model Port — 추천 카드 한 줄에 2장(이 탭만 아래로 스크롤 허용) ================= */
+#v-port .po-h{margin:10px 0 10px;padding-top:8px;font-size:19px}
+#v-port .bf-date{margin:12px 0 4px}
+@media (min-width:900px){ #v-port .po-cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:stretch} }
+.po-card{display:flex;flex-direction:column;padding:14px 18px 12px}
+.po-card>header{grid-template-columns:auto 1fr auto}
+.po-card .rk{font-size:24px}
+.po-card h3{font-size:18px}
+.po-card .po-th{font-size:15.5px;line-height:1.65;margin:6px 0 0}
+.po-card .lab{margin:0 0 5px}
+.po-card .po-g{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:16px;margin-top:10px}
+/* 비중: 전체 띠 + 종목별 막대 */
+.po-band{display:flex;height:22px;border-radius:6px;overflow:hidden;background:var(--hair);gap:1.5px}
+.po-band i{display:flex;align-items:center;justify-content:center;font-style:normal;font-size:11px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;min-width:3px}
+.po-band i.c,.po-bars li.c .po-bw i,.po-bk i.c{background:var(--keel)}
+.po-band i.e,.po-bars li.e .po-bw i,.po-bk i.e{background:var(--brass);background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.3) 0 2px,transparent 2px 6px)}
+.po-band i.s,.po-bars li.s .po-bw i,.po-bk i.s{background:var(--spy)}
+.po-bk{display:flex;gap:12px;margin:4px 0 0;font-size:11.5px;color:var(--mute);text-align:left!important}
+.po-bk span{display:inline-flex;align-items:center;gap:4px}
+.po-bk i{display:inline-block;width:10px;height:10px;border-radius:2px}
+.po-bars{list-style:none;margin:8px 0 0;padding:0;display:grid;gap:3px}
+.po-bars li{display:grid;grid-template-columns:minmax(62px,auto) 1fr;gap:8px;align-items:center;font-size:13px;line-height:1.3;text-align:left}
+.po-bn{white-space:nowrap}.po-bn b{font-size:13.5px}
+.po-bn .po-etf{min-height:22px;padding:0 6px;font-size:12.5px}
+.po-bw{display:flex;align-items:center;gap:6px;min-width:0}
+.po-bw i{display:block;height:12px;border-radius:3px;flex:none;max-width:calc(100% - 46px)}
+.po-bw b{font-size:12.5px;font-weight:800;white-space:nowrap}
+.po-card .po-etfbox{margin-top:8px}
+/* 근거 5칸 — 세로로 한 칸씩 */
+.po-five{display:grid;gap:5px}
+.po-five .po-c{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:2px 8px;min-height:0;padding:6px 9px;border-radius:9px;line-height:1.3}
+.po-five .po-c b{font-size:13.5px}
+.po-five .po-c small{display:block;-webkit-line-clamp:unset;font-size:11px;opacity:.8;margin:0;white-space:normal}
+.po-five .po-c .po-bd{font-style:normal;font-size:12px;font-weight:900}
+/* 성적 한 줄 · 단추 */
+.po-perf{margin:10px 0 0;padding-top:8px;border-top:1px solid var(--hair);font-size:13.5px;color:var(--ink2);display:flex;flex-wrap:wrap;gap:2px 12px;align-items:baseline;text-align:left!important}
+.po-perf .po-q{color:var(--mute);font-size:12.5px}
+.po-perf .po-aft{margin-left:auto}
+.po-card .po-pl{margin:6px 0 0}
+.po-btns{display:flex;flex-wrap:wrap;gap:6px;margin:auto 0 0;padding-top:10px;text-align:left!important}
+.po-open{border:1px solid var(--rule);background:#fff;border-radius:999px;padding:4px 12px;font-size:13px;font-weight:800;cursor:pointer;color:var(--ink)}
+.po-open:hover{background:var(--ink);color:#fff;border-color:var(--ink)}
+/* 시트(카드 높이 그대로, 화면 위에 띄움) */
+.po-sheet{position:fixed;inset:0;z-index:60;background:rgba(20

…(길어서 여기까지 — 앞부분만 검토)

[공통 규칙 — 검토 일감(rules: review, 두 번째 시각)]
- 한국어로 쓴다. 웹 검색은 사실·숫자 검증(kind: fact)이 필요할 때만 하고, 찾은 근거는 출처 이름·날짜·주소를 적는다.
- 고칠 점만 구체적으로. 확신이 낮으면 confidence를 낮게 적는다. 최종 판단은 의뢰한 쪽(클로드)이 한다.
- 특정 종목의 매수·매도를 권하지 않는다. 석스님의 보유 종목·비중은 언급하거나 추측하지 않는다.
- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이).
