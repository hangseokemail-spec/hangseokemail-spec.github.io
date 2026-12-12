<!-- 일감 20261212-gpt-brief-past-gaps-2 · gpt · 모델 codex · 2026-12-12T21:32:03+09:00 → 2026-12-12T21:33:48+09:00 -->
# 지난 호 빈 칸 정리(맥박·신고가 칩)

# 브리프 지난 호 수정안

## 판단 요약

- 지난 호에 `snap.turn`이 없으면 맥박 카드를 빼고, 넓은 화면에서는 증시 풍향계와 심리·유동성 사분면이 한 줄을 채운다.
- 지난 호의 신고가 칩과 종목 겹창은 미국 장 기준일의 `core/data/newhigh/<YYYY-MM-DD>.json`을 함께 쓴다. 해당 날짜의 자료가 없으면 칩을 숨긴다.
- 최신 호는 기존 현황판을 쓴다. 계정 B가 저장할 파일에는 공개 시장 데이터와 종목 정보만 담는다.

## `brief/w1.js`

```diff
diff --git a/brief/w1.js b/brief/w1.js
--- a/brief/w1.js
+++ b/brief/w1.js
@@ -31,6 +31,9 @@
   const factors = () => once('fac', () => get(SE + 'data/factors.json').catch(() => null));
   const boardOf = d => once('b' + d, () => get(`${SE}data/board/${d}.json`).catch(() => null));
   const cmOf = d => once('c' + d, () => get(`${SE}data/comments/${d}.json`).catch(() => null));
+  const newHighOf = d => once('nh' + d, () => get(`../core/data/newhigh/${d}.json`)
+    .then(x => x && x.date === d && Array.isArray(x.sectors) && Array.isArray(x.top40) ? x : null))
+    .catch(() => null);
   const zoneWords = () => once('wz', () => need('wind.js?v=11').then(() => true).catch(() => false));   // 앱 화면은 띄우지 않고 구간 이름 함수만
   // 지난 호(12/12 석스님 19:32 "그때 당시 값으로"): CUT = 판 기준일(미국 장 날짜). 최신 판이면 ''(지금과 똑같이).
   let CUT = '';
@@ -201,14 +204,16 @@
     const ko = x => (x && M && M.IND_KO && M.IND_KO[x]) || x || '';
     const top = b.ind_top.slice(0, 5), bot = (b.ind_bottom || []).slice(0, 5), mx = Math.max(.5, ...top.concat(bot).map(x => Math.abs(x.chg || 0)));
     const row = x => `<li><span class="w1-in">${esc(ko(x.name))}<small>${esc(x.sector || '')}</small></span><span class="w1-ib"><i class="${x.chg >= 0 ? 'u' : 'd'}" style="width:${(Math.abs(x.chg || 0) / mx * 100).toFixed(1)}%"></i></span><b class="num ${cls(x.chg)}">${sgn(x.chg, 2, '%')}</b></li>`;
-    const nh = (b.sectors || []).slice().sort((p, q) => q.count - p.count), top40 = (b.top40 || []).length;
-    // 2차(12/12 15:54): 넓게 반으로 — 왼쪽 돈이 몰린 곳 · 오른쪽 빠진 곳. 신고가 업종 칩은 누르면 그 종목(티커·이름) 겹창
     return `<div class="w1-i2"><div><p class="w1-lab up">돈이 몰린 곳 5</p><ol class="w1-ind">${top.map(row).join('')}</ol></div>
-      <div><p class="w1-lab dn">돈이 빠진 곳 5</p><ol class="w1-ind">${bot.map(row).join('')}</ol></div></div>
-      ${nh.length ? `<div class="w1-nhw"><p class="w1-lab">신고가 업종 <small>52주 신고가 시총 상위 ${fmt(top40, 0)}종목이 어디서 나왔나 · 누르면 종목</small></p><p class="w1-nh">${nh.map(s => `<button type="button" data-nh="${esc(s.name)}">${esc(s.name)} <b class="num">${fmt(s.count, 0)}</b></button>`).join('')}</p></div>` : ''}
-`;
+      <div><p class="w1-lab dn">돈이 빠진 곳 5</p><ol class="w1-ind">${bot.map(row).join('')}</ol></div></div>`;
   }
-  // 신고가 업종 칩 → 그 업종의 신고가 종목. 칩 숫자를 세는 같은 자료(board top40). TOP100 보고서가 있는 종목만 링크(/top100/#co-소문자티커)
+  function nhChips(b) {
+    if (!b || !(b.sectors || []).length) return '';
+    const nh = b.sectors.slice().sort((p, q) => q.count - p.count), top40 = (b.top40 || []).length;
+    return `<div class="w1-nhw"><p class="w1-lab">신고가 업종 <small>52주 신고가 시총 상위 ${fmt(top40, 0)}종목이 어디서 나왔나 · 누르면 종목</small></p><p class="w1-nh">${nh.map(s => `<button type="button" data-nh="${esc(s.name)}">${esc(s.name)} <b class="num">${fmt(s.count, 0)}</b></button>`).join('')}</p></div>`;
+  }
+  // 신고가 업종 칩 → 같은 날짜의 top40에서 그 업종의 종목을 표시. TOP100 보고서가 있는 종목만 링크(/top100/#co-소문자티커)
   const top100 = () => once('t100', () => get('/top100/data/reports.json').catch(() => null));
   async function nhOv(b, sec) {
     const L = (b.top40 || []).filter(x => x.sector === sec).sort((p, q) => (q.mcap || 0) - (p.mcap || 0));
@@ -252,9 +257,11 @@
     BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';
     const past = await isPast(date);
     CUT = past && e.asof ? String(e.asof).slice(0, 10) : '';
     BB.snapTurn = past && e.snap && e.snap.turn ? e.snap.turn : null;
+    const hidePulse = past && !BB.snapTurn;
     const lat = BB.d.lat || {};
-    const [PB, b, M] = await Promise.all([past ? pastBand(e) : '', boardNear(lat), meta().catch(() => null), zoneWords()]);
+    const [PB, b, M, savedNH] = await Promise.all([past ? pastBand(e) : '', boardNear(lat), meta().catch(() => null), CUT ? newHighOf(CUT) : null, zoneWords()]);
+    const nh = past ? savedNH : b && (b.ind_top || []).length && b;
     const B = e.brief || {}, R = B.regime || B.phase || {}, N = e.nums || {}, Y = B.yesterday, sig = B.signals || [], noi = B.noise || [];
     const ttl = x => fillNums(x.what || '', N);
     const ledger = Y ? (typeof Y === 'string' ? fillNums(Y, N) : `${Y.n && Y.hit != null ? `<b class="num">${fmt(Y.n, 0)}건 중 ${fmt(Y.hit, 0)} 맞음</b> ` : ''}${fillNums(Y.text || '', N)}`)
@@ -263,12 +270,12 @@
     el.classList.add('op');
     el.innerHTML = `${head(e)}${PB}<div class="w1b">
       <section class="w1-reg" aria-label="지금 국면"><p class="w1-k">지금 국면</p><div><h1 data-textfit="off">${esc(R.name || '판단 빠짐')}</h1>${R.why || R.line ? `<p data-g>${fillNums(R.why || R.line, N)}</p>` : ''}</div></section>
-      <div class="w1-three">
+      <div class="w1-three"${hidePulse ? ' style="grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr))"' : ''}>
         <section class="w1-col" aria-label="증시 풍향계"><header class="w1-h"><h2>증시 풍향계</h2><small>${(((BB.d || {}).w || {}).dates || []).length ? `${esc(short(BB.d.w.dates[Math.max(0, windK(BB.d.w))]))} 마감` : '바람이 얼마나 센가'}</small><button type="button" class="w1-more" data-more="wind">자세히 ›</button></header><div class="w1-wind">${windCol(BB)}</div></section>
         <section class="w1-col w1-qcol" aria-label="심리 · 유동성 사분면"><header class="w1-h"><h2>심리 · 유동성</h2><small>사분면</small><button type="button" class="w1-more" data-more="quad">자세히 ›</button></header>${quadCol(BB)}</section>
-        <section class="w1-col" aria-label="맥박"><header class="w1-h"><h2>맥박</h2><small>위험 · 대장주의 힘 · ${BB.snapTurn ? '판 잠글 때 값' : CUT ? '그날 값 없음' : esc(short(((BB.d || {}).mt || {}).asof || ((((BB.d || {}).mt || {}).turn) || {}).asof || '')) + ' 마감'}</small><button type="button" class="w1-more" data-more="pulse">자세히 ›</button></header>${pulseCol(BB)}</section>
+        ${hidePulse ? '' : `<section class="w1-col" aria-label="맥박"><header class="w1-h"><h2>맥박</h2><small>위험 · 대장주의 힘 · ${BB.snapTurn ? '판 잠글 때 값' : esc(short(((BB.d || {}).mt || {}).asof || ((((BB.d || {}).mt || {}).turn) || {}).asof || '')) + ' 마감'}</small><button type="button" class="w1-more" data-more="pulse">자세히 ›</button></header>${pulseCol(BB)}</section>`}
       </div>
-      <section class="w1-col w1-icol" aria-label="산업 풍향계"><header class="w1-h"><h2>산업 풍향계</h2><small>바람이 어디로 부나${b && b.date ? ` · 약 145개 세부 산업 · 시가총액 가중 · ${esc(short(b.date))} 마감` : ''}</small><button type="button" class="w1-more" data-more="ind">자세히 ›</button></header>${indCol(b, M)}</section>
+      <section class="w1-col w1-icol" aria-label="산업 풍향계"><header class="w1-h"><h2>산업 풍향계</h2><small>바람이 어디로 부나${b && b.date ? ` · 약 145개 세부 산업 · 시가총액 가중 · ${esc(short(b.date))} 마감` : ''}</small><button type="button" class="w1-more" data-more="ind">자세히 ›</button></header>${indCol(b, M)}${nhChips(nh)}</section>
       <div class="w1-foot">
         <section class="w1-sg"><p class="w1-lab">신호 <small>눈여겨볼 것 · 누르면 까닭</small></p>${sig.length ? `<ol>${sig.map((x, i) => `<li><button type="button" data-sig="s${i}"><span class="num">${i + 1}</span>${ttl(x)}</button></li>`).join('')}</ol>` : '<p class="w1-miss">오늘 판에 없음</p>'}</section>
         <section class="w1-ns"><p class="w1-lab">소음 <small>흘려도 될 것 · 누르면 까닭</small></p>${noi.length ? `<ol>${noi.map((x, i) => `<li><button type="button" data-sig="n${i}">${ttl(x)}</button></li>`).join('')}</ol>` : '<p class="w1-miss">오늘 판에 없음</p>'}</section>
@@ -291,7 +298,7 @@
       else if (k === 'ifthen') openOv('조건판 — 무엇이 바뀌면 생각을 고치나', BB.ifthen(B.ifthen, N, e.asof), c => { BB.bind(c); mvBind(c, N, e.asof); });
     };
     el.querySelectorAll('[data-more]').forEach(btn => btn.onclick = () => more(btn.dataset.more));
-    el.querySelectorAll('[data-nh]').forEach(btn => btn.onclick = () => nhOv(b, btn.dataset.nh));
+    el.querySelectorAll('[data-nh]').forEach(btn => btn.onclick = () => nhOv(nh, btn.dataset.nh));
     const sb = el.querySelector('.w1-wind');
     const bindPer = () => sb.querySelectorAll('[data-per]').forEach(btn => btn.onclick = () => { BB.secPer = btn.dataset.per; sb.innerHTML = windCol(BB); bindPer(); });
     if (sb) bindPer();
```

### 계정 B에 전달할 파일 형식

`core/data/newhigh/<YYYY-MM-DD>.json`은 현황판이 쓰는 `date`, `sectors`, `top40` 형식을 따른다.

| 필드 | 내용 |
|---|---|
| `date` | 파일명과 같은 미국 장 마감일. `YYYY-MM-DD` 문자열 |
| `sectors` | 업종별 `{name, count}` 배열. `count`는 같은 파일의 `top40`에서 `sector`가 `name`과 일치하는 종목 수 |
| `top40` | 그날 52주 신고가 시총 상위 종목의 `{t, name, sector, ind, mcap, chg}` 배열. 각각 티커, 회사명, 업종, 세부 산업, 시가총액, 당일 등락률 |
| `top40[].mcap`, `top40[].chg` | 시가총액은 파일 안에서 단위를 통일한 숫자. 등락률은 현황판과 같은 퍼센트 단위 숫자이며, 값이 없으면 `null` |

파일을 발행한 날에 해당 종목이 없으면 두 배열을 모두 `[]`로 둔다. 계정·사용자 식별자, 연락처, 보유 종목·비중은 파일에 넣지 않는다.

## 확인 방법

1. diff 블록을 `brief-past.diff`로 저장하고 허브 루트에서 `git apply --check brief-past.diff`를 실행한다. 통과하면 `git apply brief-past.diff`로 적용하고 `node --check brief/w1.js`로 문법을 확인한다. 이 답변은 제공된 본문만으로 작성했으며 명령과 브라우저 확인은 실행하지 않았다.
2. `snap.turn`이 없는 지난 호에서 맥박 카드가 빠지고, 넓은 화면에서는 두 카드가 한 줄을 채우는지 확인한다. 두 카드에 각각 `20rem`과 카드 사이 간격을 확보할 수 없으면 한 열로 내려가도록 잡았다. 저장된 맥박이 있는 지난 호와 최신 호에서는 카드 세 장과 맥박의 ‘자세히’가 열리는지 확인한다.
3. 신고가 파일이 있는 지난 호에서 개발자 도구의 네트워크 탭을 열어 판의 `asof` 날짜 파일을 요청하는지 확인한다. 칩을 눌러 겹창의 날짜·종목 수가 칩과 맞고, 종목이 시총 내림차순이며, 기존 TOP100 링크가 열리는지 확인한다.
4. 파일이 없거나 내부 `date`가 다른 지난 호에서는 칩이 숨겨지고 산업 풍향계가 표시되는지 확인한다. 최신 호에서는 날짜별 신고가 파일 요청 없이 현황판의 칩이 표시되는지 확인한다.

**올릴 파일 목록**

- `brief/w1.js`
