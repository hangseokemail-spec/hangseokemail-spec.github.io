# 석코노미 인수 카드 — 마지막 갱신 2026-12-19 09:22 (B ④ 제작)

## 12/19 제2호 1차 끝(B ④)
- 대기판 `hold/2026-12-19/seokonomy.json`(정규 호, 탭 일곱) · 통과 지문 `passed1.json` · 페이블 82점 · 관문 실패 0. 주제: 누가 먼저 돈을 내나 / 자빌 장부 / 내년 이익 전망과 감가상각의 시차 / 길목 통신장비·컴퓨터 저장장치.
- 남은 것(2차): 안티그래비티 채점 합치기, 뮤즈·Dot 반영(듀엣 편지함에 요청), 추천 포트 한 줄, `week/2026-12-19-chief.json` 장부 넣기.
- 걸린 것과 대안은 전략실 편지 `core/signal/hq/inbox/20261219-…-b-석코노미.md`.

> **12/20호(이번 주) 재료 — 듀엣 편지 12/17 18:23, 12/19 전략실**: 토 08:35 제작(④)과 일 05:00 마무리(⑥)는 듀엣 글로벌 리서치 「주간정리_20261217」(드라이브 문서 id 1hJ4pqN-weD9vZouw55cwwQnsJJZRlbFB40QYkrKpfw4) ⑥절 문단 A~F를 재료로 쓴다. 석코노미는 공개 화면이라 문단을 통째로 옮기지 않고 논리·숫자를 우리 말로(출처는 증권사 이름만 — 브리프 글로벌 리서치 규칙과 같게). 한 줄 요지: AI 투자가 짓는 단계에서 돈이 되는지 증명하는 단계로, 병목은 전력·인허가·빚으로 조달한 설비투자.

## 12/17 공부 탭(석스님 13:47 결정 — "길목 옆에 공부 탭, 다양한 업종과 그 산업 기업들")
- 여섯째 탭 `study` 공부(맨 끝). 규칙 SPEC 3-7절, 자리 지시 `prompts/study.md`.
- 업종은 코드 `tools/study_pick.py`(요청 `study/requests.jsonl` 먼저 → 없으면 업종 점검 표 점수, 같은 큰 갈래 세 번 안 겹침, 26주 안 다시 안 함). 초고는 목 21:03 B ②가 깊이 예비 후보 다음에 → `week/<토>-study.json`, 토 마무리 1차가 `tools/study_merge.py`로 붙임.
- 관문 `gate_v3.py`: study 탭 인정(맨 끝·2,500~3,500자·표·흐름 경고), 화면 v3.1(`weekly.js` #study).
- 첫 업종 12/19(2호): 바이오(석스님 12/17 질문 — 요청 줄에도 있음). **B는 예약 ②·④ 지시문 글자를 '탭 여섯'으로 고칠 것**(일감 `core/b/inbox/20261217-1430-석코노미-공부탭.md`).

## 12/16 후보 카드(석스님 10:40 결정)
- 일간지 의장(계정 A 브리프 ③)이 판 잠금 뒤 08:20~08:40에 카드 0~2장 + 열린 카드에 지지·반대 증거 — `core/brief/RUN-judge.md` 4-1절, 도구 `tools/cards.py`, 파일 `core/seokonomy/cards/<판>.json`. 첫 실전은 12/17 판.
- 묶음 `week_pack.py`에 `cards` 칸 → 토 편집장이 고르기 0-1에서 같은 100점 틀로 순위(`pick.json` `cardrank`, 후보 `from`). 12/20 2호가 첫 순위 매기기.
- 견본 카드 3장(12/15 메모리 갈림·빌려서 짓는 AI, 12/16 긴축 엇박자)은 계정 B가 발행본으로 직접 만듦 — 메모리 카드 가설은 12/18 마이크론으로 판가름.
- 주말 점검 거리: 카드 출신 주제가 값을 했나(`from`), 카드 수·토큰, 의장이 08:40 안에 끝내나.

## 지금 상태(12/13 20:15)
- 1호 공개(반론 반영·원문 87편 잠금 v2). 규칙 원본 SPEC.md, 평가 eval/, 점검 제안 드라이브 「AI/석코노미/점검/석코노미 점검 제1호」(석스님 의견 대기), 교정 기록 fixes.jsonl.
- 반론: Dot(ChatGPT, 수동 깨움이라 응답 없음) 대신 Claude 반론 반영 완료, Astra 반론은 숫자표 자료 의심 4건만 새로 — FEEDBACK.md 끝(주말 점검 거리).
- 다음: 토 08:35 제작 자리가 점검 문서의 석스님 의견을 먼저 반영.

## 한 줄
일요일 07:00 주간지 석코노미(seoks.app/seokonomy/). 탭 다섯(한 주·깊이·겹쳐 읽기·세 산업·길목), 넓은 가로 화면은 스크롤 없는 한 판, 매주 협의체 없이 도는 길(재료 묶음 → 세 자리 → 관문 → 채점 두 자리 → 반론·윤문 → 잠금·공개 → 평가 기록).

## 지금 상태
- 주소: https://seoks.app/seokonomy/ · 화면 v3.0(`seokonomy/v3.js`·`weekly.js`·`index.html` — v3 호만 그림)
- 규칙: **`core/seokonomy/SPEC.md` 한 장**(12/13 굳힘). 정답 견본 `core/seokonomy/issues/2026-12-12.json`(1호 v3).
- 12/13 정리: 옛 판 원고(`issues/2026-12-12-v1.json`·`-v2.json`)·옛 견본 화면(`seokonomy-v2/`)·옛 그리기 길(`v2.js`, weekly.js의 v1·v2)을 지움. 잠금(`weekly.py`)은 v3이 아닌 원고를 막음.
- 알려진 문제: `test_v3.py`의 `test_earnings_new_only_in_week` 1건 실패(12/16 확인, 카드 작업 전부터 — 어닝콜 recent_20d 날짜 범위) · 아주 낮은 창(높이 940 아래)에서 세 산업·길목 카드 판은 안에서 스크롤 · `numlink_check_test.py`가 옛 v1 칸(story)을 찾아 깨짐 · 견본 `nums.src` 여러 줄에 저장소 경로(EDITOR.md 3절).

## 이어받는 법
1. 허브 → CLAUDE.md → 이 파일 → `core/seokonomy/SPEC.md`(규칙) → `PLAN.md`(계정·일정) → `core/brief/RUN-weekly.md`(그날 실행 순서).
2. 의견은 `FEEDBACK.md`, 평가 기록은 `core/seokonomy/eval/`. **주중에는 로직을 바꾸지 않는다** — 주말 점검에서 석스님이 정하면 SPEC 한 장만 고친다(SPEC 12절).
3. 결정 근거(지난 기록): `core/council/2026-12-13-seokonomy-v3/`(final.md·규칙-v3.md·rebuttal-*.md).
4. 바로 다음 할 일: 12/20 2호가 v3로 나오는지(금 23:00 pack → 토 08:35 세 자리 → 일 06:50 잠금) 확인, 계정 B 예약 ②·④와 계정 A ⑥·⑤ 지시문이 SPEC·RUN-weekly를 가리키는지.
5. 팁랭크스 인뎁스(일감 `core/b/inbox/done/20261213-1506-수신기판정-20261213-1450.md`): 토 고르기에서 깊이 종목을 정하면 그때 `core/data/tipranks.py`에 그 종목만 부르기를 kick 1회로 더한다(월 50회·RESERVE 10 안, `api_budget.json` `tipranks_api_calls` 12/19 몫 3회).

## 자원 (이름만)
- 서버 작업: seokonomy-week·seokonomy-pack·seokonomy-agents·seokonomy-pool·seokonomy-judge·seokonomy-lock·seokonomy-release·seokonomy-eval(`core/runner/jobs.json`), 배포 deploy-site(`seokonomy/**`·`core/seokonomy/issues/**` 즉시)
- 키 이름: 원문 링크 잠금 `SEOKS_REF_PW`(환경 변수 이름만 — 값은 석스님만 앎)

## 계정 B에만 있는 것
- 예약 ②(목 21:03)·④(토 08:35). 계정 A에 ⑥(일 05:00)·⑤(일 06:31).

## 지난 기록
- 2026-12-13 17:00 규칙을 SPEC.md 한 장으로, 옛 판 정리
- 2026-12-13 16:13 원문 꼬리표 자동(refs_auto·refs_lock), 16:00 화면 검사(screen_v3)
- 2026-12-13 15:30 v3 재기획·공개·한 화면 판·매주 자동 길
