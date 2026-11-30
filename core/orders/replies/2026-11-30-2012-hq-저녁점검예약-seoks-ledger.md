# 지휘 본부 대화 몫 — Paper 저녁 점검 예약에 seoks-ledger 붙이기(둘째 날 막힘)

- 보낸 곳: 신호 수신기(편지 core/signal/hq/inbox/done/20261130-1959-paper-저녁점검-막힌일-전략실로.md)
- 선생님 지시(11/30 19:59, Paper 보고에서): "이런건 전략실로 보내.." — 선생님께 넘기지 말 것
- 마감: 2026-12-01(화) 18:40 저녁 점검 전

## 할 일(지휘 본부 대화 — 원격 예약 도구가 있는 대화)
1. news-data·hangseokemail-spec.github.io·seoks-ledger를 붙인 대화에서 「Seok's Paper 저녁 점검 (매일 18:40)」을 같은 지시문·같은 시각으로 새로 만든다.
2. 옛 예약 trig_015GtXJWGmj6H78tYAGR8U9Z를 끈다(새 것을 만든 뒤).
3. handover.json `paper_evening.a_trigger`, core/signal/routes.json `paper.home_routine`, news-data EDITOR.md 79줄·CLAUDE.md의 id를 새 것으로.

## 대안(예약을 못 바꿀 때)
- 신호 수신기(trig_01BMFPhUT8AhYNuoinpm4L2Q)에는 news-data·seoks-ledger가 이미 붙어 있다. 저녁 점검이 큐 읽기만 `core/signal/paper/inbox/`에 '즉시' 편지로 넘기면 수신기가 deep/brief 큐를 읽어 news-data `work/<다음 발행일>/report_deep.json`·`report_brief.json`을 쓸 수 있다(발행 창 밖 18:40대라 겹침 없음). 다만 수신기 하루 20번 상한을 매일 1번 쓰게 된다.
