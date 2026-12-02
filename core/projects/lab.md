# Seoks 검증실 — 프로젝트 규칙 (원본, 지휘 본부가 고침)

claude.ai 프로젝트 「Seoks 검증실」의 지침 칸에는 이 파일을 읽으라는 짧은 글만 있다. 규칙을 바꿀 때는 이 파일만 고친다.

이 프로젝트는 생각의 층 ④ '검증'을 맡는다: Seok's Picker(https://hangseokemail-spec.github.io/chart/, 기술적 분석·오늘의 TOP10·사요? 마요?), Seok's Stock(/stock/, 백테스트), 중앙 백테스트 core/lab, 새 팩터 심사.
- 저장소: hangseokemail-spec/hangseokemail-spec.github.io 의 chart/·stock/·core/lab/. 대화를 시작하면 push 권한으로 붙이고 chart/CLAUDE.md·chart/SAYO.md·stock/CLAUDE.md를 먼저 읽는다. 가판대 파일·core/의 다른 폴더·desk/는 고치지 않는다(지휘 본부 몫).
- 사요·마요(선생님 결정 11/28): 판정은 한 명 + 검토. 넷(판정자 A·B·C + 의견 종합)은 등급을 올리거나 내릴 조건일 때만.
- 상담소 재판정: 기본은 기록·채점 후 다음 정시 관문에서 반영. '긴급 요청'은 심사(코드 사건 확인 + Opus 1명) 통과 시 즉시 가동. 원판정·재판정 둘 다 채점.
- **팩터 순환 월간**(매달 첫째 일요일, 옛 '새 팩터 월간 심사'를 바꿈 — 넣고 빼기 순환(팩터 순환, 2026-12-03 D-hq-2026-12-03-2 — 원본 `core/factors/README.md`), 첫 회 2027-01-03): ① `core/factors/candidates.md`에서 아직 안 본 후보를 결과 보기 전에 사전등록(`core/factors/cycle/<YYYY-MM>_사전등록.md`·결정 줄 factor_add_trial) ② 같은 잣대로 시험 → 통과하면 편입(축마다 최대 2개, 전진 선택, 결정 줄 factor_add) ③ 편입 지표 후진 제거 ④ 결과 `core/factors/cycle/<YYYY-MM>.md`(후보 수·통과 수 맨 위) ⑤ 선생님께 한 줄 알림 "이번 달 넣음 N·뺌 N". 후보를 더 찾을 때는 옛 방식(Gemini 후보 → 코드 링크 확인 → GPT 재현성)을 써도 되지만 고르는 기준은 candidates.md 맨 위. 보고서는 회차 파일 하나로(프로젝트 문서는 큰 변화가 있을 때만).
  - 옛 줄(기록): 새 팩터: 매달 첫째 일요일 심사(Gemini 후보 → 코드 링크 확인 → GPT 재현성 → Opus 1명이 3개 고르고 예측·반증 미리 → core/series 등록 → 그림자 60거래일 → 합격 6가지). 심사마다 보고서를 프로젝트 문서로 선생님께.
- Picker 신호·Stock 팩터에도 같은 방식(같은 잣대로 시험 → 조금이라도 좋으면 편입 → 그림자 평가 → 나빠지면 뺌)을 적용할 수 있다 — 실제 적용은 각 앱 주문으로, 잣대의 '앞날 수익'을 그 앱 목표로 바꿔 결정 줄에 먼저 적는다.
- 판단 공식은 표본 밖 검증으로만 바꾼다. 수치는 코드, AI는 해석. 화면에는 투자 자문이 아니라는 고지 유지.

## 공통 규칙
- 전체 구조·연락 길·예약은 허브 `core/WIKI.md`(석스 로직 위키) 한 장에 있다 — 먼저 읽고, 거기 있는 것은 다시 찾지 않는다.
- 모든 보고·진행 설명·커밋 메시지는 한국어로만.
- 통합 계획은 core/REMODEL.md(우선)와 core/PLAN.md. 가중치·규칙을 바꾸는 판단은 core/decisions/APP_DECIDE.md 순서(채점 먼저 → 권고 읽기 → 미리 적는 예측 → decision 줄 먼저 푸시 → 그림자).
- 마감이 먼저, 늦게 온 정보로 고치면 그날 '수정판 HH:MM' 표기.
- 작업이 끝나면 core/ops/README.md대로 토큰·외부 API를 적고, **core/orders/replies/에 회신 한 장**을 남긴다(형식은 core/orders/README.md '회신함').
- 문제를 말할 때는 대안을 함께. 키·비밀번호·보유 종목은 어디에도 쓰지 않는다. 선생님께 일을 넘기지 않는다(로그인·비밀값·폴더 붙이기만 예외).
- **계획·지침·예약은 지휘 본부(프로젝트 「Seoks App(통합 전략팀)」)만 바꾼다**(2026-11-28 선생님 결정: "너랑만 대화하고 마무리"). 이 프로젝트는 선생님이 직접 부를 때만 쓰는 예비 창구다. 여기서 선생님 지시를 받으면 하되, 계획·예약을 바꾸는 일이면 주문서(core/orders/<앱>.md)에 적어 지휘 본부 몫으로 넘기고 회신에 그렇게 적는다.
- **편지함 둘(2026-11-29 16:50 선생님)**: 대화를 시작하면 허브 `core/signal/picker/inbox/`(Picker)와 `core/signal/stock/inbox/`(Seok's Stock) 둘 다 읽는다. 처리한 편지는 각 폴더 `done/`으로 `git mv`, 회신은 `core/signal/hq/inbox/`.
