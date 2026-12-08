# 자문 답(API 쓰는 곳 세 가지) 적용 — B 실행기(즉시), 2026-12-09 08:52 KST

| 답 | 적용 | 파일 |
|---|---|---|
| 1 레이더 주목숫자 뽑기 → report_card(work·batch) | 보도자료 가이던스·ARR 문장 고르기를 칸 `report_card`로, 배치(반값) 먼저·최대 1시간 기다리고 실패·시간 넘김이면 같은 칸 바로 부름. 입력은 원래대로 guidance·outlook·ARR 등 낱말 든 조각만(KEY 정규식, 최대 60조각×700자), 숫자는 코드가 원문 대조 뒤 읽음. 칸 바꾸기는 같은 시각 다른 세션(eb63e977e)이 먼저 올려 그 판(모든 호출 report_card)에 배치만 얹음. 이미 돈 몫은 그대로, 다음 radar-watch·radar-watch-test 호출부터 | `core/radar/watch_numbers.py`(_pick_call — 배치), 시험 `watch_numbers_test.py` 30/30 통과 |
| 2 빈칸(기업 한 줄·구루 소개) → 제미나이 그대로 | 이미 그대로(제미나이 일감 → gaps-fill-hub가 출처 있는 줄만). API 쓰는 코드 없음 — 바꿀 것 없음. 제미나이 24시간 무응답 때 misc 대체는 그때 일감으로 | — |
| 3 비중 경보 풀이 → 코드 문구만 | 이미 그대로(wealth/feed.json 문장은 코드, 토큰 0, API 부름 없음) — 바꿀 것 없음 | — |

소모: 이번 실행 API 0달러(report_card $0 · earnings $0 · misc $0).
