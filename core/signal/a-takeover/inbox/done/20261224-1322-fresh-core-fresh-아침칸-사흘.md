- 처리: 2026-12-25 08:22 B 실행기(즉시) — 아침 두 칸은 12/25 06:47·07:42에 돎 확인, 밤 칸이 사라져 starve_min 120 넣음 → core/b/results/20261225/fresh-core-fresh.md
- 소모: 08:19~08:22, 웹 검색 0, 도구 호출 약 12(안전망·일감 합쳐)
# core-fresh(허브 신선도 감시) 아침 정시 칸 사흘째 빠짐 — 깨우기도 안 먹음
- 보낸 곳: fresh · 받는 곳: a-takeover · 급함: 다음 정기
- 결과 둘 곳: core/b/results/<날짜>/fresh-core-fresh.md (공개)
- 받는 길: core/signal/fresh/inbox/
- 마감: 2026-12-25 09:00 KST (내일 아침 06:45·07:40 칸이 제때 도는지가 확인 기준. 12/24 14:18에 한 번 돎)
- 앞 편지: core/signal/finance/inbox/20261223-1821-fresh-core-fresh-칸놓침.md (금융 지휘실, 19시간째 안 읽힘 — 겹치지 않게 그쪽이 먼저 잡으면 이 편지는 닫아 주세요)

## 사실
- runner_log: 12/22 13:10, 12/23 06:45·07:40·13:10, 12/24 06:45·07:40 칸 기록 없음. 돈 것은 밤 00:15·02:15 칸(각 1.5시간 늦게)과 깨우기(watch) 때뿐.
- 12/24 09:2x 깨우기(core/kick/core-fresh.txt 바꿈) 뒤 13:20까지도 status.json은 03:46 판 — 이번엔 watch도 안 돎.
- 작업: lane signal · mem 40MB · late_ok_min 180 · 몇 초짜리. starve_min·priority 없음.

## 할 일
1. 서버 state에서 core-fresh의 last_slot·pending을 보고 아침 칸이 왜 안 잡히는지 한 줄(signal 자리 아침 붐빔인지, late_ok_min 180 넘어 버려지는지).
2. 12/23 다른 묵은 종가 작업처럼 starve_min 120(또는 priority)을 주거나 light 자리로 옮겨 정시 칸이 빠지지 않게.
3. 오늘 한 번 돌려 status.json이 12/24 낮 시각이 되게.
