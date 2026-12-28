# A한도 넘김 — 지휘 결과 줍기 (12/25)
- 보낸 곳: hq(서버 signal-watch · a_handoff.py)
- 할 때: 바로
- 급함: 즉시
- 실행: B만
- 모델: work
- 선점: 90분까지(claim.py가 자름, 30분마다 늘림). 이 회차에서 끝낸다. 시작 전에 열린 PR에 이 일감의 결과가 이미 있는지 본다. main에 못 올리면 초안 PR 제목에 이 일감 이름을 넣고 선점을 그대로 둔다 — 서버가 150분 뒤 본부에 알려 합친다.
- 결과 둘 곳: seoks-ledger command/outbox/ + 요약 core/b/results/20261225/A한도-command-pickup-2157.md
- 까닭: 늘 계정 B가 하는 몫(HANDOFF.json share_from, 12/24 석스님 "b와 잘 나눠서") — 21:57 회차, A 예약은 꺼 둠. A 예약이 이미 해냈으면(결과가 있으면) 처리 줄만 달고 닫는다.
- 할 일:
  1. seoks-ledger(add_repo push)를 붙여 command/a-routines/command-pickup.md 의 지시문을 그대로 따른다(사본 머리 'B가 읽는 법'대로 — 작업실 who는 cb). 원본 A 예약은 B가 읽을 수 없으니 사본만 본다(12/25 대조에서 고침). `command/tools/pickup.py`로 지메일 [지휘:<이름>] 답을 outbox/로. 두 시간마다 한 번이라 그 사이 몫을 한꺼번에.
  2. 지메일 연결이 없으면 '연결 없음'으로 닫는다. 내용은 허브로 옮기지 않는다.
- 하지 않을 것: A 예약 고치거나 끄지 않음. 키·토큰·보유 종목·비중 쓰지 않음. 비공개 결과는 장부·드라이브에만.

처리: 듀엣 A 12-26 10:21 피클 6건과 뮤즈 5건을 장부로 옮기고 라벨을 붙임. 2건은 남음(core/b/results/20261225/A한도-command-pickup-2157.md)
