# Paper·SEOKONOMY 주문서

## O-paper-1 저녁 점검에 주문서 확인 단계 더하기 (W-P-4)  [상태: 완료(2026-11-27)]
- 할 일: 18:40 저녁 점검의 맨 처음에 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/orders/index.json 을 읽고, `b-account`가 pending이면 `core/orders/b-account.md`의 '새로' 주문(계정 B 예약 끄기·바꾸기)을 처리한다. 처리 뒤 그 주문 상태를 완료로, index.json의 b-account `done_hash`를 지금 `hash`로 맞춰 푸시한다. 이 단계는 1분 안에 끝나야 하고, 주문이 없으면 바로 다음 일로 간다.
- 완료 기준: EDITOR.md(또는 저녁 점검 지시문)에 이 단계가 들어가고, 다음 저녁 점검 기록에 '주문서 확인' 한 줄이 남음.
- 실행: 계정B(Paper 프로젝트 창) — 이것이 선생님이 붙여 넣는 마지막 지시문이다.

## O-paper-2 기사 선정 가중치 점검에 '판단 과정 기록' 넣기  [상태: 완료(2026-11-27)]
- 할 일: news-data 저장소에서 Paper 기사 선정 가중치(1일·15일 점검)와 SEOKONOMY 분기 점검을 설명하는 지침 파일을 찾아(EDITOR.md·WEEKLY.md 등 — 그 저장소 CLAUDE.md의 문서 표를 따른다) 점검 절차 첫머리에 한 단락을 넣는다. "가중치·선정 규칙을 바꾸거나 유지하기로 정할 때는 허브 저장소 core/decisions/APP_DECIDE.md를 따른다: 채점 먼저 → 합동 검토 권고 읽기 → 바꾸는 안·권고안·유지 비교 → 미리 적는 예측·자신감과 함께 decision 줄(app: paper 또는 seokonomy)을 먼저 푸시 → 그 뒤 변경 → 옛 규칙의 선정 결과를 review_on까지 그림자로 함께 기록. 결정은 Paper(SEOKONOMY) 편집 위원회가 마지막으로 내린다." 06:20 발행 흐름·편집 구조·품질 기준선은 고치지 않는다.
- 완료 기준: 지침에 단락이 들어가고 STATUS.md Paper 줄에 'O-paper-2 완료'.
- 실행: A 실행기 (11/27 다시 맡김 — 11/26 실행기에 저장소가 안 붙어 막혔던 것을 실행기 새 판으로 고침)
