<!-- 일감 20261212-gpt-brief-11inch-2 · gpt · 모델 codex · 2026-12-12T21:24:41+09:00 → 2026-12-12T21:25:31+09:00 -->
# 11인치 넘침 줄이기(Brief 72px·Lens 61px·Chart 38px)

## ① 판단 요약

- Brief 72px와 Lens 61px는 11형 가로에서 카드 안팎 여백과 줄 간격을 줄인다. Brief는 풍향계 그림 크기도 줄이고, Lens는 닫힌 카드만 다듬는다.
- Chart 38px는 차트 영역과 목록 행 높이를 줄인다. 실적 3px는 이미 목표인 0~20px 안에 있다.
- 변경은 너비 1100px 이상, 높이 900px 이하에만 적용한다. 아래 숫자는 CSS 설정값이며, 적용 후 넘침은 실기기에서 확인해야 한다.

## ② 파일별 변경

### `brief/css/w1.css`

```diff
diff --git a/brief/css/w1.css b/brief/css/w1.css
--- a/brief/css/w1.css
+++ b/brief/css/w1.css
@@ -248,6 +248,22 @@
   .w1-te{font-size:11.5px}
   .w1-tc,.w1-lq{padding-top:6px;padding-bottom:7px}.w1-tv>b,.w1-tc .w1-tv>b{font-size:20px}
   .w1-st{font-size:13.5px;line-height:1.55}.w1-sl{margin-top:3px}.w1-sp{font-size:12px;padding:0 9px}
+  #v-brief .bf-date{margin:5px 0 3px}
+  #v-brief .w1b{gap:4px}
+  #v-brief .w1-reg{padding-block:4px 5px}
+  #v-brief .w1-col{padding-block:4px 5px}
+  #v-brief .w1-wg{grid-template-columns:minmax(0,174px) minmax(0,1fr)}
+  #v-brief .w1-g{max-width:174px}
+  #v-brief .w1-qsvg{max-width:calc(100% - 24px)}
+  #v-brief .w1-h{margin-bottom:2px}
+  #v-brief .w1-past{margin-bottom:3px;padding-block:3px}
+  #v-brief .w1-sec,#v-brief .w1-nhw{padding-top:3px}
+  #v-brief .w1-ind{margin-bottom:3px}
+  #v-brief .w1-ind li{line-height:1.3}
+  #v-brief .w1-on{margin:2px 0 4px}
+  #v-brief .w1-lamp{padding-block:3px;margin-bottom:3px}
+  #v-brief .w1-hp{padding-block:3px}
+  #v-brief .w1-foot{padding-top:3px;row-gap:2px}
 }
 /* 세로·폰: 쌓는다(순서 그대로) */
 @media (max-width:1099px){
```

### `brief/css/lcp.css`

```diff
diff --git a/brief/css/lcp.css b/brief/css/lcp.css
--- a/brief/css/lcp.css
+++ b/brief/css/lcp.css
@@ -88,6 +88,22 @@
   .lp-tiles[data-n="4"]{grid-template-columns:repeat(4,minmax(0,1fr))}
   .lp-tiles[data-n="5"]{grid-template-columns:repeat(5,minmax(0,1fr))}
 }
+@media (min-width:1100px) and (max-height:900px){
+  #v-lens .lp-head{margin:6px 0 3px}
+  #v-lens .lp-wrap{min-height:calc(var(--pageh) - 104px)}
+  #v-lens .lp-top,#v-lens .lp-low{margin-bottom:4px}
+  #v-lens .lp-h{margin:3px 0 4px}
+  #v-lens .lp-wrap h2.sec{padding-top:4px}
+  #v-lens .lp-card.bd:not([open]),#v-lens .lp-card.ln-t:not([open]),#v-lens .lp-tile:not([open]){padding-block:6px}
+  #v-lens .lp-card:not([open]) .bd-title,#v-lens .lp-card.ln-t:not([open]) .ln-claim{margin-top:4px;line-height:1.35}
+  #v-lens .lp-card:not([open]) .rp-short,#v-lens .lp-card:not([open]) .rp-lead,#v-lens .lp-card:not([open]) .bd-issue{line-height:1.4}
+  #v-lens .rp-key{margin-top:4px}
+  #v-lens .rp-key .rp-n{padding-block:4px}
+  #v-lens .lp-f:not([open])>summary .lp-gist{line-height:1.4}
+  #v-lens .lp-f:not([open])>summary .lp-gl{gap:2px}
+  #v-lens .lp-f:not([open])>summary .lp-gl li{line-height:1.35}
+  #v-lens .lp-cards>.lp-f:not([open])>summary .lp-more,#v-lens .lp-tiles>.lp-f:not([open])>summary .lp-more{padding-top:4px}
+}
 
 /* textfit가 줄 첫머리 풀이 단추(.term) 안에 줄바꿈(br)을 넣으면 단추가 두 줄 높이가 되어 빈 줄이 생김 — 이 세 탭에서는 그 br만 숨김(단추는 스스로 다음 줄로 감) */
 #v-lens .term>br.tf-br,#v-chart .term>br.tf-br,#v-port .term>br.tf-br{display:none}
@@ -199,11 +215,11 @@
   #v-chart .bf-foot{margin:4px 0 0;font-size:12px}
 }
 @media (min-width:1100px) and (max-height:900px){
-  .ch-main{height:calc(var(--pageh) - 212px);min-height:470px}
-  .cr-row{min-height:38px;padding-top:2px;padding-bottom:2px}
+  .ch-main{height:calc(var(--pageh) - 236px);min-height:446px}
+  .cr-row{min-height:34px;padding-top:2px;padding-bottom:2px}
   .cr-row .gx,.cr-row .gx .cs{height:26px}
   .cr-side h2.sec{margin:4px 0 4px}
   .cp-ev{margin-top:6px;padding-top:6px}
-  .cp-why li{font-size:12px;line-height:1.42}
-  .cp-chart{min-height:190px;flex-basis:190px}
-  .cp-hl{font-size:13.5px}
```

위 Chart 변경의 마지막 문맥까지 포함하려면 `lcp.css` diff의 두 번째 덩어리를 아래 내용으로 사용한다.

```diff
@@ -199,8 +215,8 @@
   #v-chart .bf-foot{margin:4px 0 0;font-size:12px}
 }
 @media (min-width:1100px) and (max-height:900px){
-  .ch-main{height:calc(var(--pageh) - 212px);min-height:470px}
-  .cr-row{min-height:38px;padding-top:2px;padding-bottom:2px}
+  .ch-main{height:calc(var(--pageh) - 236px);min-height:446px}
+  .cr-row{min-height:34px;padding-top:2px;padding-bottom:2px}
   .cr-row .gx,.cr-row .gx .cs{height:26px}
   .cr-side h2.sec{margin:4px 0 4px}
   .cp-ev{margin-top:6px;padding-top:6px}
```

### `brief/css/desk1.css`

없음. 실적 탭은 넘침 3px로 목표 범위 안에 있다.

### `brief/css/onepage.css`

없음. 공통 머리와 바깥 여백은 다른 탭에도 적용되므로, 필요한 조정을 각 탭 안에 둔다.

## ③ 확인 방법

1. 허브 루트에서 파일별 diff를 저장한 뒤 `git apply --check`로 확인하고 `git apply`로 적용한다.
2. 아이패드 11형 Safari에서 적용 전과 같은 호를 연다. 1194×834 가로 화면에서 글꼴 로딩과 textfit 처리가 끝난 뒤, 처음 72·61·38·3px를 잰 방식으로 네 탭을 다시 잰다. Lens는 카드를 모두 닫고, Chart는 적용 전과 같은 항목을 선택한다. 각 탭의 합격 범위는 0~20px다.
3. Lens 카드를 펼치고 Chart의 근거와 목록을 확인한다. 긴 한국어 문장이 끝까지 읽히는지, 본문이 11px 이상인지, 양쪽 정렬과 textfit이 유지되는지 본다.
4. 1366×1024 가로 화면에서 같은 호와 탭 상태로 다시 재서 네 탭 모두 0px인지 확인한다.

**캐시 번호를 올릴 파일 목록**

- `brief/css/w1.css`
- `brief/css/lcp.css`
