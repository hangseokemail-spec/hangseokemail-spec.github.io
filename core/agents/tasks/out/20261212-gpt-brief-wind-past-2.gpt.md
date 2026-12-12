<!-- 일감 20261212-gpt-brief-wind-past-2 · gpt · 모델 codex · 2026-12-12T21:33:51+09:00 → 2026-12-12T21:34:36+09:00 -->
# 지난 호 '자세히' 겹창도 그날 값으로

## ① 판단 요약

- 사분면 겹창은 `brief/w1.js`에서 직접 그립니다. 판 기준일에 심리·유동성 값이 모두 있는 점이 없으면 최신 사분면을 열고 머리에 `그날 값 없음 — 지금 값`을 표시하는 패치를 아래에 담았습니다.
- 풍향계·산업 풍향계·심리·유동성의 겹창은 `windIn`이 엽니다. 제공된 `desk/wind.js`는 `/seoks/assets/app.js`를 받아 실행하는 코드까지만 보여 줍니다.
- `windIn` 구현과 `/seoks/assets/app.js`의 날짜 선택·자료 로딩 코드가 빠져 있어, 앱 겹창의 날짜 제한과 기존 최신값 안내 교체는 이번 패치에 포함하지 못했습니다.

## ② 변경 파일

### `brief/w1.js`

```diff
diff --git a/brief/w1.js b/brief/w1.js
--- a/brief/w1.js
+++ b/brief/w1.js
@@ -138,7 +138,7 @@
     }
     return base + mv;
   }
-  function quadPts(BB) {
+  function quadPts(BB, cut = CUT) {
     const S = (BB.d || {}).s; if (!S || !(S.dates || []).length) return null;
-    const ds = S.dates, C = S.cols || {}, lat = (BB.d || {}).lat || {}, i = idxOf(ds, CUT || lat.date || ds[ds.length - 1]); if (i < 0) return null;
+    const ds = S.dates, C = S.cols || {}, lat = (BB.d || {}).lat || {}, i = idxOf(ds, cut || lat.date || ds[ds.length - 1]); if (i < 0) return null;
     const pts = weekEnds(ds, i, 9).map(k => ({k, d: ds[k], x: (C.lq || [])[k] ?? null, y: (C.tc || [])[k] ?? null})).filter(p => p.x != null && p.y != null);
@@ -196,10 +196,16 @@
       <p class="w1-qn"><b class="w1-qz q${['위험', '과열 주의', '바닥 탐색', '기회'].indexOf(nm)}">${esc(nm)}</b> ${esc(QZ[nm])}</p>
       <p class="w1-cap">점 하나 = 한 주(주 마지막 거래일) · 최근 ${fmt(Q.pts.length, 0)}주 궤적 · 진할수록 최근 · 점이 모인 범위를 확대 · 숫자는 <a href="#flow">Flow</a></p>`;
   }
-  function quadOv(BB, cm) {
-    const Q = quadPts(BB); if (!Q) return;
-    const adv = (cm && cm.quad && (Array.isArray(cm.quad) ? cm.quad : [cm.quad]).filter(Boolean).length) ? (Array.isArray(cm.quad) ? cm.quad : [cm.quad]).filter(Boolean) : [quadAdvice(Q.pts)];
-    openOv('심리 × 유동성 사분면 — 판단 보조', `<div class="w1-qbig">${quadSvg(Q.pts, true)}</div>
+  function quadOv(BB, cm, cut) {
+    const past = quadPts(BB, cut);
+    const fallback = cut && (!past || past.pts[past.pts.length - 1].d !== cut);
+    const Q = fallback ? quadPts(BB, '') : past;
+    if (!Q) {
+      openOv('심리 × 유동성 사분면 — 판단 보조', '<p class="w1-miss">사분면 자료를 읽지 못했습니다.</p>');
+      return;
+    }
+    const note = fallback ? '<p class="w1-cap">그날 값 없음 — 지금 값</p>' : '';
+    const points = fallback ? null : cm && cm.quad;
+    const adv = (Array.isArray(points) ? points : [points]).filter(Boolean);
+    openOv('심리 × 유동성 사분면 — 판단 보조', `${note}<div class="w1-qbig">${quadSvg(Q.pts, true)}</div>
       <p class="w1-cap">점 하나 = 한 주(주 마지막 거래일) · 최근 ${fmt(Q.pts.length, 0)}주 궤적(${esc(short(Q.pts[0].d))} → ${esc(short(Q.pts[Q.pts.length - 1].d))}) · 화살표 = 움직인 방향 · 점선 = 중립선 3 · 풍향계 앱 사분면과 같은 값</p>
-      ${adv.map(x => `<p data-g>${esc(x)}</p>`).join('')}<p class="w1-cap">숫자에 근거한 판단 보조입니다. 투자 권유가 아니며, 결정은 각자 하셔야 합니다.</p>`);
+      ${(adv.length ? adv : [quadAdvice(Q.pts)]).map(x => `<p data-g>${esc(x)}</p>`).join('')}<p class="w1-cap">숫자에 근거한 판단 보조입니다. 투자 권유가 아니며, 결정은 각자 하셔야 합니다.</p>`);
   }
@@ -294,7 +300,11 @@
       if (k === 'wind') windOv('증시 풍향계 — 전체 화면', 'wind', 'brief');
       else if (k === 'ind') windOv('산업 풍향계 — 전체 표·강세주·약세주·신고가', 'ind', 'brief-ind');
       else if (k === 'pulse') openOv('맥박 — 낙폭 경고등 · 시장 체력', CUT && !BB.snapTurn ? '<p class="w1-miss">이 판에는 그날 맥박 값이 저장돼 있지 않습니다.</p>' : `${PB && !BB.snapTurn ? PB : ''}${BB.pulse()}${BB.leaders()}`, c => BB.bind(c));
-      else if (k === 'quad') cmNear(CUT || (BB.d.lat || {}).date || '').then(cm => quadOv(BB, cm)).catch(() => quadOv(BB, null));
+      else if (k === 'quad') {
+        const cut = CUT, hash = location.hash;
+        cmNear(cut || (BB.d.lat || {}).date || '').catch(() => null).then(cm => {
+          if (location.hash === hash) quadOv(BB, cm, cut);
+        });
+      }
       else if (k === 'ifthen') openOv('조건판 — 무엇이 바뀌면 생각을 고치나', BB.ifthen(B.ifthen, N, e.asof), c => { BB.bind(c); mvBind(c, N, e.asof); });
     };
     el.querySelectorAll('[data-more]').forEach(btn => btn.onclick = () => more(btn.dataset.more));
```

**올릴 파일 목록** `brief/w1.js`

## ③ 확인 방법

- 허브 루트에서 패치를 `git apply --check`로 확인한 뒤 적용합니다. 셸과 저장소 접근 없이 작성해 적용과 브라우저 동작은 확인하지 못했습니다.
- 두 값이 모두 있는 지난 호에서 사분면의 마지막 점이 판 기준일인지, 그 뒤 날짜가 섞이지 않는지 확인합니다.
- 판 기준일 행이 없거나 심리·유동성 중 하나가 비어 있는 지난 호에서 겹창 머리의 안내와 마지막 점을 확인합니다. 마지막 점은 최신 호 사분면과 같아야 합니다. 최신 호에서는 안내 없이 기존 사분면이 떠야 합니다.
