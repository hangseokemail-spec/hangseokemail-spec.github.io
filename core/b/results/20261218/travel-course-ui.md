# 여행 지도 2.3 코스 화면 — 가짜 자료 시험과 다듬기 (B 실행기, 2026-12-18 20:11~20:25 KST)

## 시험 틀 (`travel-course-ui-harness/`)
- `run.js`: Playwright로 `core/travel/app/index.html`을 가짜 주소 `http://travel.test/`에 띄움. 요청을 모두 가로채서
  - `dapi.kakao.com` → `fakekakao.js`(LatLng·Map·CustomOverlay·Polyline·LatLngBounds·event 최소 흉내, 노선은 SVG로 실제로 그림)
  - `window.__TRAVEL__={authed:true}`, `/api/store` GET → 가짜 저장 코스 `crs_fake1`(5코스, 2박 3일, 날마다 3~4곳, 이름은 '가상 해수욕장' 같은 가짜)
  - `/api/tool/kakao_place·tour_search·kakao_route·tour_near·lodging_status` → 가짜 응답(사진은 `https://img.test/*.svg` 그라데이션 그림, 숙소 7곳, 인허가 영업 중)
  - 진짜 경로대로 '코스 추천' 시트 → 저장 코스 칩(= `showSet`) → 코스 1 → '한눈에' → 코스 5 → 숙소 '다시 추천' → '이걸로 바꾸기'
- 기기 3가지(아이패드 가로 1366×1024·세로 1024×1366·휴대폰 390×844) × 밝은/다크, deviceScaleFactor 1. 돌리는 법: `APP=<앱 폴더> MODE=dark node run.js`
- 원천 호출 0, 웹 검색 0. 가족 자료·실제 사진 0.

## 찾은 것과 고친 것 (커밋 e0c3690, `core/travel/app/index.html`만)
1. **시트 전체가 양쪽 정렬로 새던 것** — `sheetRec`의 '받아 보기·즉시 받기' 단추와 안내가 `#sbody` 바로 아래 글줄이라 textfit(`data-all`)이 `#sbody` 통째를 문단으로 잡아 `text-align:justify; text-align-last:left`를 걸었음 → 그 아래 모든 것이 상속: 코스 단추·사진 카드·지도 위가 아닌 시트 안 번호 원(1·2·3)이 왼쪽으로 쏠리고, 좁은 카드 설명이 '아이가  좋아할  만한'처럼 벌어짐. 단추 줄을 `<div class="rgo">`로 감쌈 + 코스 화면 작은 글자리(`.cpills,.ph,.op,.road,.fc .fb,.oc .ob,.altc .fb,.dlab,.althd,.cvt small`)를 textfit `data-skip`에 더함. 번호 원이 가운데로 돌아옴.
2. **지도 이름표 겹침** — 사진·길을 채운 뒤(`enrich` tick) `drawRoute(c,i,false)`로 다시 그릴 때 지도가 안 움직여 `declutter()`가 돌지 않아 이름표가 겹쳐 쌓였음 → `drawRoute`·`drawAllRoutes` 끝에 `setTimeout(declutter,0)`.
3. **다크 모드 밤길** — '숙소로' 길(`.road.night`, #274C3E)과 숙소 다시 추천 상자의 '또 다른 곳·닫기'가 어두운 바탕에서 거의 안 보임 → 다크에서 #8CCBAE.
4. **저장 코스를 골라도 코스가 안 보임** — 아이패드에서 코스 화면이 조건 칸 아래에 있어 칩을 눌러도 화면이 그대로 → `showSet`에서 `#rout`로 부드럽게 내려감(움직임 줄이기 설정이면 바로).
- 함수 이름·저장 형식(crs_, c.stays[].night, c.road, c.stayLeg, s.img, s.leg_min) 그대로. 서버 파일 손대지 않음.

## 찍은 화면 (가짜 자료만)
- `travel-course-ui-ipad-course.png` — 아이패드 가로, 코스 1(색 단추·큰 표지·1일차 사진 카드→차·시간→카드)
- `travel-course-ui-ipad-all.png` — '한눈에': 지도에 5색 노선 + 번호, 시트에 2열 코스 카드
- `travel-course-ui-phone-dark.png` — 휴대폰 다크, 코스 1(지도 위 노선·차, 아래 시트)
- 페이지 오류(pageerror) 0. 콘솔 404 2건은 시험 틀이 막은 외부 글꼴·지도 그림(앱 탓 아님). 넘침 점검: `.flow`의 `margin:0 -4px` 때문에 4px 넓게 잡히나 시트 가로 스크롤은 없음.

## 남은 것과 대안
- 지도 축척은 가짜라 실제 카카오 줌에서 이름표 밀도는 다를 수 있음 → 실제 주소에서 코스 하나 열어 확인(A, 1분). 겹치면 `drawRoute`에서 하루 첫 곳만 이름표를 두는 안.
- 다른 시트(다녀온 곳·기록 등)도 `#sbody`에 단추가 바로 붙어 있으면 같은 양쪽 정렬 상속이 생길 수 있음 → 같은 방식(div로 감싸기)으로 A가 한 번 훑기 권함.
- PC 마우스에서는 `.flow` 가로 스크롤 막대가 보임(아이패드·휴대폰은 안 보임) — 그대로 둠(더 있다는 표시).
