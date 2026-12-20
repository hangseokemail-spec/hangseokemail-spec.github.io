- 처리: 2026-12-20 13:47 B 실행기(즉시) — 지휘 결과 4건(dot 2·pickle 2, 모두 끝남) 장부 outbox로, 라벨 붙임
- 소모: 13:43~13:47, 웹 검색 0, 도구 호출 약 30
# A한도 넘김 — 지휘 결과 줍기 (12/20)
- 보낸 곳: hq(서버 signal-watch · a_handoff.py)
- 할 때: 바로
- 급함: 즉시
- 실행: B 먼저(막히면 API 실행기)
- 모델: work
- 결과 둘 곳: seoks-ledger command/outbox/ + 요약 core/b/results/20261220/A한도-command-pickup-1337.md
- 까닭: core/a/LIMIT.json 계정 A 한도 표시(until 12/21 20:00) — 원래 A 예약 13:37 몫. A 예약이 이미 해냈으면(결과가 있으면) 처리 줄만 달고 닫는다.
- 할 일:
  1. 계정 A 예약 「지휘 결과 줍기」(trig_01AkR98HZjKHNBAFb11G7rmz)와 같게 — seoks-ledger(add_repo push)의 `command/tools/pickup.py`로 지메일 [지휘:<이름>] 답을 outbox/로. 4시간마다 한 번이라 그 사이 몫을 한꺼번에.
  2. 지메일 연결이 없으면 '연결 없음'으로 닫는다. 내용은 허브로 옮기지 않는다.
- 하지 않을 것: A 예약 고치거나 끄지 않음. 키·토큰·보유 종목·비중 쓰지 않음. 비공개 결과는 장부·드라이브에만.
