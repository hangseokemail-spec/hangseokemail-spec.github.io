# 서버 작업 criteria-judge — 재시도 3번 뒤에도 실패

- 보낸 곳: 서버 runner(줄 main)
- 받는 곳: hq
- 급함: 다음 정기
- 할 일: criteria-judge이(가) 15분 간격 재시도를 다 썼다. 마지막 메모: 시간 초과(8분) — 원인(키·원천·코드)을 보고 고치거나, 선생님 손이 필요하면 "이것만 해 주세요"로 묶는다.
- 읽을 파일: core/runner/jobs.json(criteria-judge), core/ops/runner_log.jsonl
- 마감: 없음
- 회신 받을 곳: core/orders/replies/

12/20 B 실행기 — 기준판 첫 판 앱 반영 ①②③(일감 20261220-0945). judge.py가 current.json 실행 명세대로 판정 → core/criteria/state.json, 판이 바뀐 날만 core/notify/out/<시각>-기준판-주문표.md(notify-relay가 텔레그램). 경계 사례 시험이 실패하면 판정하지 않음(첫 명령). 06:55 칸은 예비(daily 아님 — 같은 판이면 파일 안 바뀜). 서머타임(3월 둘째 일요일~11월 첫 일요일)에도 stock-data 뒤에 이어 돌아 따로 시각을 바꾸지 않음 · 12/21 포트 v2(석스님 A안 — 지시문 4): judge.py가 그 주 마지막 거래일 종가에만 주문표. 그림자 채점은 criteria-shadow로 떼어 냄(1

- 처리: 2026-12-26 13:25 듀엣 A — 12/26 06:57, 07:23, 08:10 회차가 모두 ok(core/ops/runner_log.jsonl). 저절로 회복돼 닫음
